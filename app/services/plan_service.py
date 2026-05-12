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
    async def join_plan(db: AsyncSession, user_id: str, plan_id: str, join_in: any = None):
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
            
        new_membership = PlanMembership(
            plan_id=plan_id, 
            user_id=user_id,
            target_amount=join_in.target_amount if join_in else None,
            target_frequency=join_in.target_frequency if join_in else None
        )
        db.add(new_membership)
        
        # If ROTATIONAL, create a rotation cycle for this user
        if plan.plan_type == PlanType.ROTATIONAL:
            # Find the next ordinal
            count_result = await db.execute(
                select(func.count(RotationCycle.id)).where(RotationCycle.plan_id == plan_id)
            )
            ordinal = count_result.scalar() + 1
            
            # Simple due date calculation (e.g. 1 month apart)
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

    @staticmethod
    async def update_plan(db: AsyncSession, user_id: str, plan_id: str, plan_update: any):
        plan = await PlanService.get_plan(db, plan_id)
        
        # Verify user is ADMIN of the organization
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only organization admins can update plans.")

        if plan_update.name: plan.name = plan_update.name
        if plan_update.description: plan.description = plan_update.description
        if plan_update.contribution_frequency: plan.contribution_frequency = plan_update.contribution_frequency
        if plan_update.fixed_amount is not None: plan.fixed_amount = plan_update.fixed_amount

        await db.commit()
        await db.refresh(plan)
        return plan

    @staticmethod
    async def delete_plan(db: AsyncSession, user_id: str, plan_id: str):
        plan = await PlanService.get_plan(db, plan_id)
        
        # Verify user is ADMIN of the organization
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only organization admins can delete plans.")

        await db.delete(plan)
        await db.commit()
        return {"detail": "Plan deleted successfully."}

    @staticmethod
    async def get_plan_members(db: AsyncSession, plan_id: str):
        from app.models.user import User
        result = await db.execute(
            select(User.id.label("user_id"), User.email, PlanMembership.joined_at)
            .join(PlanMembership, User.id == PlanMembership.user_id)
            .where(PlanMembership.plan_id == plan_id)
        )
        return result.all()

    @staticmethod
    async def list_cycles(db: AsyncSession, plan_id: str):
        result = await db.execute(select(RotationCycle).where(RotationCycle.plan_id == plan_id).order_by(RotationCycle.ordinal))
        return result.scalars().all()

    @staticmethod
    async def create_cycle(db: AsyncSession, user_id: str, plan_id: str, cycle_in: any):
        plan = await PlanService.get_plan(db, plan_id)
        
        # Verify user is ADMIN
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only organization admins can manage cycles.")

        new_cycle = RotationCycle(
            plan_id=plan_id,
            payout_user_id=cycle_in.payout_user_id,
            ordinal=cycle_in.ordinal,
            due_date=cycle_in.due_date
        )
        db.add(new_cycle)
        await db.commit()
        await db.refresh(new_cycle)
        return new_cycle

    @staticmethod
    async def update_cycle_status(db: AsyncSession, user_id: str, cycle_id: str, status_update: any):
        result = await db.execute(select(RotationCycle).where(RotationCycle.id == cycle_id))
        cycle = result.scalar_one_or_none()
        if not cycle:
            raise HTTPException(status_code=404, detail="Cycle not found")
        
        # Verify user is ADMIN
        plan = await PlanService.get_plan(db, cycle.plan_id)
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == plan.organization_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not result.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only organization admins can update cycle status.")

        cycle.status = status_update.status
        await db.commit()
        await db.refresh(cycle)
        return cycle
