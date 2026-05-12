from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from decimal import Decimal
from app.schemas.contribution import ContributionOut

class MemberDashboardOut(BaseModel):
    total_contributions: Decimal
    active_plans_count: int
    recent_activity: List[ContributionOut]
    streak: int
    on_time_percentage: float

class AdminDashboardOut(BaseModel):
    total_collected: Decimal
    pending_approvals_count: int
    total_members_count: int
    active_plans_count: int
    recent_submissions: List[ContributionOut]
