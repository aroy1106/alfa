import mysql.connector
from backend.app.config import DB_CONFIG

def get_db_connection () :
    connection = mysql.connector.connect(**DB_CONFIG)

    return connection

def initialize_database () :
    connection = get_db_connection()

    cursor = connection.cursor()

    try :
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                document_id CHAR(36) PRIMARY KEY,
                original_filename VARCHAR(255) NOT NULL,
                stored_filename VARCHAR(255) NOT NULL UNIQUE,
                file_hash CHAR(64) NOT NULL UNIQUE,
                file_size BIGINT NOT NULL,
                total_pages INT NOT NULL,
                document_type VARCHAR(100) NOT NULL,
                processing_status VARCHAR(50) NOT NULL,
                uploaded_at VARCHAR(40) NOT NULL
            ) ENGINE=InnoDB
        ''')

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_pages (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                document_id CHAR(36) NOT NULL,
                pdf_page_number INT NOT NULL,
                printed_page_number VARCHAR(50),
                extracted_text LONGTEXT,
                headings_json JSON,
                tables_json JSON,
                character_count INT NOT NULL DEFAULT 0,
                extraction_status VARCHAR(50) NOT NULL,
                CONSTRAINT fk_document_pages
                    FOREIGN KEY (document_id)
                    REFERENCES documents(document_id)
                    ON DELETE CASCADE,
                CONSTRAINT uq_document_page
                    UNIQUE(document_id, pdf_page_number)
            ) ENGINE=InnoDB
        """)
        connection.commit()
    finally :
        cursor.close()
        connection.close()