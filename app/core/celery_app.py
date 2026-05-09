from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "platformx_tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # This helps with Windows compatibility if running worker on Windows
    worker_pool_restarts=True,
)

# Auto-discover tasks in the app/tasks directory
celery_app.autodiscover_tasks(["app.tasks"])
