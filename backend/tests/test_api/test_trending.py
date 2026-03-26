"""Tests for the /api/v1/trending and /api/v1/sources endpoints."""
import pytest
from httpx import AsyncClient

from tests.conftest import make_topic, make_source_run


class TestListTrending:
    async def test_returns_200_empty(self, client: AsyncClient):
        resp = await client.get("/api/v1/trending")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_returns_topics(self, db, client: AsyncClient):
        db.add(make_topic(text="Apple earnings beat"))
        await db.commit()

        resp = await client.get("/api/v1/trending")
        data = resp.json()
        assert len(data) >= 1
        assert any("Apple earnings beat" in t["raw_text"] for t in data)

    async def test_topic_response_shape(self, db, client: AsyncClient):
        db.add(make_topic())
        await db.commit()

        resp = await client.get("/api/v1/trending")
        t = resp.json()[0]
        assert "id" in t
        assert "source_name" in t
        assert "raw_text" in t
        assert "collected_at" in t

    async def test_filter_by_source(self, db, client: AsyncClient):
        db.add(make_topic(source="hackernews", text="HN story"))
        db.add(make_topic(source="reddit", text="Reddit post"))
        await db.commit()

        resp = await client.get("/api/v1/trending?source=hackernews")
        data = resp.json()
        assert all(t["source_name"] == "hackernews" for t in data)
        assert not any(t["source_name"] == "reddit" for t in data)

    async def test_filter_by_reddit(self, db, client: AsyncClient):
        db.add(make_topic(source="reddit", text="WSB post"))
        db.add(make_topic(source="hackernews", text="HN story"))
        await db.commit()

        resp = await client.get("/api/v1/trending?source=reddit")
        data = resp.json()
        assert all(t["source_name"] == "reddit" for t in data)

    async def test_limit_param(self, db, client: AsyncClient):
        for i in range(10):
            db.add(make_topic(text=f"Story {i}"))
        await db.commit()

        resp = await client.get("/api/v1/trending?limit=3")
        assert len(resp.json()) <= 3

    async def test_default_limit_is_50(self, db, client: AsyncClient):
        for i in range(60):
            db.add(make_topic(text=f"Story {i}"))
        await db.commit()

        resp = await client.get("/api/v1/trending")
        assert len(resp.json()) <= 50


class TestSourcesStatus:
    async def test_returns_all_sources(self, client: AsyncClient):
        resp = await client.get("/api/v1/sources/status")
        assert resp.status_code == 200
        names = {s["source_name"] for s in resp.json()}
        assert "hackernews" in names
        assert "reddit" in names
        assert "google_trends" in names
        assert "yahoo_finance" in names

    async def test_source_status_shape(self, client: AsyncClient):
        resp = await client.get("/api/v1/sources/status")
        for s in resp.json():
            assert "source_name" in s
            assert "is_healthy" in s

    async def test_no_runs_shows_null_last_run(self, client: AsyncClient):
        resp = await client.get("/api/v1/sources/status")
        hn_status = next(s for s in resp.json() if s["source_name"] == "hackernews")
        assert "last_run_at" in hn_status

    async def test_shows_last_run_info(self, db, client: AsyncClient):
        run = make_source_run(source="hackernews", status="success", items=39)
        db.add(run)
        await db.commit()

        resp = await client.get("/api/v1/sources/status")
        hn = next(s for s in resp.json() if s["source_name"] == "hackernews")
        assert hn["last_status"] == "success"
        assert hn["items_fetched"] == 39
        assert hn["is_healthy"] is True

    async def test_failed_run_shows_not_healthy(self, db, client: AsyncClient):
        run = make_source_run(source="reddit", status="failed", items=0)
        db.add(run)
        await db.commit()

        resp = await client.get("/api/v1/sources/status")
        reddit = next(s for s in resp.json() if s["source_name"] == "reddit")
        assert reddit["is_healthy"] is False


class TestHealthEndpoint:
    async def test_health_check(self, client: AsyncClient):
        resp = await client.get("/health")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
