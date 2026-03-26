"""Tests for the Reddit source adapter."""
from datetime import datetime, timezone
from unittest.mock import patch

import pytest
import httpx
from pytest_httpx import HTTPXMock

from app.sources.reddit import RedditSource


def token_response(token="test_token", expires_in=3600):
    return {"access_token": token, "expires_in": expires_in, "token_type": "bearer"}


def reddit_post(title="NVDA to the moon", score=5000, comments=300, stickied=False, post_id="abc"):
    return {
        "kind": "t3",
        "data": {
            "title": title,
            "score": score,
            "num_comments": comments,
            "stickied": stickied,
            "id": post_id,
            "permalink": f"/r/stocks/comments/{post_id}/",
            "created_utc": datetime.now(timezone.utc).timestamp(),
        },
    }


def reddit_listing(posts=None):
    return {
        "data": {
            "children": posts or [reddit_post()],
            "after": None,
        }
    }


def with_creds(fn):
    """Decorator that patches settings to have valid credentials."""
    import functools

    @functools.wraps(fn)
    async def wrapper(*args, **kwargs):
        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "TrendingSignals/test"
            return await fn(*args, **kwargs)

    return wrapper


class TestRedditTokenAuth:
    async def test_missing_credentials_returns_empty(self):
        """Without credentials, fetch should return empty list."""
        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = ""
            mock_settings.reddit_client_secret = ""
            mock_settings.reddit_user_agent = "test"
            source = RedditSource()
            source._token = None
            source._token_expires = 0
            topics = await source.fetch()
            assert topics == []

    async def test_token_fetched_when_missing(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(json=token_response("fresh_token"))
        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            source = RedditSource()
            source._token = None
            source._token_expires = 0
            token = await source._get_token()
            assert token == "fresh_token"
            assert source._token == "fresh_token"

    async def test_cached_token_reused(self):
        source = RedditSource()
        future_ts = datetime.now(timezone.utc).timestamp() + 7200
        source._token = "cached_token"
        source._token_expires = future_ts

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            token = await source._get_token()
            assert token == "cached_token"

    async def test_expired_token_refreshed(self, httpx_mock: HTTPXMock):
        httpx_mock.add_response(json=token_response("new_token"))
        source = RedditSource()
        source._token = "old_token"
        source._token_expires = 0  # already expired

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            token = await source._get_token()
            assert token == "new_token"


class TestRedditFetch:
    def _make_source_with_token(self) -> RedditSource:
        source = RedditSource()
        source._token = "test_token"
        source._token_expires = datetime.now(timezone.utc).timestamp() + 7200
        return source

    async def test_topics_returned_on_success(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        for _ in range(5):  # 5 subreddits
            httpx_mock.add_response(json=reddit_listing([reddit_post("NVDA earnings beat", post_id=f"p{_}")]))

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert len(topics) >= 1
        assert any("NVDA earnings beat" in t.raw_text for t in topics)

    async def test_stickied_posts_filtered(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        posts = [
            reddit_post("Normal post", stickied=False, post_id="n1"),
            reddit_post("Stickied rules post", stickied=True, post_id="s1"),
        ]
        for _ in range(5):
            httpx_mock.add_response(json=reddit_listing(posts))

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert not any("Stickied rules post" in t.raw_text for t in topics)

    async def test_empty_title_posts_filtered(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        for _ in range(5):
            httpx_mock.add_response(json=reddit_listing([reddit_post("", post_id=f"e{_}")]))

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert not any(t.raw_text == "" for t in topics)

    async def test_source_name_is_reddit(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        for _ in range(5):
            httpx_mock.add_response(json=reddit_listing())

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert all(t.source_name == "reddit" for t in topics)

    @pytest.mark.httpx_mock(assert_all_requests_were_expected=False)
    async def test_http_error_on_subreddit_skipped(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        httpx_mock.add_exception(httpx.ConnectError("timeout"))
        for _ in range(4):
            httpx_mock.add_response(json=reddit_listing())

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert isinstance(topics, list)

    async def test_max_50_topics_returned(self, httpx_mock: HTTPXMock):
        source = self._make_source_with_token()
        posts = [reddit_post(f"Post {i}", score=i, post_id=str(i)) for i in range(30)]
        for _ in range(5):
            httpx_mock.add_response(json=reddit_listing(posts))

        with patch("app.sources.reddit.settings") as mock_settings:
            mock_settings.reddit_client_id = "test_id"
            mock_settings.reddit_client_secret = "test_secret"
            mock_settings.reddit_user_agent = "test"
            topics = await source.fetch()

        assert len(topics) <= 50

    def test_schedule_interval_is_15_minutes(self):
        source = RedditSource()
        assert source.get_schedule_interval_seconds() == 900
