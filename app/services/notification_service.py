from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.notification import Notification, NotificationPreference
from typing import List

class NotificationService:
    @staticmethod
    async def create_notification(db: AsyncSession, user_id: str, title: str, message: str, n_type: str = "system"):
        new_notification = Notification(
            user_id=user_id,
            title=title,
            message=message,
            type=n_type
        )
        db.add(new_notification)
        await db.commit()
        return new_notification

    @staticmethod
    async def get_user_notifications(db: AsyncSession, user_id: str) -> List[Notification]:
        result = await db.execute(
            select(Notification).where(Notification.user_id == user_id).order_by(Notification.created_at.desc())
        )
        return result.scalars().all()

    @staticmethod
    async def mark_as_read(db: AsyncSession, user_id: str, notification_id: str):
        result = await db.execute(
            select(Notification).where(Notification.id == notification_id, Notification.user_id == user_id)
        )
        notification = result.scalar_one_or_none()
        if notification:
            notification.is_read = True
            await db.commit()
            return notification
        return None

    @staticmethod
    async def mark_all_as_read(db: AsyncSession, user_id: str):
        await db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.is_read == False)
            .values(is_read=True)
        )
        await db.commit()
        return {"detail": "All notifications marked as read."}

    @staticmethod
    async def get_preferences(db: AsyncSession, user_id: str):
        result = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == user_id))
        prefs = result.scalar_one_or_none()
        if not prefs:
            # Create default prefs if not exists
            prefs = NotificationPreference(user_id=user_id)
            db.add(prefs)
            await db.commit()
            await db.refresh(prefs)
        return prefs

    @staticmethod
    async def update_preferences(db: AsyncSession, user_id: str, prefs_in: any):
        prefs = await NotificationService.get_preferences(db, user_id)
        
        prefs.email_enabled = prefs_in.email_enabled
        prefs.push_enabled = prefs_in.push_enabled
        prefs.contribution_updates = prefs_in.contribution_updates
        prefs.plan_reminders = prefs_in.plan_reminders
        
        await db.commit()
        await db.refresh(prefs)
        return prefs
