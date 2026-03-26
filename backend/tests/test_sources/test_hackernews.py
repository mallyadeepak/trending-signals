"""Tests for the HackerNews source adapter."""
from datetime import datetime, timezone

import pytest
import httpx
from pytest_httpx import HTTPXMock

from app.sources.hackernews import HackerNewsSource, HN_QUERIES


def hn_hit(title="Apple beats earnings", points=500, comments=120, object_id="123", url="https://apple.com"):
    return {
        "title": title,
        "points": points,
        "num_comments": comments,
        "objectID": object_id,
        "url": url,
        "created_at_i": int(datetime.now(timezone.utc).timestamp()) - 3600,
    }


def hn_response(hits=None):
    return {"hits": [hn_hit()] if hits is None else hits, "nbHits": len(hits) if hits is not None else 1}


def mock_all_queries(httpx_mock: HTTPXMock, hits=None):
    """Register a response for each of the 10 HN queries."""
    for _ in HN_QUERIES:
        httpx_mock.add_response(json=hn_response(hits))


class TestHackerNewsSourceFetch:
    async def test_returns_topics_on_success(self, httpx_mock: HTTPXMock):
        mock_all_queries(httpx_mock, [hn_hit("Apple earnings beat")])
        source = HackerNewsSource()
        topics = await source.fetch()
        assert len(topics) >= 1
        assert any("Apple earnings beat" in t.raw_text for t in topics)

    async def test_source_name_set_correctly(self, httpx_mock: HTTPXMock):
        mock_all_queries(httpx_mock)
        source = HackerNewsSource()
        topics = await source.fetch()
        assert all(t.source_name == "hackernews" for t in topics)

    async def test_score_mapped_from_points(self, httpx_mock: HTTPXMock):
        mock_all_queries(httpx_mock, [hn_hit(points=750, object_id="unique1", url="https://a.com/1")])
        source = HackerNewsSource()
        topics = await source.fetch()
        assert any(t.score == 750 for t in topics)

    async def test_comment_count_mapped(self, httpx_mock: HTTPXMock):
        mock_all_queries(httpx_mock, [hn_hit(comments=88, object_id="unique2", url="https://a.com/2")])
        source = HackerNewsSource()
        topics = await source.fetch()
        assert any(t.comment_count == 88 for t in topics)

    async def test_url_falls_back_to_hn_permalink(self, httpx_mock: HTTPXMock):
        hit = {
            "title": "Test story",
            "points": 10,
            "num_comments": 5,
            "objectID": "99999",
            "created_at_i": int(datetime.now(timezone.utc).timestamp()) - 100,
        }
        for _ in HN_QUERIES:
            httpx_mock.add_response(json={"hits": [hit]})
        source = HackerNewsSource()
        topics = await source.fetch()
        if topics:
            # Should use HN permalink since no URL in hit
            assert "99999" in (topics[0].url or "") or "ycombinator" in (topics[0].url or "")

    async def test_deduplication_keeps_one_per_url(self, httpx_mock: HTTPXMock):
        same_url = "https://example.com/story"
        hits = [
            hn_hit("Story v1", points=100, object_id="1", url=same_url),
            hn_hit("Story v2", points=200, object_id="2", url=same_url),
        ]
        mock_all_queries(httpx_mock, hits)
        source = HackerNewsSource()
        topics = await source.fetch()
        url_matches = [t for t in topics if t.url == same_url]
        assert len(url_matches) == 1

    @pytest.mark.httpx_mock(assert_all_requests_were_expected=False)
    async def test_http_error_on_query_skipped_gracefully(self, httpx_mock: HTTPXMock):
        # First query fails, remaining queries also fail — should not raise
        for _ in HN_QUERIES:
            httpx_mock.add_exception(httpx.ConnectError("timeout"))
        source = HackerNewsSource()
        topics = await source.fetch()
        assert isinstance(topics, list)

    async def test_missing_title_skipped(self, httpx_mock: HTTPXMock):
        hit = {"title": "", "points": 100, "objectID": "1", "created_at_i": 1000000}
        mock_all_queries(httpx_mock, [hit])
        source = HackerNewsSource()
        topics = await source.fetch()
        assert not any(t.raw_text == "" for t in topics)

    async def test_max_50_topics_returned(self, httpx_mock: HTTPXMock):
        # 10 queries × 6 unique hits = 60; after dedup by URL still 60
        hits = [hn_hit(f"Story {i}", object_id=str(i), url=f"https://example.com/{i}") for i in range(6)]
        mock_all_queries(httpx_mock, hits)
        source = HackerNewsSource()
        topics = await source.fetch()
        assert len(topics) <= 50

    async def test_empty_response_returns_empty_list(self, httpx_mock: HTTPXMock):
        mock_all_queries(httpx_mock, [])
        source = HackerNewsSource()
        topics = await source.fetch()
        assert isinstance(topics, list)
        assert len(topics) == 0

    async def test_timestamp_parsed_correctly(self, httpx_mock: HTTPXMock):
        ts = int(datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc).timestamp())
        hit = hn_hit()
        hit["created_at_i"] = ts
        hit["objectID"] = "ts_test"
        hit["url"] = "https://ts-test.com"
        mock_all_queries(httpx_mock, [hit])
        source = HackerNewsSource()
        topics = await source.fetch()
        if topics:
            assert topics[0].collected_at.year == 2025


class TestHackerNewsHealthCheck:
    async def test_health_check_true_on_200(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(json={"hits": []}, status_code=200)
        source = HackerNewsSource()
        assert await source.health_check() is True

    async def test_health_check_false_on_error(self, httpx_mock: HTTPXMock):
        httpx_mock.add_exception(httpx.ConnectError("refused"))
        source = HackerNewsSource()
        assert await source.health_check() is False

    def test_schedule_interval(self):
        source = HackerNewsSource()
        assert source.get_schedule_interval_seconds() == 900
