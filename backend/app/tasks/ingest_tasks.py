import asyncio
from app.tasks.celery_app import celery_app
from app.sources import SOURCE_REGISTRY
from app.database import AsyncSessionLocal
from app.pipeline.ingestion import ingest_source


@celery_app.task(name="app.tasks.ingest_tasks.ingest_source_task", bind=True, max_retries=3)
def ingest_source_task(self, source_name: str) -> dict:
    source = SOURCE_REGISTRY.get(source_name)
    if not source:
        return {"error": f"Unknown source: {source_name}"}

    async def _run():
        async with AsyncSessionLocal() as db:
            count = await ingest_source(source, db)
            return count

    try:
        count = asyncio.run(_run())
        return {"source": source_name, "topics_ingested": count}
    except Exception as exc:
        raise self.retry(exc=exc, countdown=60)
