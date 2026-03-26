from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import TrendingTopic
from app.schemas.signal import TrendingTopicResponse

router = APIRouter(prefix="/trending", tags=["trending"])


@router.get("", response_model=list[TrendingTopicResponse])
async def list_trending(
    source: str | None = Query(None, description="hackernews, reddit, google_trends, yahoo_finance"),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(TrendingTopic)
        .order_by(desc(TrendingTopic.collected_at), desc(TrendingTopic.score))
        .limit(limit)
    )
    if source:
        stmt = stmt.where(TrendingTopic.source_name == source)

    result = await db.execute(stmt)
    topics = result.scalars().all()
    return [
        TrendingTopicResponse(
            id=t.id,
            source_name=t.source_name,
            raw_text=t.raw_text,
            url=t.url,
            score=t.score,
            comment_count=t.comment_count,
            collected_at=t.collected_at,
        )
        for t in topics
    ]
