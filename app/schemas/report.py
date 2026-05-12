from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

class ReportSummaryOut(BaseModel):
    total_contributions: Decimal
    approved_amount: Decimal
    pending_amount: Decimal
    rejected_amount: Decimal
    total_count: int
    period: str # daily, weekly, monthly

class PlanReportOut(BaseModel):
    plan_id: str
    plan_name: str
    total_members: int
    total_collected: Decimal
    pending_amount: Decimal
    last_contribution_at: Optional[datetime]
