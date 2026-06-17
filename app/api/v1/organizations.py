from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.organization import (
    OrganizationCreate, OrganizationOut, MembershipOut, JoinRequest,
    OrganizationUpdate, MemberRoleUpdate, MemberOut
)
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["organizations"])

@router.post("/", response_model=OrganizationOut, status_code=status.HTTP_201_CREATED)
async def create_organization(
    org_in: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new organization (Collector or Cooperative)."""
    return await OrganizationService.create_organization(db, current_user.id, org_in)

@router.patch("/{org_id}", response_model=OrganizationOut)
async def update_organization(
    org_id: str,
    org_update: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update organization settings (Owner only)."""
    return await OrganizationService.update_organization(db, current_user.id, org_id, org_update)

@router.delete("/{org_id}")
async def delete_organization(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete an organization (Owner only)."""
    return await OrganizationService.delete_organization(db, current_user.id, org_id)

@router.post("/join", response_model=MembershipOut)
async def join_organization(
    join_in: JoinRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Join an organization using a unique invite code."""
    return await OrganizationService.join_organization(db, current_user.id, join_in.invite_code)

@router.get("/", response_model=List[OrganizationOut])
@router.get("/me", response_model=List[OrganizationOut])
async def get_my_organizations(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all organizations that the current user belongs to."""
    return await OrganizationService.get_user_organizations(db, current_user.id)

@router.get("/{org_id}/members", response_model=List[MemberOut])
async def get_organization_members(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all members of a specific organization."""
    # Any member can see the list of members
    return await OrganizationService.get_organization_members(db, org_id)

@router.patch("/{org_id}/members/{user_id}", response_model=MembershipOut)
async def update_member_role(
    org_id: str,
    user_id: str,
    role_update: MemberRoleUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a member's role (Admin/Member) within an organization."""
    return await OrganizationService.update_member_role(db, current_user.id, org_id, user_id, role_update.role)

@router.delete("/{org_id}/members/{user_id}")
async def remove_member(
    org_id: str,
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Remove a member from an organization (Admin only)."""
    return await OrganizationService.remove_member(db, current_user.id, org_id, user_id)

@router.get("/{org_id}", response_model=OrganizationOut)
async def get_organization(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get detailed information about a specific organization."""
    return await OrganizationService.get_organization(db, org_id)

@router.post("/{org_id}/invite", response_model=OrganizationOut)
async def regenerate_invite(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Regenerate the invite code for an organization (Admin only)."""
    return await OrganizationService.regenerate_invite_code(db, current_user.id, org_id)
