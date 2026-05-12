from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.contribution import Contribution, ContributionStatus
from app.models.plan import Plan, PlanMembership
from app.models.organization import Membership, MemberRole
from app.models.user_stats import UserStats
from app.schemas.dashboard import MemberDashboardOut, AdminDashboardOut

class DashboardService:
    @staticmethod
    async def get_member_dashboard(db: AsyncSession, user_id: str) -> MemberDashboardOut:
        # Get stats
        stats_result = await db.execute(select(UserStats).where(UserStats.user_id == user_id))
        stats = stats_result.scalar_one_or_none()
        
        # Get total contributions count/amount
        total_result = await db.execute(
            select(func.sum(Contribution.amount))
            .where(Contribution.user_id == user_id, Contribution.status == ContributionStatus.APPROVED)
        )
        total_amount = total_result.scalar() or 0
        
        # Active plans
        plans_count_result = await db.execute(
            select(func.count(PlanMembership.id)).where(PlanMembership.user_id == user_id)
        )
        plans_count = plans_count_result.scalar() or 0
        
        # Recent activity
        activity_result = await db.execute(
            select(Contribution).where(Contribution.user_id == user_id).order_by(Contribution.created_at.desc()).limit(5)
        )
        recent_activity = activity_result.scalars().all()
        
        on_time_pct = 0
        if stats and stats.total_contributions > 0:
            on_time_pct = (stats.on_time_count / stats.total_contributions) * 100

        return MemberDashboardOut(
            total_contributions=total_amount,
            active_plans_count=plans_count,
            recent_activity=recent_activity,
            streak=stats.current_streak if stats else 0,
            on_time_percentage=on_time_pct
        )

    @staticmethod
    async def get_admin_dashboard(db: AsyncSession, user_id: str, org_id: str) -> AdminDashboardOut:
        # Verify admin
        admin_check = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == org_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_check.scalar_one_or_none():
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Not authorized for this organization's dashboard.")

        # Total collected
        total_result = await db.execute(
            select(func.sum(Contribution.amount))
            .join(Plan, Contribution.plan_id == Plan.id)
            .where(Plan.organization_id == org_id, Contribution.status == ContributionStatus.APPROVED)
        )
        total_amount = total_result.scalar() or 0
        
        # Pending approvals
        pending_result = await db.execute(
            select(func.count(Contribution.id))
            .join(Plan, Contribution.plan_id == Plan.id)
            .where(Plan.organization_id == org_id, Contribution.status == ContributionStatus.PENDING)
        )
        pending_count = pending_result.scalar() or 0
        
        # Total members
        members_result = await db.execute(
            select(func.count(Membership.id)).where(Membership.organization_id == org_id)
        )
        members_count = members_result.scalar() or 0
        
        # Active plans
        plans_result = await db.execute(
            select(func.count(Plan.id)).where(Plan.organization_id == org_id)
        )
        plans_count = plans_result.scalar() or 0
        
        # Recent submissions
        submissions_result = await db.execute(
            select(Contribution)
            .join(Plan, Contribution.plan_id == Plan.id)
            .where(Plan.organization_id == org_id)
            .order_by(Contribution.created_at.desc())
            .limit(10)
        )
        recent_submissions = submissions_result.scalars().all()

        return AdminDashboardOut(
            total_collected=total_amount,
            pending_approvals_count=pending_count,
            total_members_count=members_count,
            active_plans_count=plans_count,
            recent_submissions=recent_submissions
        )
