from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal

class OCRExtractRequest(BaseModel):
    receipt_url: str

class OCRExtractResponse(BaseModel):
    job_id: str
    status: str # pending, completed, failed

class OCRJobStatus(BaseModel):
    job_id: str
    status: str
    extracted_data: Optional[dict] = None # amount, date, etc.
    error: Optional[str] = None

class OCROverrideRequest(BaseModel):
    amount: Decimal
    date: datetime
