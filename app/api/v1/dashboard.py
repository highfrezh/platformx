from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.dashboard import MemberDashboardOut, AdminDashboardOut
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

@router.get("/member", response_model=MemberDashboardOut)
async def get_member_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get aggregated financial overview for a regular member."""
    return await DashboardService.get_member_dashboard(db, current_user.id)

@router.get("/admin/{org_id}", response_model=AdminDashboardOut)
async def get_admin_dashboard(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get administrative overview for an organization (Admin only)."""
    return await DashboardService.get_admin_dashboard(db, current_user.id, org_id)
