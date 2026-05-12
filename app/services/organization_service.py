from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
import random
import string
from app.models.organization import Organization, Membership, OrganizationType, MemberRole
from app.schemas.organization import OrganizationCreate
from app.models.user import User

class OrganizationService:
    @staticmethod
    def generate_invite_code(length: int = 10) -> str:
        """Generate a random alphanumeric invite code."""
        characters = string.ascii_uppercase + string.digits
        return ''.join(random.choices(characters, k=length))

    @staticmethod
    async def create_organization(db: AsyncSession, user_id: str, org_in: OrganizationCreate):
        # Generate a unique invite code
        while True:
            invite_code = OrganizationService.generate_invite_code()
            result = await db.execute(select(Organization).where(Organization.invite_code == invite_code))
            if not result.scalar_one_or_none():
                break
        
        new_org = Organization(
            name=org_in.name,
            type=org_in.type,
            owner_id=user_id,
            invite_code=invite_code
        )
        db.add(new_org)
        await db.flush()  # To get the ID
        
        # Automatically add the owner as an ADMIN member
        membership = Membership(
            user_id=user_id,
            organization_id=new_org.id,
            role=MemberRole.ADMIN
        )
        db.add(membership)
        
        await db.commit()
        await db.refresh(new_org)
        return new_org

    @staticmethod
    async def join_organization(db: AsyncSession, user_id: str, invite_code: str):
        # Find organization by invite code
        result = await db.execute(select(Organization).where(Organization.invite_code == invite_code))
        org = result.scalar_one_or_none()
        
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invalid invite code."
            )
            
        # Check if already a member
        member_result = await db.execute(
            select(Membership).where(
                Membership.user_id == user_id,
                Membership.organization_id == org.id
            )
        )
        if member_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="You are already a member of this organization."
            )
            
        new_membership = Membership(
            user_id=user_id,
            organization_id=org.id,
            role=MemberRole.MEMBER
        )
        db.add(new_membership)
        await db.commit()
        await db.refresh(new_membership)
        return new_membership

    @staticmethod
    async def get_user_organizations(db: AsyncSession, user_id: str):
        result = await db.execute(
            select(Organization)
            .join(Membership)
            .where(Membership.user_id == user_id)
        )
        return result.scalars().all()

    @staticmethod
    async def get_organization_members(db: AsyncSession, org_id: str):
        result = await db.execute(
            select(User.id.label("user_id"), User.email, Membership.role, Membership.joined_at)
            .join(Membership, User.id == Membership.user_id)
            .where(Membership.organization_id == org_id)
        )
        return result.all()

    @staticmethod
    async def update_member_role(db: AsyncSession, admin_id: str, org_id: str, member_id: str, role: MemberRole):
        # Check if the requester is an admin
        admin_check = await db.execute(
            select(Membership).where(
                Membership.user_id == admin_id,
                Membership.organization_id == org_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_check.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only admins can update member roles.")

        # Update the role
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == member_id,
                Membership.organization_id == org_id
            )
        )
        membership = result.scalar_one_or_none()
        if not membership:
            raise HTTPException(status_code=404, detail="Member not found in this organization.")

        membership.role = role
        await db.commit()
        return membership

    @staticmethod
    async def remove_member(db: AsyncSession, admin_id: str, org_id: str, member_id: str):
        # Check if requester is admin
        admin_check = await db.execute(
            select(Membership).where(
                Membership.user_id == admin_id,
                Membership.organization_id == org_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_check.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only admins can remove members.")

        # Don't allow removing yourself if you're the owner (though owner removal is handled differently)
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()
        if org.owner_id == member_id:
            raise HTTPException(status_code=400, detail="Cannot remove the organization owner.")

        # Remove member
        result = await db.execute(
            select(Membership).where(
                Membership.user_id == member_id,
                Membership.organization_id == org_id
            )
        )
        membership = result.scalar_one_or_none()
        if not membership:
            raise HTTPException(status_code=404, detail="Member not found.")

        await db.delete(membership)
        await db.commit()
        return {"detail": "Member removed successfully."}

    @staticmethod
    async def update_organization(db: AsyncSession, owner_id: str, org_id: str, org_update: any):
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found.")
        
        if org.owner_id != owner_id:
            raise HTTPException(status_code=403, detail="Only the owner can update organization settings.")

        if org_update.name:
            org.name = org_update.name
        if org_update.type:
            org.type = org_update.type
            
        await db.commit()
        await db.refresh(org)
        return org

    @staticmethod
    async def delete_organization(db: AsyncSession, owner_id: str, org_id: str):
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found.")
            
        if org.owner_id != owner_id:
            raise HTTPException(status_code=403, detail="Only the owner can delete the organization.")
            
        await db.delete(org)
        await db.commit()
        return {"detail": "Organization deleted successfully."}

    @staticmethod
    async def get_organization(db: AsyncSession, org_id: str):
        result = await db.execute(select(Organization).where(Organization.id == org_id))
        org = result.scalar_one_or_none()
        if not org:
            raise HTTPException(status_code=404, detail="Organization not found.")
        return org

    @staticmethod
    async def regenerate_invite_code(db: AsyncSession, admin_id: str, org_id: str):
        # Verify admin
        admin_check = await db.execute(
            select(Membership).where(
                Membership.user_id == admin_id,
                Membership.organization_id == org_id,
                Membership.role == MemberRole.ADMIN
            )
        )
        if not admin_check.scalar_one_or_none():
            raise HTTPException(status_code=403, detail="Only admins can regenerate invite codes.")

        org = await OrganizationService.get_organization(db, org_id)
        
        while True:
            new_code = OrganizationService.generate_invite_code()
            result = await db.execute(select(Organization).where(Organization.invite_code == new_code))
            if not result.scalar_one_or_none():
                break
        
        org.invite_code = new_code
        await db.commit()
        await db.refresh(org)
        return org
