from datetime import datetime, timezone

from app.sources.base import BaseSource, RawTopic

FINANCIAL_KEYWORDS = [
    "stock", "stocks", "invest", "nasdaq", "nyse", "sp500", "bitcoin", "crypto",
    "earnings", "ipo", "fed", "inflation", "recession", "buy stock", "sell stock",
    "market crash", "bull market", "bear market",
]


class GoogleTrendsSource(BaseSource):
    name = "google_trends"

    def get_schedule_interval_seconds(self) -> int:
        return 14400  # 4 hours — avoid rate limiting

    async def fetch(self) -> list[RawTopic]:
        try:
            # pytrends must run synchronously; wrap in thread executor
            import asyncio
            return await asyncio.get_event_loop().run_in_executor(None, self._fetch_sync)
        except Exception:
            return []

    def _fetch_sync(self) -> list[RawTopic]:
        from pytrends.request import TrendReq

        topics: list[RawTopic] = []
        now = datetime.now(timezone.utc)

        try:
            pytrends = TrendReq(hl="en-US", tz=0, timeout=(10, 25))

            # Get trending searches for the US
            trending_df = pytrends.trending_searches(pn="united_states")
            if trending_df is not None and not trending_df.empty:
                for i, row in trending_df.head(50).iterrows():
                    query = str(row[0]).strip()
                    topics.append(
                        RawTopic(
                            source_name=self.name,
                            raw_text=query,
                            url=f"https://trends.google.com/trends/explore?q={query.replace(' ', '+')}",
                            score=50 - i,  # rank-based score
                            comment_count=0,
                            collected_at=now,
                            metadata={"rank": i, "type": "trending_search"},
                        )
                    )
        except Exception:
            pass

        # Also get rising related queries for financial terms
        try:
            pytrends = TrendReq(hl="en-US", tz=0, timeout=(10, 25))
            pytrends.build_payload(["stock market", "investing"], timeframe="now 1-d", geo="US")
            related = pytrends.related_queries()
            for kw, data in related.items():
                if data and data.get("rising") is not None:
                    df = data["rising"]
                    for _, row in df.head(10).iterrows():
                        query = str(row.get("query", "")).strip()
                        if query:
                            topics.append(
                                RawTopic(
                                    source_name=self.name,
                                    raw_text=query,
                                    url=f"https://trends.google.com/trends/explore?q={query.replace(' ', '+')}",
                                    score=int(row.get("value", 0)),
                                    comment_count=0,
                                    collected_at=now,
                                    metadata={"type": "rising_query", "keyword": kw},
                                )
                            )
        except Exception:
            pass

        return topics[:50]

    async def health_check(self) -> bool:
        try:
            import asyncio
            result = await asyncio.get_event_loop().run_in_executor(None, self._health_sync)
            return result
        except Exception:
            return False

    def _health_sync(self) -> bool:
        try:
            from pytrends.request import TrendReq
            pt = TrendReq(hl="en-US", tz=0, timeout=(5, 10))
            pt.trending_searches(pn="united_states")
            return True
        except Exception:
            return False
