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
