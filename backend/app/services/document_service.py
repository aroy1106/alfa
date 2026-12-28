import uuid
import json
import hashlib
import sqlite3
from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from fastapi import HTTPException
from pypdf.errors import PdfReadError
from datetime import datetime, timezone
from mysql.connector.errors import IntegrityError
from backend.app.database import get_db_connection
from backend.app.config import (RAW_STORAGE_DIR, MAX_FILE_SIZE)
from backend.app.services.pdf_extractor import extract_pdf_content

def upload_document (file_content : bytes, original_filename : str) :
    if Path(original_filename).suffix.lower() != '.pdf' :
        raise HTTPException(status_code = 400, detail = 'Only PDF files are allowed.')

    file_size = len(file_content)

    if file_size == 0 :
        raise HTTPException(status_code = 400, detail = 'The uploaded file is empty.')

    if file_size > MAX_FILE_SIZE :
        raise HTTPException(status_code = 413, detail = 'File size exceeds the 50 MB limit.')

    if not file_content.startswith(b'%PDF-') :
        raise HTTPException(status_code = 400, detail = 'Invalid PDF file.')

    try :
        pdf_reader = PdfReader(BytesIO(file_content), strict = False)

        if pdf_reader.is_encrypted :
            raise HTTPException(status_code = 400, detail = 'Password-protected PDFs are not supported.')

        total_pages = len(pdf_reader.pages)

        if total_pages == 0 :
            raise HTTPException(status_code = 400, detail = 'The PDF contains no pages.')
    except HTTPException :
        raise

    except (PdfReadError, ValueError, OSError) as error :
        raise HTTPException(status_code = 400, detail = 'Unable to read the uploaded PDF.') from error

    file_hash = hashlib.sha256(file_content).hexdigest()

    document_id = str(uuid.uuid4())

    stored_filename = f'{document_id}.pdf'

    file_path = RAW_STORAGE_DIR / stored_filename

    try :
        with open(file_path, 'xb') as pdf_file :
            pdf_file.write(file_content)

        connection = get_db_connection()
        cursor = connection.cursor()

        try :
            cursor.execute("""
                INSERT INTO documents (
                    document_id,
                    original_filename,
                    stored_filename,
                    file_hash,
                    file_size,
                    total_pages,
                    document_type,
                    processing_status,
                    uploaded_at
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
                (
                    document_id,
                    original_filename,
                    stored_filename,
                    file_hash,
                    file_size,
                    total_pages,
                    "annual_report",
                    "uploaded",
                    datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
                )
            )

            connection.commit()
        finally :
            cursor.close()
            connection.close()
    except IntegrityError as error :
        if connection :
            connection.rollback()
        file_path.unlink(missing_ok = True)

        raise HTTPException(status_code = 409, detail = 'This document has already been uploaded.') from error

    except Exception :
        file_path.unlink(missing_ok = True)
        raise

    finally :
        if cursor :
            cursor.close()
        if connection :
            connection.close()

    return {
        "document_id" : document_id,
        "filename" : original_filename,
        "file_size" : file_size,
        "total_pages" : total_pages,
        "document_type" : "annual_report",
        "processing_status" : "uploaded",
        "message" : "Document uploaded successfully."
    }

def process_document (document_id : str) :
    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    try :
        cursor.execute(
            """
            SELECT *
            FROM documents
            WHERE document_id = %s
            """,
            (document_id,)
        )
        document = cursor.fetchone()

        if document is None :
            raise HTTPException(status_code = 404, detail = 'Document not found.')

        file_path = (RAW_STORAGE_DIR / document['stored_filename']).resolve()

        if file_path.parent != RAW_STORAGE_DIR.resolve() :
            raise HTTPException(status_code = 400, detail = 'Invalid document storage path.')

        if not file_path.is_file() :
            raise HTTPException(status_code = 404, detail = 'Original PDF file not found.')

        cursor.execute(
            """
            UPDATE documents
            SET processing_status = %s
            WHERE document_id = %s
            """,
            ('processing', document_id)
        )
        connection.commit()

        extracted_pages = extract_pdf_content(str(file_path))

        if not extracted_pages :
            raise ValueError('No pages were extracted from the PDF.')


        cursor.execute(
            """
            DELETE FROM document_pages
            WHERE document_id = %s
            """,
            (document_id,)
        )

        for page in extracted_pages :
            cursor.execute(
                """
                INSERT INTO document_pages (
                    document_id,
                    pdf_page_number,
                    printed_page_number,
                    extracted_text,
                    headings_json,
                    tables_json,
                    character_count,
                    extraction_status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    document_id,
                    page['pdf_page_number'],
                    page['printed_page_number'],
                    page['extracted_text'],
                    json.dumps(page['headings']),
                    json.dumps(page['tables']),
                    page['character_count'],
                    page['extraction_status']
                )
            )
        total_pages = len(extracted_pages)
        text_pages = sum(
            1 for page in extracted_pages
            if page['extraction_status'] == 'success'
        )
        empty_pages = total_pages - text_pages
        total_characters = sum(
            page['character_count']
            for page in extracted_pages
        )
        total_tables = sum(
            len(page['tables'])
            for page in extracted_pages
        )
        if empty_pages > 0 :
            final_status = 'processed_with_warnings'
        else :
            final_status = 'processed'
        cursor.execute(
            """
            UPDATE documents
            SET processing_status = %s
            WHERE document_id = %s
            """,
            (final_status, document_id)
        )
        connection.commit()

        return {
            "document_id" : document_id,
            "filename" : document['original_filename'],
            "processing_status" : final_status,
            "total_pages" : total_pages,
            "text_pages" : text_pages,
            "empty_pages" : empty_pages,
            "total_characters" : total_characters,
            "total_tables_detected" : total_tables,
            "message" : "Document extraction completed."
        }

    except Exception :
        raise

    except Exception as error :
        cursor.execute(
            """
            UPDATE documents
            SET processing_status = %s
            WHERE document_id = %s
            """,
            ("failed", document_id)
        )

        connection.commit()

        raise HTTPException(status_code = 500, detail = f'Document processing failed : {str(error)}')

    finally :
        cursor.close()
        connection.close()
    