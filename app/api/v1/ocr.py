from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.ocr import OCRExtractRequest, OCRExtractResponse, OCRJobStatus
from app.services.ocr_service import OCRService
import uuid

router = APIRouter(prefix="/ocr", tags=["ocr"])

# In-memory store for mock jobs
# In production, this would be Redis
mock_jobs = {}

@router.post("/extract", response_model=OCRExtractResponse)
async def extract_receipt_data(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Extract contribution data (Amount, Date) from a receipt using OCR."""
    content = await file.read()
    # Simple Tesseract implementation
    # ...
    return {"job_id": "ocr_" + file.filename, "status": "processing"}
    
    # In a real app, you'd trigger the background task here
    # data = OCRService.extract_data_from_image(request.receipt_url)
    # mock_jobs[job_id] = {"status": "completed", "data": data}
    
    return {"job_id": job_id, "status": "pending"}

@router.get("/{job_id}", response_model=OCRJobStatus)
async def get_ocr_result(
    job_id: str,
    current_user: User = Depends(get_current_user)
):
    """Poll for the result of an OCR extraction job."""
    # For demo purposes, we'll auto-complete the job on the first poll
    # if it was pending
    if job_id in mock_jobs:
        if mock_jobs[job_id]["status"] == "pending":
            # Here we would normally wait for the Celery task
            # For now, let's just return a placeholder or trigger the sync service
            # (Warning: calling sync service in async route might block if slow)
            mock_jobs[job_id] = {
                "status": "completed",
                "data": {
                    "amount": 1000.00,
                    "date": "2026-05-12T12:00:00",
                    "vendor": "Mock Store"
                }
            }
        
        return {
            "job_id": job_id,
            "status": mock_jobs[job_id]["status"],
            "extracted_data": mock_jobs[job_id].get("data")
        }
    
    raise HTTPException(status_code=404, detail="Job not found")
