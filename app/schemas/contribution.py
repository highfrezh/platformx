from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal
from app.models.contribution import ContributionStatus

class ContributionBase(BaseModel):
    plan_id: str
    cycle_id: Optional[str] = None
    amount: Decimal
    receipt_url: Optional[str] = None

class ContributionCreate(ContributionBase):
    pass

class ContributionOut(ContributionBase):
    id: str
    user_id: str
    status: ContributionStatus
    admin_notes: Optional[str] = None
    submitted_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class ContributionProcess(BaseModel):
    status: ContributionStatus = Field(..., description="approved or rejected")
    admin_notes: Optional[str] = Field(None, max_length=500)
