from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.contribution import Contribution, ContributionStatus
from app.models.plan import Plan, PlanMembership
from app.models.organization import Membership
from app.schemas.report import ReportSummaryOut, PlanReportOut
import io
from datetime import datetime, timedelta

class ReportService:
    @staticmethod
    async def get_summary(db: AsyncSession, org_id: str, period: str = "monthly") -> ReportSummaryOut:
        # Determine time range
        now = datetime.now()
        if period == "daily":
            start_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "weekly":
            start_date = now - timedelta(days=now.weekday())
        else: # monthly
            start_date = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        # Query stats
        result = await db.execute(
            select(
                func.sum(Contribution.amount),
                func.count(Contribution.id),
                Contribution.status
            )
            .join(Plan, Contribution.plan_id == Plan.id)
            .where(Plan.organization_id == org_id, Contribution.created_at >= start_date)
            .group_by(Contribution.status)
        )
        
        rows = result.all()
        stats = {status: (amt or 0, count or 0) for amt, count, status in rows}
        
        approved_amt, approved_count = stats.get(ContributionStatus.APPROVED, (0, 0))
        pending_amt, pending_count = stats.get(ContributionStatus.PENDING, (0, 0))
        rejected_amt, rejected_count = stats.get(ContributionStatus.REJECTED, (0, 0))

        return ReportSummaryOut(
            total_contributions=approved_amt + pending_amt + rejected_amt,
            approved_amount=approved_amt,
            pending_amount=pending_amt,
            rejected_amount=rejected_amt,
            total_count=approved_count + pending_count + rejected_count,
            period=period
        )

    @staticmethod
    async def get_plan_report(db: AsyncSession, plan_id: str) -> PlanReportOut:
        result = await db.execute(select(Plan).where(Plan.id == plan_id))
        plan = result.scalar_one_or_none()
        
        member_count = await db.execute(select(func.count(PlanMembership.id)).where(PlanMembership.plan_id == plan_id))
        
        stats_result = await db.execute(
            select(
                func.sum(Contribution.amount),
                func.max(Contribution.created_at),
                Contribution.status
            )
            .where(Contribution.plan_id == plan_id)
            .group_by(Contribution.status)
        )
        
        rows = stats_result.all()
        approved_amt = sum(amt for amt, _, status in rows if status == ContributionStatus.APPROVED)
        pending_amt = sum(amt for amt, _, status in rows if status == ContributionStatus.PENDING)
        last_at = max((at for _, at, _ in rows if at), default=None)

        return PlanReportOut(
            plan_id=plan_id,
            plan_name=plan.name,
            total_members=member_count.scalar() or 0,
            total_collected=approved_amt,
            pending_amount=pending_amt,
            last_contribution_at=last_at
        )

    @staticmethod
    async def export_excel(db: AsyncSession, org_id: str):
        # We'll implement this once openpyxl is available
        # For now, return a placeholder
        pass
