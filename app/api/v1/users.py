from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.user_stats import UserStatsOut
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])

@router.get("/{user_id}/stats", response_model=UserStatsOut)
async def get_user_stats(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get or create statistics for a specific user."""
    # Any logged in user can view stats of another (for trust verification)
    stats = await UserService.get_or_create_stats(db, user_id)
    return stats
