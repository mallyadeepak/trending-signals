"""Tests for the /api/v1/tickers endpoints."""
import pytest
from httpx import AsyncClient

from tests.conftest import make_ticker, make_signal


class TestListTickers:
    async def test_returns_200_empty(self, client: AsyncClient):
        resp = await client.get("/api/v1/tickers")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_returns_active_tickers(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple"))
        db.add(make_ticker("NVDA", "Nvidia"))
        await db.commit()

        resp = await client.get("/api/v1/tickers")
        symbols = {t["symbol"] for t in resp.json()}
        assert "AAPL" in symbols
        assert "NVDA" in symbols

    async def test_inactive_tickers_excluded(self, db, client: AsyncClient):
        active = make_ticker("AAPL", "Apple")
        inactive = make_ticker("DEAD", "Defunct Corp")
        inactive.is_active = False
        db.add(active)
        db.add(inactive)
        await db.commit()

        resp = await client.get("/api/v1/tickers")
        symbols = {t["symbol"] for t in resp.json()}
        assert "DEAD" not in symbols

    async def test_search_by_symbol(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple"))
        db.add(make_ticker("AMZN", "Amazon"))
        await db.commit()

        resp = await client.get("/api/v1/tickers?search=AAPL")
        data = resp.json()
        assert any(t["symbol"] == "AAPL" for t in data)

    async def test_search_by_name(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple Inc"))
        db.add(make_ticker("MSFT", "Microsoft"))
        await db.commit()

        resp = await client.get("/api/v1/tickers?search=apple")
        data = resp.json()
        assert any(t["symbol"] == "AAPL" for t in data)
        assert not any(t["symbol"] == "MSFT" for t in data)

    async def test_search_case_insensitive(self, db, client: AsyncClient):
        db.add(make_ticker("NVDA", "Nvidia"))
        await db.commit()

        resp = await client.get("/api/v1/tickers?search=nvda")
        assert any(t["symbol"] == "NVDA" for t in resp.json())

    async def test_ticker_response_shape(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple", "Technology"))
        await db.commit()

        resp = await client.get("/api/v1/tickers")
        t = next(x for x in resp.json() if x["symbol"] == "AAPL")
        assert "symbol" in t
        assert "name" in t
        assert "sector" in t


class TestGetTicker:
    async def test_returns_ticker_detail(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple"))
        await db.commit()

        resp = await client.get("/api/v1/tickers/AAPL")
        assert resp.status_code == 200
        data = resp.json()
        assert data["symbol"] == "AAPL"
        assert data["name"] == "Apple"

    async def test_case_insensitive_symbol_lookup(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL", "Apple"))
        await db.commit()

        resp = await client.get("/api/v1/tickers/aapl")
        assert resp.status_code == 200
        assert resp.json()["symbol"] == "AAPL"

    async def test_404_for_unknown_symbol(self, client: AsyncClient):
        resp = await client.get("/api/v1/tickers/ZZZZ")
        assert resp.status_code == 404

    async def test_404_for_inactive_ticker(self, db, client: AsyncClient):
        t = make_ticker("DEAD", "Defunct")
        t.is_active = False
        db.add(t)
        await db.commit()

        resp = await client.get("/api/v1/tickers/DEAD")
        assert resp.status_code == 404

    async def test_latest_signal_included(self, db, client: AsyncClient):
        ticker = make_ticker("AAPL")
        db.add(ticker)
        db.add(make_signal(ticker, direction="BUY", score=0.8))
        await db.commit()

        resp = await client.get("/api/v1/tickers/AAPL")
        data = resp.json()
        assert data["latest_signal"] is not None
        assert data["latest_signal"]["direction"] == "BUY"

    async def test_no_signal_returns_null_latest(self, db, client: AsyncClient):
        db.add(make_ticker("AAPL"))
        await db.commit()

        resp = await client.get("/api/v1/tickers/AAPL")
        data = resp.json()
        assert data["latest_signal"] is None

    async def test_signal_history_included(self, db, client: AsyncClient):
        ticker = make_ticker("AAPL")
        db.add(ticker)
        for d, s in [("BUY", 0.8), ("WATCH", 0.4), ("SELL", 0.6)]:
            db.add(make_signal(ticker, direction=d, score=s))
        await db.commit()

        resp = await client.get("/api/v1/tickers/AAPL")
        data = resp.json()
        assert len(data["signal_history"]) == 3

    async def test_expired_signals_excluded_from_history(self, db, client: AsyncClient):
        ticker = make_ticker("AAPL")
        db.add(ticker)
        db.add(make_signal(ticker, direction="BUY"))
        expired = make_signal(ticker, direction="EXPIRED")
        db.add(expired)
        await db.commit()

        resp = await client.get("/api/v1/tickers/AAPL")
        history = resp.json()["signal_history"]
        assert all(s["direction"] != "EXPIRED" for s in history)
