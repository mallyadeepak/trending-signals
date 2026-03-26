import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TrendingTopic(Base):
    __tablename__ = "trending_topics"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("source_runs.id")
    )
    source_name: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[str | None] = mapped_column(Text)
    score: Mapped[int | None] = mapped_column(Integer)
    comment_count: Mapped[int | None] = mapped_column(Integer)
    sentiment_raw: Mapped[float | None] = mapped_column(Float)
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True
    )

    source_run: Mapped["SourceRun | None"] = relationship("SourceRun", back_populates="topics")
    ticker_mentions: Mapped[list["TopicTickerMention"]] = relationship(
        "TopicTickerMention", back_populates="topic"
    )


class TopicTickerMention(Base):
    __tablename__ = "topic_ticker_mentions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    topic_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trending_topics.id"), nullable=False
    )
    ticker_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("tickers.id"), nullable=False
    )
    match_method: Mapped[str | None] = mapped_column(String(30))  # direct_symbol, name_match, alias
    confidence: Mapped[float] = mapped_column(Float, nullable=False)

    topic: Mapped["TrendingTopic"] = relationship("TrendingTopic", back_populates="ticker_mentions")
    ticker: Mapped["Ticker"] = relationship("Ticker", back_populates="mentions")
