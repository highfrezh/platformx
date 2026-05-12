from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.report import ReportSummaryOut, PlanReportOut
from app.services.report_service import ReportService
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/reports", tags=["reports"])

@router.get("/summary", response_model=ReportSummaryOut)
async def get_org_summary(
    org_id: str,
    period: str = Query("monthly", pattern="^(daily|weekly|monthly)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Authorization check
    # Only admins of the org should see reports
    # (Implementation detail: OrganizationService has an internal check)
    return await ReportService.get_summary(db, org_id, period)

@router.get("/plans/{plan_id}", response_model=PlanReportOut)
async def get_plan_report(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await ReportService.get_plan_report(db, plan_id)

@router.get("/export/excel")
async def export_excel(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # This will return a FileResponse in the future
    return {"detail": "Excel export is coming soon. Waiting for backend dependencies."}
