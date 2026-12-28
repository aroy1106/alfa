from pydantic import BaseModel

class DocumentUploadResponse (BaseModel) :
    document_id : str
    filename : str
    file_size : int
    total_pages : int
    document_type : str
    processing_status : str
    message : str