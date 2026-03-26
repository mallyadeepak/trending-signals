"""Orchestrates fetching from a source and persisting raw topics."""
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SourceRun, TrendingTopic, TopicTickerMention, Ticker
from app.sources.base import BaseSource
from app.pipeline.correlator import correlate
from sqlalchemy import select


async def ingest_source(source: BaseSource, db: AsyncSession) -> int:
    """Fetch topics from source, persist to DB, correlate to tickers. Returns topic count."""
    started_at = datetime.now(timezone.utc)
    run = SourceRun(
        source_name=source.name,
        started_at=started_at,
        status="running",
    )
    db.add(run)
    await db.flush()

    try:
        raw_topics = await source.fetch()
    except Exception as e:
        run.status = "failed"
        run.finished_at = datetime.now(timezone.utc)
        run.error_msg = str(e)
        await db.commit()
        return 0

    if not raw_topics:
        run.status = "success"
        run.finished_at = datetime.now(timezone.utc)
        run.items_fetched = 0
        await db.commit()
        return 0

    # Load known tickers once
    result = await db.execute(select(Ticker).where(Ticker.is_active == True))
    tickers_by_symbol: dict[str, Ticker] = {t.symbol: t for t in result.scalars().all()}

    topics_added = 0
    for raw in raw_topics:
        topic = TrendingTopic(
            source_run_id=run.id,
            source_name=raw.source_name,
            raw_text=raw.raw_text,
            url=raw.url,
            score=raw.score,
            comment_count=raw.comment_count,
            collected_at=raw.collected_at,
        )
        db.add(topic)
        await db.flush()

        # Correlate to tickers
        matches = correlate(raw.raw_text)
        for match in matches:
            ticker = tickers_by_symbol.get(match.symbol)
            if ticker:
                mention = TopicTickerMention(
                    topic_id=topic.id,
                    ticker_id=ticker.id,
                    match_method=match.method,
                    confidence=match.confidence,
                )
                db.add(mention)

        topics_added += 1

    run.status = "success"
    run.finished_at = datetime.now(timezone.utc)
    run.items_fetched = topics_added
    await db.commit()
    return topics_added
