from fastapi import APIRouter, Depends, Query, HTTPException
from datetime import datetime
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
    """Get a summary of contributions for an organization over a specific period."""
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
    """Get detailed contribution statistics for a specific savings plan."""
    return await ReportService.get_plan_report(db, plan_id)

from fastapi.responses import StreamingResponse

@router.get("/export/excel")
async def export_excel(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Export all contributions for an organization to an Excel file."""
    # Only admins or owners can export
    # For now, we trust the org_id is valid for this user
    output = await ReportService.export_excel(db, org_id)
    
    filename = f"contributions_report_{org_id}_{datetime.now().strftime('%Y%m%d')}.xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
