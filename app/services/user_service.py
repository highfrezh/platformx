from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.user import User
from app.schemas.user import UserCreate
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token

class UserService:
    @staticmethod
    async def register_user(db: AsyncSession, user_in: UserCreate):
        result = await db.execute(select(User).where(User.email == user_in.email))
        user = result.scalar_one_or_none()
        if user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User with this email already exists."
            )
        
        new_user = User(
            email=user_in.email,
            hashed_password=get_password_hash(user_in.password),
            full_name=user_in.full_name
        )
        db.add(new_user)
        await db.commit()
        await db.refresh(new_user)
        return new_user

    @staticmethod
    async def authenticate_user(db: AsyncSession, email: str, password: str):
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.hashed_password):
            return None
        
        if not user.is_active:
            raise HTTPException(status_code=400, detail="Inactive user")
            
        return user

    @staticmethod
    async def get_or_create_stats(db: AsyncSession, user_id: str):
        from app.models.user_stats import UserStats
        result = await db.execute(select(UserStats).where(UserStats.user_id == user_id))
        stats = result.scalar_one_or_none()
        if not stats:
            stats = UserStats(user_id=user_id)
            db.add(stats)
            await db.commit()
            await db.refresh(stats)
        return stats

    @staticmethod
    async def update_stats_on_contribution(db: AsyncSession, user_id: str, is_on_time: bool = True):
        stats = await UserService.get_or_create_stats(db, user_id)
        stats.total_contributions += 1
        if is_on_time:
            stats.on_time_count += 1
            stats.current_streak += 1
        else:
            stats.late_count += 1
            stats.current_streak = 0
            
        await db.commit()
        await db.refresh(stats)
        return stats
