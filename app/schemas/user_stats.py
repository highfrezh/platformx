from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime

class UserStatsBase(BaseModel):
    total_contributions: int = 0
    on_time_count: int = 0
    late_count: int = 0
    missed_count: int = 0
    current_streak: int = 0

class UserStatsOut(UserStatsBase):
    id: str
    user_id: str
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
