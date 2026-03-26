# Setup

## Prerequisites
- Docker + Docker Compose
- (Optional) Reddit API credentials for Reddit source

## 1. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in Reddit credentials if you have them (HN, Google Trends, and Yahoo Finance work without any keys).

**Getting Reddit API credentials** (free):
1. Go to https://www.reddit.com/prefs/apps
2. Click "create another app" → choose "script"
3. Note the client ID (under app name) and secret
4. Add to `.env`:
   ```
   REDDIT_CLIENT_ID=your_id
   REDDIT_CLIENT_SECRET=your_secret
   REDDIT_USER_AGENT=TrendingSignals/1.0 by your_username
   ```

## 2. Start everything

```bash
docker compose up --build
```

This starts:
- PostgreSQL on port 5432
- Redis on port 6379
- FastAPI backend on http://localhost:8000
- Celery worker (background ingestion)
- Celery beat (scheduler)
- Next.js frontend on http://localhost:3000

## 3. Trigger first ingestion

Open http://localhost:3000 — you'll see the dashboard.

Click the **↻** button next to any source in the "Data Sources" bar to trigger an immediate fetch.

Or via API:
```bash
curl -X POST http://localhost:8000/api/v1/sources/hackernews/trigger
curl -X POST http://localhost:8000/api/v1/sources/yahoo_finance/trigger
```

After ~30 seconds, refresh the page to see signals.

## 4. API docs

Interactive API docs: http://localhost:8000/docs

## Automatic schedule

Once running, Celery beat automatically fetches:
- Yahoo Finance: every 5 min
- Reddit + HN: every 15 min
- Google Trends: every 4 hours
- Scoring pipeline: every 10 min
