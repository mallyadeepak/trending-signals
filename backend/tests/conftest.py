"""Shared test fixtures."""
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import psycopg2
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import get_db
from app.main import app
from app.models import Ticker, Signal, TrendingTopic, SourceRun

TEST_DB_URL = "postgresql+asyncpg://trending:trending@localhost:5432/trending_signals_test"
TEST_DB_DSN = "host=localhost dbname=trending_signals_test user=trending password=trending"

_TABLES = [
    "price_snapshots",
    "signals",
    "topic_ticker_mentions",
    "trending_topics",
    "source_runs",
    "tickers",
]


@pytest.fixture(autouse=True)
def clean_db():
    """Truncate all tables before each test using psycopg2 (sync, no event loop issues)."""
    conn = psycopg2.connect(TEST_DB_DSN)
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute(
            "TRUNCATE TABLE " + ", ".join(f'"{t}"' for t in _TABLES) + " CASCADE"
        )
    conn.close()
    yield


@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """
    Per-test async session. Engine is created inside the test's event loop
    to avoid asyncpg 'attached to different loop' errors.
    """
    engine = create_async_engine(TEST_DB_URL, echo=False, pool_size=1, max_overflow=0)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with factory() as session:
            yield session
    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def client(db: AsyncSession) -> AsyncClient:
    """Async HTTP test client with DB dependency overridden to the test session."""
    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# --- Common model factories ---

def make_ticker(symbol="AAPL", name="Apple", sector="Technology") -> Ticker:
    return Ticker(
        id=uuid.uuid4(),
        symbol=symbol,
        name=name,
        sector=sector,
        exchange="NASDAQ",
        aliases=["Apple Inc"],
        is_active=True,
    )


def make_signal(ticker: Ticker, direction="BUY", score=0.75) -> Signal:
    now = datetime.now(timezone.utc)
    return Signal(
        id=uuid.uuid4(),
        ticker_id=ticker.id,
        direction=direction,
        signal_score=score,
        mention_velocity=0.5,
        sentiment_score=0.6,
        cross_source_score=0.5,
        volume_anomaly=0.4,
        sources_present=["hackernews", "reddit"],
        sample_topics={"topics": [{"text": "Apple beats earnings", "source": "hackernews", "url": None}]},
        generated_at=now,
        expires_at=None,
    )


def make_topic(source="hackernews", text="Apple beats earnings", score=100) -> TrendingTopic:
    return TrendingTopic(
        id=uuid.uuid4(),
        source_name=source,
        raw_text=text,
        url="https://example.com",
        score=score,
        comment_count=42,
        collected_at=datetime.now(timezone.utc),
    )


def make_source_run(source="hackernews", status="success", items=10) -> SourceRun:
    now = datetime.now(timezone.utc)
    return SourceRun(
        id=uuid.uuid4(),
        source_name=source,
        started_at=now,
        finished_at=now,
        status=status,
        items_fetched=items,
    )
