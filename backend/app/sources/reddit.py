from datetime import datetime, timezone

import httpx

from app.config import settings
from app.sources.base import BaseSource, RawTopic

REDDIT_SUBREDDITS = ["wallstreetbets", "stocks", "investing", "StockMarket", "options"]
REDDIT_TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
REDDIT_API_BASE = "https://oauth.reddit.com"


class RedditSource(BaseSource):
    name = "reddit"
    _token: str | None = None
    _token_expires: float = 0

    def get_schedule_interval_seconds(self) -> int:
        return 900  # 15 minutes

    async def _get_token(self) -> str | None:
        if not settings.reddit_client_id or not settings.reddit_client_secret:
            return None
        now = datetime.now(timezone.utc).timestamp()
        if self._token and now < self._token_expires - 60:
            return self._token
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.post(
                    REDDIT_TOKEN_URL,
                    data={"grant_type": "client_credentials"},
                    auth=(settings.reddit_client_id, settings.reddit_client_secret),
                    headers={"User-Agent": settings.reddit_user_agent},
                )
                resp.raise_for_status()
                data = resp.json()
                self._token = data["access_token"]
                self._token_expires = now + data.get("expires_in", 3600)
                return self._token
        except Exception:
            return None

    async def fetch(self) -> list[RawTopic]:
        token = await self._get_token()
        if not token:
            return []

        topics: list[RawTopic] = []
        headers = {
            "Authorization": f"Bearer {token}",
            "User-Agent": settings.reddit_user_agent,
        }

        async with httpx.AsyncClient(timeout=15) as client:
            for subreddit in REDDIT_SUBREDDITS:
                try:
                    resp = await client.get(
                        f"{REDDIT_API_BASE}/r/{subreddit}/hot",
                        headers=headers,
                        params={"limit": 25},
                    )
                    resp.raise_for_status()
                    data = resp.json()

                    for post in data.get("data", {}).get("children", []):
                        p = post.get("data", {})
                        title = p.get("title", "")
                        if not title or p.get("stickied"):
                            continue

                        created_ts = p.get("created_utc")
                        collected_at = (
                            datetime.fromtimestamp(created_ts, tz=timezone.utc)
                            if created_ts
                            else datetime.now(timezone.utc)
                        )

                        topics.append(
                            RawTopic(
                                source_name=self.name,
                                raw_text=title,
                                url=f"https://reddit.com{p.get('permalink', '')}",
                                score=p.get("score") or 0,
                                comment_count=p.get("num_comments") or 0,
                                collected_at=collected_at,
                                metadata={
                                    "subreddit": subreddit,
                                    "upvote_ratio": p.get("upvote_ratio"),
                                    "post_id": p.get("id"),
                                },
                            )
                        )
                except httpx.HTTPError:
                    continue

        return sorted(topics, key=lambda x: x.score, reverse=True)[:50]

    async def health_check(self) -> bool:
        token = await self._get_token()
        return token is not None
