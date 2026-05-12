from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.organization import OrganizationType, MemberRole

class OrganizationBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=255)
    type: OrganizationType

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationOut(OrganizationBase):
    id: str
    owner_id: str
    invite_code: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class MembershipOut(BaseModel):
    id: str
    user_id: str
    organization_id: str
    role: MemberRole
    joined_at: datetime

    class Config:
        from_attributes = True

class JoinRequest(BaseModel):
    invite_code: str = Field(..., min_length=10, max_length=10)

class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=255)
    type: Optional[OrganizationType] = None

class MemberRoleUpdate(BaseModel):
    role: MemberRole

class MemberOut(BaseModel):
    user_id: str
    email: str
    role: MemberRole
    joined_at: datetime

    class Config:
        from_attributes = True
