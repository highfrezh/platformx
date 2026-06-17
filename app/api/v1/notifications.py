from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from app.database.session import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.schemas.notification import NotificationOut, NotificationPreferenceOut, NotificationPreferenceUpdate
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("/", response_model=List[NotificationOut])
async def list_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all notifications for the current user."""
    return await NotificationService.get_user_notifications(db, current_user.id)

@router.patch("/{notification_id}/read", response_model=NotificationOut)
async def mark_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark a specific notification as read."""
    notification = await NotificationService.mark_as_read(db, current_user.id, notification_id)
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found.")
    return notification

@router.patch("/read-all")
async def mark_all_read(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark all notifications for the current user as read."""
    return await NotificationService.mark_all_as_read(db, current_user.id)

@router.get("/preferences", response_model=NotificationPreferenceOut)
async def get_prefs(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the notification delivery preferences for the current user."""
    return await NotificationService.get_preferences(db, current_user.id)

@router.patch("/preferences", response_model=NotificationPreferenceOut)
async def update_prefs(
    prefs_in: NotificationPreferenceUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update notification delivery preferences (Email, In-app)."""
    return await NotificationService.update_preferences(db, current_user.id, prefs_in)
