import asyncio
from datetime import datetime, timezone

from sqlalchemy import update

from app.tasks.celery_app import celery_app
from app.database import AsyncSessionLocal
from app.models import Signal
from app.pipeline.scoring_pipeline import run_scoring


@celery_app.task(name="app.tasks.scoring_tasks.run_scoring_task")
def run_scoring_task() -> dict:
    async def _run():
        async with AsyncSessionLocal() as db:
            count = await run_scoring(db)
            return count

    count = asyncio.run(_run())
    return {"signals_created": count}


@celery_app.task(name="app.tasks.scoring_tasks.expire_signals_task")
def expire_signals_task() -> dict:
    async def _run():
        async with AsyncSessionLocal() as db:
            now = datetime.now(timezone.utc)
            result = await db.execute(
                update(Signal)
                .where(Signal.expires_at < now, Signal.expires_at.is_not(None))
                .values(direction="EXPIRED")
                .returning(Signal.id)
            )
            expired = len(result.fetchall())
            await db.commit()
            return expired

    expired = asyncio.run(_run())
    return {"signals_expired": expired}
