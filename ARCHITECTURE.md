# Trending Signals — Design & Architecture

A real-time stock signal aggregator that ingests trending content from the web, correlates it to equity tickers, and produces composite BUY/SELL/WATCH signals.

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Technology Stack](#3-technology-stack)
4. [Data Pipeline](#4-data-pipeline)
5. [Data Sources](#5-data-sources)
6. [Scoring Algorithm](#6-scoring-algorithm)
7. [Database Schema](#7-database-schema)
8. [API Reference](#8-api-reference)
9. [Frontend Architecture](#9-frontend-architecture)
10. [Background Tasks](#10-background-tasks)
11. [Configuration](#11-configuration)
12. [Running Locally](#12-running-locally)

---

## 1. System Overview

Trending Signals continuously monitors social and financial data sources, extracts mentions of stock tickers, and scores them into actionable trading signals. The pipeline runs asynchronously on a schedule — ingestion every 5–15 minutes, scoring every 10 minutes — with results surfaced on a live-updating dashboard.

**Core flow:**

```
Web Sources → Ingestion → Correlation → Scoring → Signals → Dashboard
```

---

## 2. Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────┐
│                         Client Browser                           │
│                    Next.js Dashboard (port 3000)                 │
│              SSR pages + SSE live stream + REST calls            │
└────────────────────────────┬─────────────────────────────────────┘
                             │ HTTP / SSE
┌────────────────────────────▼─────────────────────────────────────┐
│                     FastAPI Backend (port 8000)                  │
│  /api/v1/signals   /api/v1/tickers   /api/v1/trending            │
│  /api/v1/sources   /api/v1/stream    /health                     │
└──────┬────────────────────────────────────────┬──────────────────┘
       │ async SQLAlchemy                        │ Celery tasks
       │                              ┌──────────▼──────────┐
┌──────▼──────────┐                  │   Celery Worker      │
│   PostgreSQL    │◄─────────────────│   + Beat Scheduler   │
│   (port 5432)   │                  │                      │
│                 │                  │  • ingest_source     │
│  tickers        │                  │  • run_scoring       │
│  signals        │                  │  • expire_signals    │
│  trending_      │                  └──────────┬───────────┘
│    topics       │                             │
│  source_runs    │              ┌──────────────▼──────────┐
│  topic_ticker_  │              │   External Sources       │
│    mentions     │              │                          │
│  price_         │              │  • HackerNews (Algolia)  │
│    snapshots    │              │  • Reddit (OAuth API)    │
└─────────────────┘              │  • Google Trends         │
                                 │  • Yahoo Finance         │
┌────────────────┐               └──────────────────────────┘
│  Redis         │
│  (port 6379)   │ ← Celery broker + result backend
└────────────────┘
```

---

## 3. Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **API** | FastAPI 0.115 | Async REST + SSE endpoint |
| **ORM** | SQLAlchemy 2.0 (async) | Database access |
| **Migrations** | Alembic | Schema versioning |
| **Driver** | asyncpg | Async PostgreSQL driver |
| **Task queue** | Celery 5 + Redis | Scheduled ingestion and scoring |
| **Database** | PostgreSQL 16 | Primary data store |
| **Cache/broker** | Redis 7 | Celery broker and result backend |
| **Frontend** | Next.js 15 (App Router) | SSR dashboard + client components |
| **Styling** | Tailwind CSS 4 | Utility-first CSS |
| **Charts** | Recharts | Signal history visualisation |
| **Types** | TypeScript | End-to-end type safety |
| **Containerisation** | Docker Compose | Local and production deployment |

---

## 4. Data Pipeline

The pipeline runs in three sequential stages.

### Stage 1 — Ingestion

Each source adapter implements `BaseSource`:

```python
class BaseSource(ABC):
    name: str
    async def fetch(self) -> list[RawTopic]: ...
    async def health_check(self) -> bool: ...
    def get_schedule_interval_seconds(self) -> int: ...
```

`ingest_source(source, db)` orchestrates one ingestion cycle:

1. Create a `SourceRun` record (status = `running`)
2. Call `source.fetch()` → list of `RawTopic` dataclass objects
3. For each topic, persist a `TrendingTopic` row
4. Run the correlator on the raw text → `list[TickerMatch]`
5. For each match, write a `TopicTickerMention` row
6. Update `SourceRun` status to `success` / `failed`

### Stage 2 — Correlation

`correlate(text) -> list[TickerMatch]` uses three pattern strategies, tried in order:

| Method | Example | Confidence |
|--------|---------|-----------|
| Dollar-sign prefix | `$AAPL` | 1.0 |
| Bare word match | `NVDA` as whole word | 0.9 |
| Alias / company name | `Apple`, `iPhone` | 0.8 |

The ticker map covers ~50 symbols. Multiple tickers can match a single topic; duplicates are removed keeping the highest-confidence match per symbol.

### Stage 3 — Scoring

`run_scoring_pipeline(db)` runs every 10 minutes:

1. For each active ticker, fetch `TopicTickerMention` rows within the scoring window (default 60 min)
2. Skip tickers with fewer than 2 mentions in the window
3. Compute a 7-day hourly baseline (average mentions per hour)
4. Calculate four sub-scores (all normalised 0–1):

| Component | Weight | Calculation |
|-----------|--------|-------------|
| **Mention velocity** | 35% | `min(recent_hourly / max(baseline, 0.1), 10) / 10` |
| **Sentiment score** | 25% | `(positive_keyword_hits - negative_keyword_hits + total) / (2 × total)` |
| **Cross-source score** | 20% | `distinct_source_count / 4` |
| **Volume anomaly** | 20% | `min(max((recent - baseline) / max(std_dev, 0.1), 0), 1)` (z-score clamped) |

5. `signal_score = 0.35v + 0.25s + 0.20c + 0.20a`
6. Determine direction:
   - `signal_score < 0.3` → **WATCH**
   - More negative keywords → **SELL**
   - Otherwise → **BUY**
7. Persist a `Signal` row; set `expires_at = now + SIGNAL_EXPIRY_HOURS`

**Positive keywords:** beat, upgrade, breakout, launch, partnership, acquisition, record, surge, rally, gains, profit, growth, bullish, buy, long, strong, outperform, raise, dividend, buyback, innovation, breakthrough, deal, agreement

**Negative keywords:** crash, scandal, fraud, layoffs, recall, lawsuit, miss, downgrade, bankrupt, short, warning, investigation, fine, penalty, loss, decline, fall, drop, plunge, collapse, default, trouble, concern, risk, selloff

---

## 5. Data Sources

### HackerNews
- **API:** Algolia HN search (`hn.algolia.com/api/v1/search`)
- **Schedule:** Every 15 minutes
- **Strategy:** Run 10 financial keyword queries; deduplicate by URL; return top 50 by score
- **Auth:** None

### Reddit
- **API:** OAuth 2.0 client-credentials flow; token cached with expiry
- **Schedule:** Every 15 minutes
- **Subreddits:** `wallstreetbets`, `stocks`, `investing`, `StockMarket`, `options`
- **Filters:** Excludes stickied posts and empty titles; top 25 per subreddit → top 50 overall

### Google Trends
- **Library:** `pytrends` (synchronous, executed in thread pool)
- **Schedule:** Every 4 hours (rate-limit cautious)
- **Strategy:** Fetch US trending searches + rising queries for financial keywords
- **Scoring:** Rank-based (position 1 → highest score)

### Yahoo Finance
- **Library:** `yfinance` (synchronous, executed in thread pool)
- **Schedule:** Every 5 minutes
- **Strategy:** Price and volume data for ~20 monitored symbols; news headlines for mega-caps
- **Scoring:** `abs(change_pct) × 10 + volume_spike × 5`

---

## 6. Scoring Algorithm

```
signal_score = (0.35 × mention_velocity)
             + (0.25 × sentiment_score)
             + (0.20 × cross_source_score)
             + (0.20 × volume_anomaly)

direction:
  signal_score < 0.30            → WATCH
  negative_keywords > positive   → SELL
  otherwise                      → BUY
```

The weights are designed so that raw mention volume (velocity + anomaly = 55%) dominates, while sentiment and source diversity act as qualifiers. A topic that spikes across multiple sources with positive language will reliably produce BUY signals; a single-source mention with mixed sentiment produces WATCH.

---

## 7. Database Schema

```
tickers
  id          UUID PK
  symbol      TEXT UNIQUE
  name        TEXT
  sector      TEXT
  exchange    TEXT
  aliases     TEXT[]
  is_active   BOOLEAN

source_runs
  id            UUID PK
  source_name   TEXT
  started_at    TIMESTAMPTZ
  finished_at   TIMESTAMPTZ
  status        TEXT  (running | success | failed | partial)
  items_fetched INT
  error_msg     TEXT

trending_topics
  id            UUID PK
  source_run_id UUID FK → source_runs
  source_name   TEXT
  raw_text      TEXT
  url           TEXT
  score         INT
  comment_count INT
  sentiment_raw FLOAT
  collected_at  TIMESTAMPTZ

topic_ticker_mentions
  id            UUID PK
  topic_id      UUID FK → trending_topics
  ticker_id     UUID FK → tickers
  match_method  TEXT  (direct_symbol | bare_symbol | alias_match)
  confidence    FLOAT

signals
  id                 UUID PK
  ticker_id          UUID FK → tickers
  direction          TEXT  (BUY | SELL | WATCH)
  signal_score       FLOAT
  mention_velocity   FLOAT
  sentiment_score    FLOAT
  cross_source_score FLOAT
  volume_anomaly     FLOAT
  sources_present    TEXT[]
  sample_topics      JSONB
  generated_at       TIMESTAMPTZ
  expires_at         TIMESTAMPTZ

price_snapshots
  id              UUID PK
  ticker_id       UUID FK → tickers
  signal_id       UUID FK → signals
  price           FLOAT
  volume          BIGINT
  day_change_pct  FLOAT
  snapshot_at     TIMESTAMPTZ
```

---

## 8. API Reference

Base URL: `http://localhost:8000`

### Signals

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/signals` | List signals. Params: `direction`, `min_score`, `limit`, `offset` |
| `GET` | `/api/v1/signals/{id}` | Get one signal by ID |

### Tickers

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/tickers` | List active tickers. Params: `search` |
| `GET` | `/api/v1/tickers/{symbol}` | Ticker detail + last 30 signals |

### Trending Topics

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/trending` | Recent topics. Params: `source`, `limit` (default 50) |

### Sources

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/sources/status` | Health + last run info for all sources |
| `POST` | `/api/v1/sources/{name}/trigger` | Manually queue an ingestion run |

### Stream

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/v1/stream` | SSE stream of new signals (15s poll, heartbeat every 30s) |

### Health

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Returns `{"status": "ok"}` |

---

## 9. Frontend Architecture

```
app/
  layout.tsx          Root layout, fonts, metadata
  page.tsx            Dashboard — SSR, 30s ISR revalidation
  ticker/[symbol]/
    page.tsx          Ticker detail — SSR, 30s ISR revalidation

components/
  dashboard/
    DashboardClient.tsx   Source trigger controls (client)
    SignalFeed.tsx         Live signal list with SSE (client)
    SignalCard.tsx         Individual signal card
    SourceStatusBar.tsx    Source health strip
    TrendingTopicsPanel.tsx  Tabbed topic list (client)
  ticker/
    SentimentChart.tsx    Recharts area chart for score history
  ui/
    badge.tsx             Utility badge component

hooks/
  useSignalStream.ts    Manages SSE connection + deduplication

lib/
  api.ts    Typed fetch wrappers for all backend endpoints
  utils.ts  cn(), formatScore(), formatRelativeTime(), directionColor()
```

**Rendering strategy:** Pages are server-rendered with 30-second ISR. The `SignalFeed` and `TrendingTopicsPanel` components hydrate on the client and subscribe to live updates via SSE or tab-based filtering. Ticker detail pages are fully pre-rendered on first request.

**Real-time updates:** `useSignalStream` opens an `EventSource` to `/api/v1/stream`. New signal events are merged with the initial server-rendered list, deduplicating by signal ID. A pulsing indicator shows connection status.

---

## 10. Background Tasks

| Task | Schedule | What it does |
|------|----------|--------------|
| `ingest-hackernews` | 15 min | Fetch HN stories via Algolia |
| `ingest-reddit` | 15 min | Fetch posts from 5 finance subreddits |
| `ingest-google-trends` | 4 hours | Fetch trending searches and rising queries |
| `ingest-yahoo-finance` | 5 min | Fetch price data and news headlines |
| `run-scoring` | 10 min | Generate BUY/SELL/WATCH signals |
| `expire-old-signals` | 1 hour | Mark stale signals as EXPIRED |

Celery tasks use `bind=True` for retry support. Ingestion tasks retry up to 3 times with a 60-second delay on transient failures. All tasks run in the UTC timezone.

---

## 11. Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `postgresql+asyncpg://...@localhost:5432/trending_signals` | Async PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Celery broker and result backend |
| `REDDIT_CLIENT_ID` | — | Reddit OAuth app client ID |
| `REDDIT_CLIENT_SECRET` | — | Reddit OAuth app client secret |
| `REDDIT_USER_AGENT` | — | Reddit API user agent string |
| `SIGNAL_EXPIRY_HOURS` | `6` | Hours before a signal is marked EXPIRED |
| `SCORING_WINDOW_MINUTES` | `60` | Lookback window for scoring recent mentions |
| `MAX_TOPICS_PER_SOURCE` | `50` | Max topics returned per ingestion run |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Backend URL used by Next.js |

Copy `.env.example` to `.env` and fill in credentials before starting.

---

## 12. Running Locally

### With Docker Compose

```bash
cp .env.example .env        # add Reddit credentials
docker compose up --build
```

Services start in dependency order. The frontend is available at `http://localhost:3000`.

### Without Docker

**Prerequisites:** PostgreSQL 16, Redis, Python 3.11+, Node.js 20+

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload --port 8000 &
celery -A app.worker worker --beat --loglevel=info &

# Frontend
cd frontend
npm install
npm run dev
```

### Running Tests

```bash
# Backend (requires trending_signals_test PostgreSQL database)
cd backend
pytest tests/ -q

# Frontend
cd frontend
npm test
```

Test counts: **118 backend** (pytest-asyncio, pytest-httpx) · **45 frontend** (Jest, Testing Library)
