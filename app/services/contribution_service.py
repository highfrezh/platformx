from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from datetime import datetime
from app.models.contribution import Contribution, ContributionStatus
from app.models.plan import Plan, PlanMembership
from app.models.organization import Membership, MemberRole
from app.services.ocr_service import OCRService
from app.services.user_service import UserService
from app.services.email_service import email_service
from app.schemas.contribution import ContributionCreate, ContributionProcess
from app.models.user import User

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
        
        # Trigger OCR synchronously if a receipt is provided
        if new_contrib.receipt_url:
            results = OCRService.extract_data_from_image(new_contrib.receipt_url)
            if results:
                new_contrib.extracted_amount = results.get("amount")
                new_contrib.extracted_date = results.get("date")
                await db.commit()
                await db.refresh(new_contrib)
            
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
        
        # Get user for email notification
        user_result = await db.execute(select(User).where(User.id == contrib.user_id))
        user = user_result.scalar_one_or_none()
        
        if contrib.status == ContributionStatus.APPROVED:
            await UserService.update_stats_on_contribution(db, contrib.user_id, is_on_time=True)
            if user:
                email_service.send_email(
                    user.email,
                    "Contribution Approved",
                    f"Your contribution of {contrib.amount} has been approved."
                )
        elif contrib.status == ContributionStatus.REJECTED:
            if user:
                email_service.send_email(
                    user.email,
                    "Contribution Rejected",
                    f"Your contribution of {contrib.amount} was rejected. Notes: {contrib.admin_notes}"
                )
            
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
            
        return result.scalars().all()

    @staticmethod
    async def ocr_override(db: AsyncSession, user_id: str, contrib_id: str, override_in: any):
        result = await db.execute(select(Contribution).where(Contribution.id == contrib_id))
        contrib = result.scalar_one_or_none()
        if not contrib:
            raise HTTPException(status_code=404, detail="Contribution not found")
        
        # Check if pending
        if contrib.status != ContributionStatus.PENDING:
            raise HTTPException(status_code=400, detail="Can only override data for pending contributions.")

        # Check permission
        is_owner = (contrib.user_id == user_id)
        
        plan_result = await db.execute(select(Plan).where(Plan.id == contrib.plan_id))
        plan = plan_result.scalar_one_or_none()
        
        admin_check = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        is_admin = admin_check.scalar_one_or_none() is not None

        if not (is_owner or is_admin):
            raise HTTPException(status_code=403, detail="Not authorized to override this data.")

        contrib.extracted_amount = override_in.amount
        contrib.extracted_date = override_in.date
        
        await db.commit()
        await db.refresh(contrib)
        return contrib

    @staticmethod
    async def get_contribution(db: AsyncSession, user_id: str, contrib_id: str):
        result = await db.execute(select(Contribution).where(Contribution.id == contrib_id))
        contrib = result.scalar_one_or_none()
        if not contrib:
            raise HTTPException(status_code=404, detail="Contribution not found")
        return contrib

    @staticmethod
    async def update_contribution(db: AsyncSession, user_id: str, contrib_id: str, amount: float = None):
        result = await db.execute(select(Contribution).where(Contribution.id == contrib_id))
        contrib = result.scalar_one_or_none()
        if not contrib:
            raise HTTPException(status_code=404, detail="Contribution not found")
        
        if contrib.user_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to update this contribution.")
            
        if contrib.status != ContributionStatus.PENDING:
            raise HTTPException(status_code=400, detail="Can only update pending contributions.")

        if amount:
            contrib.amount = amount
        
        await db.commit()
        await db.refresh(contrib)
        return contrib

    @staticmethod
    async def delete_contribution(db: AsyncSession, user_id: str, contrib_id: str):
        result = await db.execute(select(Contribution).where(Contribution.id == contrib_id))
        contrib = result.scalar_one_or_none()
        if not contrib:
            raise HTTPException(status_code=404, detail="Contribution not found")
        
        if contrib.user_id != user_id:
            raise HTTPException(status_code=403, detail="Not authorized to delete this contribution.")
            
        if contrib.status != ContributionStatus.PENDING:
            raise HTTPException(status_code=400, detail="Can only delete pending contributions.")

        await db.delete(contrib)
        await db.commit()
        return {"detail": "Contribution deleted successfully."}
