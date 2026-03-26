from datetime import datetime, timezone

import httpx

from app.sources.base import BaseSource, RawTopic

# Financial queries to search on HN
HN_QUERIES = [
    "stock market",
    "IPO",
    "earnings",
    "semiconductor",
    "AI chip",
    "Federal Reserve",
    "interest rates",
    "startup funding",
    "acquisition",
    "layoffs",
]

HN_ALGOLIA_URL = "https://hn.algolia.com/api/v1/search"


class HackerNewsSource(BaseSource):
    name = "hackernews"

    async def fetch(self) -> list[RawTopic]:
        topics: list[RawTopic] = []

        async with httpx.AsyncClient(timeout=15) as client:
            for query in HN_QUERIES:
                try:
                    resp = await client.get(
                        HN_ALGOLIA_URL,
                        params={
                            "tags": "story",
                            "query": query,
                            "numericFilters": "created_at_i>%d" % (
                                int(datetime.now(timezone.utc).timestamp()) - 86400  # last 24h
                            ),
                            "hitsPerPage": 10,
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()

                    for hit in data.get("hits", []):
                        title = hit.get("title") or hit.get("story_title", "")
                        if not title:
                            continue

                        created_ts = hit.get("created_at_i")
                        collected_at = (
                            datetime.fromtimestamp(created_ts, tz=timezone.utc)
                            if created_ts
                            else datetime.now(timezone.utc)
                        )

                        topics.append(
                            RawTopic(
                                source_name=self.name,
                                raw_text=title,
                                url=hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
                                score=hit.get("points") or 0,
                                comment_count=hit.get("num_comments") or 0,
                                collected_at=collected_at,
                                metadata={"query": query, "hn_id": hit.get("objectID")},
                            )
                        )
                except httpx.HTTPError:
                    continue

        # Deduplicate by URL
        seen_urls: set[str] = set()
        unique: list[RawTopic] = []
        for t in sorted(topics, key=lambda x: x.score, reverse=True):
            key = t.url or t.raw_text
            if key not in seen_urls:
                seen_urls.add(key)
                unique.append(t)

        return unique[:50]

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(HN_ALGOLIA_URL, params={"query": "test", "hitsPerPage": 1})
                return resp.status_code == 200
        except Exception:
            return False
