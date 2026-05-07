from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.organization import OrganizationCreate, OrganizationOut, MembershipOut, JoinRequest
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])

@router.post("/", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_in: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await OrganizationService.create_organization(db, current_user.id, org_in)

@router.post("/join", response_model=MembershipOut)
async def join_organization(
    join_in: JoinRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await OrganizationService.join_organization(db, current_user.id, join_in.invite_code)

@router.get("/me", response_model=List[OrganizationOut])
async def get_my_organizations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return await OrganizationService.get_user_organizations(db, current_user.id)
