from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "incident_command_center",
    broker=settings.rabbitmq_url,
    backend=settings.redis_url,
    include=["app.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    beat_schedule={
        "sync-simulator-every-15-seconds": {
            "task": "app.tasks.sync_simulator",
            "schedule": 15.0,
        },
    },
)
