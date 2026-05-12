from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from app.models.user import User
from app.models.user_stats import UserStats
from app.models.contribution import Contribution, ContributionStatus
from app.models.organization import Organization
from app.schemas.user_stats import UserStatsOut

class SuperadminService:
    @staticmethod
    async def get_user_detailed_stats(db: AsyncSession, user_id: str):
        result = await db.execute(select(UserStats).where(UserStats.user_id == user_id))
        stats = result.scalar_one_or_none()
        
        # Get more details like total value saved by this user
        value_result = await db.execute(
            select(func.sum(Contribution.amount))
            .where(Contribution.user_id == user_id, Contribution.status == ContributionStatus.APPROVED)
        )
        total_saved = value_result.scalar() or 0
        
        return {
            "stats": stats,
            "total_saved_value": total_saved
        }

    @staticmethod
    async def get_trust_analytics(db: AsyncSession, limit: int = 20):
        """Get top performers and high-risk users."""
        # Top Streaks
        top_streaks_result = await db.execute(
            select(User.email, UserStats.current_streak, UserStats.on_time_count)
            .join(UserStats)
            .order_by(desc(UserStats.current_streak))
            .limit(limit)
        )
        
        # High Risk (Most missed)
        risk_result = await db.execute(
            select(User.email, UserStats.missed_count, UserStats.late_count)
            .join(UserStats)
            .where(UserStats.missed_count > 0)
            .order_by(desc(UserStats.missed_count))
            .limit(limit)
        )
        
        return {
            "top_performers": [
                {"email": r[0], "streak": r[1], "on_time": r[2]} for r in top_streaks_result.all()
            ],
            "high_risk_users": [
                {"email": r[0], "missed": r[1], "late": r[2]} for r in risk_result.all()
            ]
        }

    @staticmethod
    async def get_global_contribution_trends(db: AsyncSession):
        """Get monthly contribution volume for the last 6 months."""
        # This is a simplified version
        result = await db.execute(
            select(
                func.date_format(Contribution.created_at, '%Y-%m').label('month'),
                func.sum(Contribution.amount).label('total_amount'),
                func.count(Contribution.id).label('count')
            )
            .where(Contribution.status == ContributionStatus.APPROVED)
            .group_by('month')
            .order_by('month')
            .limit(6)
        )
        
        return [{"month": r[0], "amount": float(r[1]), "count": r[2]} for r in result.all()]
