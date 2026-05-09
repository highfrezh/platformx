from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from datetime import datetime
from app.models.contribution import Contribution, ContributionStatus
from app.models.plan import Plan, PlanMembership
from app.models.organization import Membership, MemberRole
from app.schemas.contribution import ContributionCreate, ContributionProcess
from app.tasks.ocr_tasks import process_receipt_ocr
from app.services.user_service import UserService

class ContributionService:
    @staticmethod
    async def submit_contribution(db: AsyncSession, user_id: str, contrib_in: ContributionCreate):
        # Verify user is a member of the plan
        result = await db.execute(
            select(PlanMembership).where(
                PlanMembership.plan_id == contrib_in.plan_id,
                PlanMembership.user_id == user_id
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You must be a member of the plan to submit a contribution."
            )
            
        new_contrib = Contribution(
            user_id=user_id,
            plan_id=contrib_in.plan_id,
            cycle_id=contrib_in.cycle_id,
            amount=contrib_in.amount,
            receipt_url=contrib_in.receipt_url,
            status=ContributionStatus.PENDING
        )
        db.add(new_contrib)
        await db.commit()
        await db.refresh(new_contrib)
        
        # Trigger OCR if a receipt is provided
        if new_contrib.receipt_url:
            process_receipt_ocr.delay(new_contrib.id, new_contrib.receipt_url)
            
        return new_contrib

    @staticmethod
    async def process_contribution(db: AsyncSession, admin_id: str, contrib_id: str, process_in: ContributionProcess):
        # Get contribution and plan/org details
        result = await db.execute(
            select(Contribution).where(Contribution.id == contrib_id)
        )
        contrib = result.scalar_one_or_none()
        if not contrib:
            raise HTTPException(status_code=404, detail="Contribution not found")
            
        # Get plan to find organization
        plan_result = await db.execute(select(Plan).where(Plan.id == contrib.plan_id))
        plan = plan_result.scalar_one_or_none()
        
        # Verify admin permissions in the organization
        admin_member = await db.execute(
            select(Membership).where(
                Membership.user_id == admin_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_member.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organization admins can process contributions."
            )
            
        if process_in.status not in [ContributionStatus.APPROVED, ContributionStatus.REJECTED]:
            raise HTTPException(status_code=400, detail="Invalid status. Use approved or rejected.")
            
        contrib.status = process_in.status
        contrib.admin_notes = process_in.admin_notes
        contrib.processed_at = datetime.now()
        
        await db.commit()
        await db.refresh(contrib)
        
        # Trigger stats update if approved
        if contrib.status == ContributionStatus.APPROVED:
            # Simple assumption for MVP: if approved, it's considered on time
            await UserService.update_stats_on_contribution(db, contrib.user_id, is_on_time=True)
            
        return contrib

    @staticmethod
    async def get_user_contributions(db: AsyncSession, user_id: str):
        result = await db.execute(
            select(Contribution).where(Contribution.user_id == user_id).order_by(Contribution.submitted_at.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def get_plan_contributions(db: AsyncSession, admin_id: str, plan_id: str):
        # Get plan to find organization
        plan_result = await db.execute(select(Plan).where(Plan.id == plan_id))
        plan = plan_result.scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
            
        # Verify admin permissions
        admin_member = await db.execute(
            select(Membership).where(
                Membership.user_id == admin_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_member.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organization admins can view all plan contributions."
            )
            
        result = await db.execute(
            select(Contribution).where(Contribution.plan_id == plan_id).order_by(Contribution.submitted_at.desc())
        )
        return result.scalars().all()
