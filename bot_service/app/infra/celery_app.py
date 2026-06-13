from celery import Celery

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "bot_service",
    broker=settings.rabbitmq_url,
    backend=settings.redis_url,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    result_expires=3600,
    task_track_started=True,
)

celery_app.autodiscover_tasks(["app.tasks"])

import app.tasks.llm_tasks  # noqa: E402, F401
