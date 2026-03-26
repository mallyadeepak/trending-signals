from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SourceRun
from app.schemas.signal import SourceStatusResponse
from app.sources import SOURCE_REGISTRY

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("/status", response_model=list[SourceStatusResponse])
async def sources_status(db: AsyncSession = Depends(get_db)):
    statuses = []
    for name in SOURCE_REGISTRY:
        result = await db.execute(
            select(SourceRun)
            .where(SourceRun.source_name == name)
            .order_by(desc(SourceRun.started_at))
            .limit(1)
        )
        run = result.scalar_one_or_none()
        statuses.append(
            SourceStatusResponse(
                source_name=name,
                last_run_at=run.started_at if run else None,
                last_status=run.status if run else None,
                items_fetched=run.items_fetched if run else None,
                is_healthy=run.status == "success" if run else False,
            )
        )
    return statuses


@router.post("/{source_name}/trigger")
async def trigger_ingest(source_name: str):
    """Manually trigger an ingestion run for a source."""
    from app.tasks.ingest_tasks import ingest_source_task
    task = ingest_source_task.delay(source_name)
    return {"task_id": task.id, "source": source_name}
