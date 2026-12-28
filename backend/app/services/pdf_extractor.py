import re
import fitz

def identify_headings (page_text : str) :
    headings = []

    lines = page_text.splitlines()

    for line in lines :
        cleaned_line = line.strip()

        if not cleaned_line :
            continue

        if len(cleaned_line) > 120 or len(cleaned_line) < 4:
            continue

        letters = [
            char for char in cleaned_line
            if char.isalpha()
        ]

        if not letters :
            continue

        uppercase_ratio = (sum(char.isupper() for char in letters) / len(letters))

        if uppercase_ratio > 0.85 :
            headings.append(cleaned_line)

        return headings

def extract_tables(page) :
    extracted_tables = []

    try :
        table_finder = page.find_tables()

        for table in table_finder.tables :
            table_data = table.extract()

            if table_data :
                cleaned_table = []

                for row in table_data :
                    cleaned_row = [
                        str(cell).strip() if cell is not None else ''
                        for cell in row
                    ]

                    cleaned_table.append(cleaned_row)

                extracted_tables.append(cleaned_table)
    except Exception :
        pass

    return extracted_tables

def extract_pdf_content (pdf_path : str) :
    extracted_pages = []

    with fitz.open(pdf_path) as pdf_document :
        if pdf_document.needs_pass :
            raise ValueError('Password protected PDFs are not supported.')

        for page_index, page in enumerate(pdf_document) :
            pdf_page_number = page_index + 1

            page_text = page.get_text('text', sort = True)
            page_text = page_text.strip()

            headings = identify_headings(page_text)
            tables = extract_tables(page)

            if page_text :
                extraction_status = 'success'
            else :
                extraction_status = 'no_text'
            extracted_pages.append({
                "pdf_page_number" : pdf_page_number,
                "printed_page_number" : None,
                "extracted_text" : page_text,
                "headings" : headings,
                "tables" : tables,
                "character_count" : len(page_text),
                "extraction_status" : extraction_status
            })
    return extracted_pages