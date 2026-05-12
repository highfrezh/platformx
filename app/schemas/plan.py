from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from app.models.plan import PlanType, CycleStatus

class PlanBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    plan_type: PlanType
    contribution_frequency: str = Field(..., description="daily, weekly, monthly")
    fixed_amount: Optional[Decimal] = None

class PlanCreate(PlanBase):
    pass

class PlanOut(PlanBase):
    id: str
    organization_id: str
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class PlanMembershipOut(BaseModel):
    id: str
    plan_id: str
    user_id: str
    target_amount: Optional[Decimal] = None
    target_frequency: Optional[str] = None
    joined_at: datetime

    class Config:
        from_attributes = True

class PlanJoin(BaseModel):
    target_amount: Optional[Decimal] = None
    target_frequency: Optional[str] = None

class RotationCycleOut(BaseModel):
    id: str
    plan_id: str
    payout_user_id: str
    ordinal: int
    due_date: datetime
    status: CycleStatus
    created_at: datetime

    class Config:
        from_attributes = True

class PlanUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    contribution_frequency: Optional[str] = None
    fixed_amount: Optional[Decimal] = None

class RotationCycleCreate(BaseModel):
    payout_user_id: str
    ordinal: int
    due_date: datetime

class RotationCycleStatusUpdate(BaseModel):
    status: CycleStatus

class PlanMemberOut(BaseModel):
    user_id: str
    email: str
    joined_at: datetime

    class Config:
        from_attributes = True
