from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List
from app.database.session import get_db
from app.api.deps import get_superadmin
from app.models.user import User, UserRole
from app.models.organization import Organization
from app.models.contribution import Contribution
from app.schemas.user import UserOut
from app.schemas.organization import OrganizationOut

from app.services.superadmin_service import SuperadminService

router = APIRouter(prefix="/superadmin", tags=["superadmin"])

@router.get("/users", response_model=List[UserOut])
async def list_all_users(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """List all users on the platform."""
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return result.scalars().all()

@router.get("/users/{user_id}/detailed-stats")
async def get_user_detailed_stats(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """Get full financial behavior profile for any user (Superadmin only)."""
    return await SuperadminService.get_user_detailed_stats(db, user_id)

@router.get("/analytics/trust-scores")
async def get_trust_analytics(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """Get leaderboard and risk analysis for trust scores."""
    return await SuperadminService.get_trust_analytics(db)

@router.get("/analytics/trends")
async def get_platform_trends(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """Get global contribution volume trends (Superadmin only)."""
    return await SuperadminService.get_global_contribution_trends(db)

@router.get("/organizations", response_model=List[OrganizationOut])
async def list_all_organizations(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """List every organization on the platform (Superadmin only)."""
    result = await db.execute(select(Organization).order_by(Organization.created_at.desc()))
    return result.scalars().all()

@router.get("/stats")
async def get_platform_stats(
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """Global platform statistics for administrative overview."""
    user_count = await db.execute(select(func.count(User.id)))
    org_count = await db.execute(select(func.count(Organization.id)))
    total_processed = await db.execute(select(func.sum(Contribution.amount)))
    
    return {
        "total_users": user_count.scalar() or 0,
        "total_organizations": org_count.scalar() or 0,
        "total_value_processed": total_processed.scalar() or 0,
    }

@router.patch("/users/{user_id}/verify")
async def verify_user_manually(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    admin: User = Depends(get_superadmin)
):
    """Manually verify a user's account status."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.is_verified = True
    await db.commit()
    return {"detail": f"User {user.email} verified successfully."}
