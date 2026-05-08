from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.plan import PlanCreate, PlanOut, PlanMembershipOut
from app.services.plan_service import PlanService

router = APIRouter(prefix="/plans", tags=["plans"])

@router.post("/org/{org_id}", response_model=PlanOut, status_code=status.HTTP_201_CREATED)
async def create_plan(
    org_id: str,
    plan_in: PlanCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await PlanService.create_plan(db, current_user.id, org_id, plan_in)

@router.post("/{plan_id}/join", response_model=PlanMembershipOut)
async def join_plan(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await PlanService.join_plan(db, current_user.id, plan_id)

@router.get("/org/{org_id}", response_model=List[PlanOut])
async def list_plans(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await PlanService.list_plans(db, org_id)

@router.get("/{plan_id}", response_model=PlanOut)
async def get_plan(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await PlanService.get_plan(db, plan_id)
