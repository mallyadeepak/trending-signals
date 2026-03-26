from app.sources.hackernews import HackerNewsSource
from app.sources.reddit import RedditSource
from app.sources.google_trends import GoogleTrendsSource
from app.sources.yahoo_finance import YahooFinanceSource
from app.sources.base import BaseSource

# Registry: add new sources here
SOURCE_REGISTRY: dict[str, BaseSource] = {
    "hackernews": HackerNewsSource(),
    "reddit": RedditSource(),
    "google_trends": GoogleTrendsSource(),
    "yahoo_finance": YahooFinanceSource(),
}

__all__ = ["SOURCE_REGISTRY", "BaseSource"]
