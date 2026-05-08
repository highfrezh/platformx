from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from fastapi import HTTPException, status
from app.models.plan import Plan, PlanType, PlanMembership, RotationCycle, CycleStatus
from app.models.organization import Membership, MemberRole
from app.schemas.plan import PlanCreate
from datetime import datetime, timedelta

class PlanService:
    @staticmethod
    async def create_plan(db: AsyncSession, user_id: str, org_id: str, plan_in: PlanCreate):
        # Verify user is ADMIN of the organization
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == org_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only organization admins can create plans."
            )
        
        new_plan = Plan(
            organization_id=org_id,
            plan_type=plan_in.plan_type,
            name=plan_in.name,
            description=plan_in.description,
            contribution_frequency=plan_in.contribution_frequency,
            fixed_amount=plan_in.fixed_amount
        )
        db.add(new_plan)
        await db.commit()
        await db.refresh(new_plan)
        return new_plan

    @staticmethod
    async def join_plan(db: AsyncSession, user_id: str, plan_id: str):
        # Get the plan
        result = await db.execute(select(Plan).where(Plan.id == plan_id))
        plan = result.scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
            
        # Verify user is a member of the plan's organization
        org_member = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id
            )
        )
        if not org_member.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You must be a member of the organization to join this plan."
            )
            
        # Check if already a member of the plan
        plan_member = await db.execute(
            select(PlanMembership).where(
                PlanMembership.plan_id == plan_id,
                PlanMembership.user_id == user_id
            )
        )
        if plan_member.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already a member of this plan."
            )
            
        new_membership = PlanMembership(plan_id=plan_id, user_id=user_id)
        db.add(new_membership)
        
        # If ROTATIONAL, create a rotation cycle for this user
        if plan.plan_type == PlanType.ROTATIONAL:
            # Find the next ordinal
            count_result = await db.execute(
                select(func.count(RotationCycle.id)).where(RotationCycle.plan_id == plan_id)
            )
            ordinal = count_result.scalar() + 1
            
            # Simple due date calculation (e.g. 1 month apart)
            # In a real app, this would be based on the frequency and start date
            due_date = datetime.now() + timedelta(days=30 * ordinal)
            
            cycle = RotationCycle(
                plan_id=plan_id,
                payout_user_id=user_id,
                ordinal=ordinal,
                due_date=due_date
            )
            db.add(cycle)
            
        await db.commit()
        await db.refresh(new_membership)
        return new_membership

    @staticmethod
    async def list_plans(db: AsyncSession, org_id: str):
        result = await db.execute(select(Plan).where(Plan.organization_id == org_id))
        return result.scalars().all()

    @staticmethod
    async def get_plan(db: AsyncSession, plan_id: str):
        result = await db.execute(select(Plan).where(Plan.id == plan_id))
        plan = result.scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
        return plan
