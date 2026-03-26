from celery import Celery
from app.config import settings

celery_app = Celery(
    "trending_signals",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.tasks.ingest_tasks", "app.tasks.scoring_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "ingest-hackernews": {
            "task": "app.tasks.ingest_tasks.ingest_source_task",
            "args": ["hackernews"],
            "schedule": 900,
        },
        "ingest-reddit": {
            "task": "app.tasks.ingest_tasks.ingest_source_task",
            "args": ["reddit"],
            "schedule": 900,
        },
        "ingest-google-trends": {
            "task": "app.tasks.ingest_tasks.ingest_source_task",
            "args": ["google_trends"],
            "schedule": 14400,
        },
        "ingest-yahoo-finance": {
            "task": "app.tasks.ingest_tasks.ingest_source_task",
            "args": ["yahoo_finance"],
            "schedule": 300,
        },
        "run-scoring": {
            "task": "app.tasks.scoring_tasks.run_scoring_task",
            "schedule": 600,
        },
        "expire-old-signals": {
            "task": "app.tasks.scoring_tasks.expire_signals_task",
            "schedule": 3600,
        },
    },
)
