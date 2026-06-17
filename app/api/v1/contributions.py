from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.contribution import ContributionCreate, ContributionOut, ContributionProcess
from app.schemas.ocr import OCROverrideRequest
from app.services.contribution_service import ContributionService

router = APIRouter(prefix="/contributions", tags=["contributions"])

@router.post("/", response_model=ContributionOut, status_code=status.HTTP_201_CREATED)
async def submit_contribution(
    contrib_in: ContributionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Submit a new contribution (proof of payment) for a plan."""
    return await ContributionService.submit_contribution(db, current_user.id, contrib_in)

@router.patch("/{contribution_id}/process", response_model=ContributionOut)
async def process_contribution(
    contribution_id: str,
    process_in: ContributionProcess,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Approve or Reject a contribution (Admin only)."""
    return await ContributionService.process_contribution(db, current_user.id, contribution_id, process_in)

@router.patch("/{contribution_id}/ocr-override", response_model=ContributionOut)
async def ocr_override(
    contribution_id: str,
    override_in: OCROverrideRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Manually override OCR-extracted values for a contribution."""
    return await ContributionService.ocr_override(db, current_user.id, contribution_id, override_in)

@router.get("/", response_model=List[ContributionOut])
@router.get("/me", response_model=List[ContributionOut])
async def get_my_contributions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all contributions submitted by the current user."""
    return await ContributionService.get_user_contributions(db, current_user.id)

@router.get("/plan/{plan_id}", response_model=List[ContributionOut])
async def get_plan_contributions(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all contributions for a specific savings plan."""
    return await ContributionService.get_plan_contributions(db, current_user.id, plan_id)

@router.post("/upload-receipt")
async def upload_receipt(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user)
):
    """Upload a receipt image or PDF to temporary storage."""
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "application/pdf"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only JPEG, PNG, and PDF are allowed."
        )
        
    content = await file.read()
    try:
        url = s3_service.upload_file(content, file.filename, file.content_type)
        return {"url": url}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e)
        )

@router.get("/{contribution_id}", response_model=ContributionOut)
async def get_contribution(
    contribution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed information about a specific contribution."""
    return await ContributionService.get_contribution(db, current_user.id, contribution_id)

@router.patch("/{contribution_id}", response_model=ContributionOut)
async def update_contribution(
    contribution_id: str,
    amount: float = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a pending contribution (Amount only)."""
    return await ContributionService.update_contribution(db, current_user.id, contribution_id, amount)

@router.delete("/{contribution_id}")
async def delete_contribution(
    contribution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a pending contribution."""
    return await ContributionService.delete_contribution(db, current_user.id, contribution_id)

@router.post("/{contribution_id}/approve", response_model=ContributionOut)
async def approve_contribution(
    contribution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.schemas.contribution import ContributionProcess
    from app.models.contribution import ContributionStatus
    process_in = ContributionProcess(status=ContributionStatus.APPROVED, admin_notes="Approved via quick action")
    return await ContributionService.process_contribution(db, current_user.id, contribution_id, process_in)

@router.post("/{contribution_id}/reject", response_model=ContributionOut)
async def reject_contribution(
    contribution_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.schemas.contribution import ContributionProcess
    from app.models.contribution import ContributionStatus
    process_in = ContributionProcess(status=ContributionStatus.REJECTED, admin_notes="Rejected via quick action")
    return await ContributionService.process_contribution(db, current_user.id, contribution_id, process_in)
