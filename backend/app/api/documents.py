import json
from backend.app.database import get_db_connection
from backend.app.schemas.document import DocumentUploadResponse
from backend.app.services.document_service import upload_document
from backend.app.services.document_service import process_document
from fastapi import APIRouter, UploadFile, File, HTTPException, Query

router = APIRouter(prefix = '/documents', tags = ['Documents'])

@router.post('/upload', response_model = DocumentUploadResponse)
async def upload_pdf (file : UploadFile = File(...)) :
    try :
        file_content = await file.read()

        result = upload_document(file_content = file_content, original_filename = file.filename or '')

        return result

    finally :
        await file.close()

@router.post("/{document_id}/process")
def process_uploaded_document (document_id : str) :
    result = process_document(document_id)

    return result

@router.get("/{document_id}/pages")
def get_document_pages(document_id : str, page_number : int | None = Query(default = None, ge = 1)) :
    connection = get_db_connection()
    cursor = connection.cursor(dictionary = True)

    try :
        cursor.execute(
            """
            SELECT document_id
            FROM documents
            WHERE document_id = %s
            """,
            (document_id,)
        )
        document = cursor.fetchone()

        if document is None :
            raise HTTPException(status_code = 404, detail = 'Document not found.')

        if page_number is not None :
            cursor.execute(
                """
                SELECT *
                FROM document_pages
                WHERE document_id = %s
                AND pdf_page_number = %s
                """,
                (document_id, page_number)
            )

        else :
            cursor.execute(
                """
                SELECT *
                FROM document_pages
                WHERE document_id = %s
                ORDER BY pdf_page_number
                """,
                (document_id,)
            )

        pages = cursor.fetchall()
        result = []

        for page in pages :

            headings = page["headings_json"]
            if isinstance(headings, str):
                headings = json.loads(headings or "[]")

            tables = page["tables_json"]
            if isinstance(tables, str):
                tables = json.loads(tables or "[]")

            result.append({

                "pdf_page_number": page["pdf_page_number"],
                "printed_page_number": page["printed_page_number"],
                "extracted_text": page["extracted_text"],
                "headings": headings or [],
                "tables": tables or [],
                "character_count": page["character_count"],
                "extraction_status": page["extraction_status"]
            })

        return {
            "document_id" : document_id,
            "pages" : result
        }

    finally :
        connection.close()