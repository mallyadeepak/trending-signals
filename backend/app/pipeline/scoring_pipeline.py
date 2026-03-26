"""Runs the scoring pipeline: reads recent topics, generates signals, persists them."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models import Signal, Ticker, TrendingTopic, TopicTickerMention
from app.pipeline.scorer import TopicData, compute_signals


async def run_scoring(db: AsyncSession) -> int:
    """Generate signals from recent topic data. Returns number of signals created."""
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(minutes=settings.scoring_window_minutes)
    historical_start = now - timedelta(days=7)

    # Fetch recent topic-ticker mentions within scoring window
    stmt = (
        select(TopicTickerMention)
        .join(TrendingTopic)
        .where(TrendingTopic.collected_at >= window_start)
        .options(
            selectinload(TopicTickerMention.topic),
            selectinload(TopicTickerMention.ticker),
        )
    )
    result = await db.execute(stmt)
    mentions = result.scalars().all()

    # Group by ticker symbol
    ticker_topics: dict[str, list[TopicData]] = defaultdict(list)
    ticker_objs: dict[str, Ticker] = {}
    for mention in mentions:
        topic = mention.topic
        ticker = mention.ticker
        if not topic or not ticker:
            continue
        ticker_topics[ticker.symbol].append(
            TopicData(
                raw_text=topic.raw_text,
                source_name=topic.source_name,
                score=topic.score or 0,
                collected_at=topic.collected_at,
                url=topic.url,
            )
        )
        ticker_objs[ticker.symbol] = ticker

    if not ticker_topics:
        return 0

    # Compute historical baselines (avg mentions per hour over last 7 days)
    hist_stmt = (
        select(
            Ticker.symbol,
            func.count(TopicTickerMention.id).label("total_mentions"),
        )
        .join(TopicTickerMention, Ticker.id == TopicTickerMention.ticker_id)
        .join(TrendingTopic, TopicTickerMention.topic_id == TrendingTopic.id)
        .where(TrendingTopic.collected_at >= historical_start)
        .group_by(Ticker.symbol)
    )
    hist_result = await db.execute(hist_stmt)
    hours_in_window = (now - historical_start).total_seconds() / 3600
    historical_counts: dict[str, float] = {
        row.symbol: row.total_mentions / max(hours_in_window, 1)
        for row in hist_result
    }

    # Compute signals
    signal_results = compute_signals(ticker_topics, historical_counts)

    # Persist signals
    signals_created = 0
    expires_at = now + timedelta(hours=settings.signal_expiry_hours)

    for sr in signal_results:
        ticker = ticker_objs.get(sr.symbol)
        if not ticker:
            continue

        signal = Signal(
            ticker_id=ticker.id,
            direction=sr.direction,
            signal_score=sr.signal_score,
            mention_velocity=sr.mention_velocity,
            sentiment_score=sr.sentiment_score,
            cross_source_score=sr.cross_source_score,
            volume_anomaly=sr.volume_anomaly,
            sources_present=sr.sources_present,
            sample_topics={"topics": sr.sample_topics},
            generated_at=now,
            expires_at=expires_at,
        )
        db.add(signal)
        signals_created += 1

    await db.commit()
    return signals_created
