import sqlite3

connection = sqlite3.connect(
    "backend/storage/metadata/documents.db"
)

connection.row_factory = sqlite3.Row

documents = connection.execute(
    "SELECT * FROM documents"
).fetchall()

for document in documents:
    print(dict(document))

connection.close()