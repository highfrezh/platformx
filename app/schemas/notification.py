from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class NotificationOut(BaseModel):
    id: str
    title: str
    message: str
    is_read: bool
    type: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class NotificationPreferenceBase(BaseModel):
    email_enabled: bool = True
    push_enabled: bool = True
    contribution_updates: bool = True
    plan_reminders: bool = True

class NotificationPreferenceOut(NotificationPreferenceBase):
    user_id: str

    class Config:
        from_attributes = True

class NotificationPreferenceUpdate(NotificationPreferenceBase):
    pass
