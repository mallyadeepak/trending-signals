from datetime import datetime, timezone

from app.sources.base import BaseSource, RawTopic


class YahooFinanceSource(BaseSource):
    name = "yahoo_finance"

    def get_schedule_interval_seconds(self) -> int:
        return 300  # 5 minutes

    async def fetch(self) -> list[RawTopic]:
        try:
            import asyncio
            return await asyncio.get_event_loop().run_in_executor(None, self._fetch_sync)
        except Exception:
            return []

    def _fetch_sync(self) -> list[RawTopic]:
        import yfinance as yf

        topics: list[RawTopic] = []
        now = datetime.now(timezone.utc)

        # Get trending tickers
        try:
            trending = yf.Tickers(" ".join(self._get_trending_symbols()))
            for symbol, ticker in trending.tickers.items():
                try:
                    info = ticker.fast_info
                    price = getattr(info, "last_price", None)
                    prev_close = getattr(info, "previous_close", None)
                    volume = getattr(info, "last_volume", None)
                    three_month_avg_vol = getattr(info, "three_month_average_volume", None)

                    change_pct = None
                    if price and prev_close and prev_close > 0:
                        change_pct = ((price - prev_close) / prev_close) * 100

                    vol_spike = None
                    if volume and three_month_avg_vol and three_month_avg_vol > 0:
                        vol_spike = volume / three_month_avg_vol

                    # Build text summary
                    text_parts = [f"${symbol}"]
                    if change_pct is not None:
                        direction = "up" if change_pct > 0 else "down"
                        text_parts.append(f"{direction} {abs(change_pct):.1f}%")
                    if vol_spike and vol_spike > 1.5:
                        text_parts.append(f"volume {vol_spike:.1f}x avg")

                    raw_text = " ".join(text_parts)

                    # Score based on absolute % change + volume spike
                    score = int(abs(change_pct or 0) * 10 + (vol_spike or 1) * 5)

                    topics.append(
                        RawTopic(
                            source_name=self.name,
                            raw_text=raw_text,
                            url=f"https://finance.yahoo.com/quote/{symbol}",
                            score=score,
                            comment_count=0,
                            collected_at=now,
                            metadata={
                                "symbol": symbol,
                                "price": price,
                                "change_pct": change_pct,
                                "volume": volume,
                                "volume_spike": vol_spike,
                            },
                        )
                    )
                except Exception:
                    continue
        except Exception:
            pass

        # Also fetch news headlines for top movers
        try:
            for symbol in ["SPY", "QQQ", "AAPL", "NVDA", "TSLA", "MSFT", "AMZN", "META"]:
                ticker = yf.Ticker(symbol)
                news = ticker.news or []
                for item in news[:3]:
                    title = item.get("title", "")
                    if title:
                        topics.append(
                            RawTopic(
                                source_name=self.name,
                                raw_text=title,
                                url=item.get("link"),
                                score=5,
                                comment_count=0,
                                collected_at=now,
                                metadata={
                                    "symbol": symbol,
                                    "type": "news",
                                    "publisher": item.get("publisher"),
                                },
                            )
                        )
        except Exception:
            pass

        return sorted(topics, key=lambda x: x.score, reverse=True)[:50]

    def _get_trending_symbols(self) -> list[str]:
        """Return a list of high-interest ticker symbols to monitor."""
        return [
            # Mega caps
            "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "BRK-B",
            # High momentum / frequently discussed
            "AMD", "INTC", "PLTR", "SOFI", "GME", "AMC", "COIN", "MSTR",
            # ETFs
            "SPY", "QQQ", "IWM",
            # Financials / rates sensitive
            "JPM", "GS", "BAC",
        ]

    async def health_check(self) -> bool:
        try:
            import asyncio
            return await asyncio.get_event_loop().run_in_executor(None, self._health_sync)
        except Exception:
            return False

    def _health_sync(self) -> bool:
        try:
            import yfinance as yf
            t = yf.Ticker("AAPL")
            return t.fast_info is not None
        except Exception:
            return False
