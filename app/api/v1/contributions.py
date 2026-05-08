from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.contribution import ContributionCreate, ContributionOut, ContributionProcess
from app.services.contribution_service import ContributionService

router = APIRouter(prefix="/contributions", tags=["contributions"])

@router.post("/", response_model=ContributionOut, status_code=status.HTTP_201_CREATED)
async def submit_contribution(
    contrib_in: ContributionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await ContributionService.submit_contribution(db, current_user.id, contrib_in)

@router.patch("/{contribution_id}/process", response_model=ContributionOut)
async def process_contribution(
    contribution_id: str,
    process_in: ContributionProcess,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await ContributionService.process_contribution(db, current_user.id, contribution_id, process_in)

@router.get("/me", response_model=List[ContributionOut])
async def get_my_contributions(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await ContributionService.get_user_contributions(db, current_user.id)

@router.get("/plan/{plan_id}", response_model=List[ContributionOut])
async def get_plan_contributions(
    plan_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await ContributionService.get_plan_contributions(db, current_user.id, plan_id)
