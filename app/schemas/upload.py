from pydantic import BaseModel

class PresignedUrlRequest(BaseModel):
    filename: str
    file_type: str

class PresignedUrlResponse(BaseModel):
    upload_url: str
    file_url: str
    fields: dict = {}

class UploadConfirmRequest(BaseModel):
    file_url: str
