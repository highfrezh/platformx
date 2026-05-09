from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.user_stats import UserStatsOut
from app.services.user_service import UserService

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/me", response_model=UserStatsOut)
async def get_my_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    stats = await UserService.get_or_create_stats(db, current_user.id)
    return stats
