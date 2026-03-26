"""Tests for the /api/v1/signals endpoints."""
import pytest
from httpx import AsyncClient

from tests.conftest import make_ticker, make_signal


class TestListSignals:
    async def test_returns_200_empty(self, client: AsyncClient):
        resp = await client.get("/api/v1/signals")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_returns_signals(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        signal = make_signal(ticker)
        db.add(signal)
        await db.commit()

        resp = await client.get("/api/v1/signals")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["ticker"]["symbol"] == "AAPL"

    async def test_signal_response_shape(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        signal = make_signal(ticker)
        db.add(signal)
        await db.commit()

        resp = await client.get("/api/v1/signals")
        s = resp.json()[0]
        assert "id" in s
        assert "ticker" in s
        assert "direction" in s
        assert "signal_score" in s
        assert "sources_present" in s
        assert "generated_at" in s

    async def test_filter_by_direction_buy(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        db.add(make_signal(ticker, direction="BUY"))
        db.add(make_signal(ticker, direction="SELL", score=0.8))
        await db.commit()

        resp = await client.get("/api/v1/signals?direction=BUY")
        data = resp.json()
        assert all(s["direction"] == "BUY" for s in data)

    async def test_filter_by_direction_sell(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        db.add(make_signal(ticker, direction="SELL"))
        await db.commit()

        resp = await client.get("/api/v1/signals?direction=SELL")
        data = resp.json()
        assert all(s["direction"] == "SELL" for s in data)

    async def test_filter_by_min_score(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        db.add(make_signal(ticker, score=0.9))
        db.add(make_signal(ticker, score=0.2))
        await db.commit()

        resp = await client.get("/api/v1/signals?min_score=0.5")
        data = resp.json()
        assert all(s["signal_score"] >= 0.5 for s in data)

    async def test_expired_signals_excluded(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        expired = make_signal(ticker, direction="EXPIRED")
        db.add(expired)
        await db.commit()

        resp = await client.get("/api/v1/signals")
        data = resp.json()
        assert all(s["direction"] != "EXPIRED" for s in data)

    async def test_limit_param(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        for i in range(10):
            db.add(make_signal(ticker, score=0.5 + i * 0.01))
        await db.commit()

        resp = await client.get("/api/v1/signals?limit=3")
        assert len(resp.json()) <= 3

    async def test_offset_param(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        for i in range(5):
            db.add(make_signal(ticker, score=0.5 + i * 0.01))
        await db.commit()

        all_resp = (await client.get("/api/v1/signals?limit=5")).json()
        offset_resp = (await client.get("/api/v1/signals?limit=5&offset=2")).json()
        assert len(offset_resp) == len(all_resp) - 2

    async def test_sorted_by_score_desc(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        db.add(make_signal(ticker, score=0.3))
        db.add(make_signal(ticker, score=0.9))
        db.add(make_signal(ticker, score=0.6))
        await db.commit()

        data = (await client.get("/api/v1/signals")).json()
        scores = [s["signal_score"] for s in data]
        assert scores == sorted(scores, reverse=True)


class TestGetSignal:
    async def test_returns_signal_by_id(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        signal = make_signal(ticker)
        db.add(signal)
        await db.commit()

        resp = await client.get(f"/api/v1/signals/{signal.id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == str(signal.id)

    async def test_404_for_unknown_id(self, client: AsyncClient):
        import uuid
        resp = await client.get(f"/api/v1/signals/{uuid.uuid4()}")
        assert resp.status_code == 404

    async def test_sample_topics_included(self, db, client: AsyncClient):
        ticker = make_ticker()
        db.add(ticker)
        signal = make_signal(ticker)
        db.add(signal)
        await db.commit()

        resp = await client.get(f"/api/v1/signals/{signal.id}")
        data = resp.json()
        assert "sample_topics" in data
        assert data["sample_topics"]["topics"][0]["text"] == "Apple beats earnings"
