from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.user import User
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
        from openpyxl import Workbook
        from openpyxl.styles import Font
        
        # Get all contributions for the organization
        result = await db.execute(
            select(
                Contribution.id,
                Contribution.amount,
                Contribution.status,
                Contribution.created_at,
                User.full_name,
                Plan.name.label("plan_name")
            )
            .join(User, Contribution.user_id == User.id)
            .join(Plan, Contribution.plan_id == Plan.id)
            .where(Plan.organization_id == org_id)
            .order_by(Contribution.created_at.desc())
        )
        contributions = result.all()

        # Create Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "Contributions Report"

        # Header
        headers = ["Date", "Member Name", "Plan", "Amount", "Status", "ID"]
        ws.append(headers)
        
        # Style headers
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Data
        for c in contributions:
            ws.append([
                c.created_at.strftime("%Y-%m-%d %H:%M"),
                c.full_name or "N/A",
                c.plan_name,
                float(c.amount),
                c.status.value,
                c.id
            ])

        # Adjust column width
        for col in ws.columns:
            max_length = 0
            column = col[0].column_letter
            for cell in col:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = (max_length + 2)
            ws.column_dimensions[column].width = adjusted_width

        # Save to memory
        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return output
