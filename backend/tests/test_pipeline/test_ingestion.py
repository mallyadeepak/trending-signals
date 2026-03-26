"""Tests for the ingestion pipeline."""
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy import select

from app.models import SourceRun, TrendingTopic, TopicTickerMention, Ticker
from app.pipeline.ingestion import ingest_source
from app.sources.base import BaseSource, RawTopic
from tests.conftest import make_ticker


def raw_topic(text="Apple beats earnings", source="test_source") -> RawTopic:
    return RawTopic(
        source_name=source,
        raw_text=text,
        url="https://example.com/story",
        score=100,
        comment_count=42,
        collected_at=datetime.now(timezone.utc),
    )


class MockSource(BaseSource):
    name = "test_source"

    def __init__(self, topics=None, raises=None):
        self._topics = topics or []
        self._raises = raises

    async def fetch(self) -> list[RawTopic]:
        if self._raises:
            raise self._raises
        return self._topics

    async def health_check(self) -> bool:
        return True


class TestIngestSource:
    async def test_successful_ingestion_returns_count(self, db):
        ticker = make_ticker("AAPL", "Apple")
        db.add(ticker)
        await db.flush()

        source = MockSource(topics=[raw_topic("Apple beats earnings")])
        count = await ingest_source(source, db)
        assert count == 1

    async def test_empty_fetch_returns_zero(self, db):
        source = MockSource(topics=[])
        count = await ingest_source(source, db)
        assert count == 0

    async def test_fetch_exception_returns_zero(self, db):
        source = MockSource(raises=RuntimeError("Network error"))
        count = await ingest_source(source, db)
        assert count == 0

    async def test_source_run_created_on_success(self, db):
        source = MockSource(topics=[raw_topic()])
        await ingest_source(source, db)

        result = await db.execute(
            select(SourceRun).where(SourceRun.source_name == "test_source")
        )
        run = result.scalar_one_or_none()
        assert run is not None
        assert run.status == "success"

    async def test_source_run_marked_failed_on_exception(self, db):
        source = MockSource(raises=ConnectionError("timeout"))
        await ingest_source(source, db)

        result = await db.execute(
            select(SourceRun).where(SourceRun.source_name == "test_source")
        )
        run = result.scalar_one_or_none()
        assert run is not None
        assert run.status == "failed"
        assert "timeout" in run.error_msg

    async def test_topics_persisted_to_db(self, db):
        ticker = make_ticker("AAPL", "Apple")
        db.add(ticker)
        await db.flush()

        source = MockSource(topics=[raw_topic("Apple stock update")])
        await ingest_source(source, db)

        result = await db.execute(
            select(TrendingTopic).where(TrendingTopic.source_name == "test_source")
        )
        topics = result.scalars().all()
        assert len(topics) == 1
        assert topics[0].raw_text == "Apple stock update"

    async def test_ticker_mention_created_when_ticker_matched(self, db):
        ticker = make_ticker("AAPL", "Apple")
        db.add(ticker)
        await db.flush()

        source = MockSource(topics=[raw_topic("$AAPL beats expectations")])
        await ingest_source(source, db)

        result = await db.execute(select(TopicTickerMention))
        mentions = result.scalars().all()
        assert len(mentions) >= 1

    async def test_no_mention_created_for_unknown_ticker(self, db):
        # No tickers in DB at all
        source = MockSource(topics=[raw_topic("Some random non-financial news")])
        await ingest_source(source, db)

        result = await db.execute(select(TopicTickerMention))
        mentions = result.scalars().all()
        assert len(mentions) == 0

    async def test_items_fetched_count_recorded(self, db):
        topics = [raw_topic(f"news {i}") for i in range(5)]
        source = MockSource(topics=topics)
        count = await ingest_source(source, db)

        result = await db.execute(
            select(SourceRun).where(SourceRun.source_name == "test_source")
        )
        run = result.scalar_one_or_none()
        assert run.items_fetched == 5
        assert count == 5

    async def test_multiple_topics_all_persisted(self, db):
        ticker = make_ticker("NVDA", "Nvidia")
        db.add(ticker)
        await db.flush()

        topics = [raw_topic(f"Nvidia news {i}") for i in range(3)]
        source = MockSource(topics=topics)
        count = await ingest_source(source, db)
        assert count == 3

        result = await db.execute(
            select(TrendingTopic).where(TrendingTopic.source_name == "test_source")
        )
        assert len(result.scalars().all()) == 3

    async def test_inactive_ticker_not_matched(self, db):
        ticker = make_ticker("AAPL", "Apple")
        ticker.is_active = False
        db.add(ticker)
        await db.flush()

        source = MockSource(topics=[raw_topic("$AAPL earnings beat")])
        await ingest_source(source, db)

        result = await db.execute(select(TopicTickerMention))
        mentions = result.scalars().all()
        assert len(mentions) == 0
