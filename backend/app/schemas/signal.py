from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class TickerSummary(BaseModel):
    symbol: str
    name: str
    sector: str | None = None

    model_config = {"from_attributes": True}


class SignalResponse(BaseModel):
    id: UUID
    ticker: TickerSummary
    direction: str
    signal_score: float
    mention_velocity: float | None = None
    sentiment_score: float | None = None
    cross_source_score: float | None = None
    volume_anomaly: float | None = None
    sources_present: list[str] | None = None
    sample_topics: dict | None = None
    generated_at: datetime
    expires_at: datetime | None = None

    model_config = {"from_attributes": True}


class TickerDetailResponse(BaseModel):
    symbol: str
    name: str
    sector: str | None = None
    exchange: str | None = None
    latest_signal: SignalResponse | None = None
    signal_history: list[SignalResponse] = []

    model_config = {"from_attributes": True}


class TrendingTopicResponse(BaseModel):
    id: UUID
    source_name: str
    raw_text: str
    url: str | None = None
    score: int | None = None
    comment_count: int | None = None
    collected_at: datetime

    model_config = {"from_attributes": True}


class SourceStatusResponse(BaseModel):
    source_name: str
    last_run_at: datetime | None = None
    last_status: str | None = None
    items_fetched: int | None = None
    is_healthy: bool = False
