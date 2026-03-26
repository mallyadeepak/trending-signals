"""Generates BUY/SELL/WATCH signals from aggregated topic data."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass

NEGATIVE_KEYWORDS = [
    "crash", "scandal", "fraud", "layoffs", "recall", "lawsuit", "miss",
    "downgrade", "bankrupt", "short", "warning", "investigation", "fine",
    "penalty", "loss", "decline", "fall", "drop", "plunge", "collapse",
    "default", "trouble", "concern", "risk", "sell off", "selloff",
]

POSITIVE_KEYWORDS = [
    "beat", "upgrade", "breakout", "launch", "partnership", "acquisition",
    "record", "surge", "rally", "gains", "profit", "growth", "bullish",
    "buy", "long", "strong", "outperform", "raise", "dividend", "buyback",
    "innovation", "breakthrough", "deal", "agreement",
]


@dataclass
class TopicData:
    raw_text: str
    source_name: str
    score: int
    collected_at: datetime
    url: str | None = None


@dataclass
class SignalResult:
    symbol: str
    direction: str  # BUY, SELL, WATCH
    signal_score: float  # 0.0-1.0
    mention_velocity: float
    sentiment_score: float
    cross_source_score: float
    volume_anomaly: float
    sources_present: list[str]
    sample_topics: list[dict]


def compute_signals(
    ticker_topics: dict[str, list[TopicData]],
    historical_counts: dict[str, float],  # symbol -> 7-day avg mentions/hour
) -> list[SignalResult]:
    """
    Given a dict of symbol -> recent topics, compute signals.
    historical_counts provides baseline mention rates for anomaly detection.
    """
    results: list[SignalResult] = []
    now = datetime.now(timezone.utc)
    window_start = now - timedelta(hours=1)

    for symbol, topics in ticker_topics.items():
        if not topics:
            continue

        # Filter to scoring window
        recent = [t for t in topics if t.collected_at >= window_start]
        if not recent:
            recent = topics  # fallback: use all if nothing in last hour

        # --- Mention velocity ---
        hourly_count = len(recent)
        baseline = historical_counts.get(symbol, 1.0)
        raw_velocity = hourly_count / max(baseline, 1.0)
        mention_velocity = min(raw_velocity / 10.0, 1.0)  # cap at 10x baseline = 1.0

        # --- Sentiment score ---
        text_all = " ".join(t.raw_text.lower() for t in recent)
        pos = sum(1 for kw in POSITIVE_KEYWORDS if kw in text_all)
        neg = sum(1 for kw in NEGATIVE_KEYWORDS if kw in text_all)
        total_kw = pos + neg
        if total_kw > 0:
            raw_sentiment = pos / total_kw
        else:
            raw_sentiment = 0.5  # neutral

        # Weighted by source score
        score_sum = sum(max(t.score, 0) for t in recent)
        sentiment_score = raw_sentiment if score_sum == 0 else raw_sentiment

        # --- Cross-source score ---
        sources = set(t.source_name for t in recent)
        cross_source_score = len(sources) / 4.0  # 4 total sources

        # --- Volume anomaly (z-score proxy) ---
        if baseline > 0:
            z = (hourly_count - baseline) / max(baseline ** 0.5, 1.0)
            volume_anomaly = min(max(z / 3.0, 0.0), 1.0)  # normalize z to [0,1]
        else:
            volume_anomaly = min(hourly_count / 10.0, 1.0)

        # --- Composite score ---
        composite = (
            mention_velocity * 0.35
            + sentiment_score * 0.25
            + cross_source_score * 0.20
            + volume_anomaly * 0.20
        )
        signal_score = round(min(max(composite, 0.0), 1.0), 4)

        # --- Direction ---
        if signal_score < 0.3:
            direction = "WATCH"
        elif neg > pos and neg > 0:
            direction = "SELL"
        elif pos >= neg:
            direction = "BUY"
        else:
            direction = "WATCH"

        # --- Sample topics (top 3 by score) ---
        top_topics = sorted(recent, key=lambda t: t.score, reverse=True)[:3]
        sample = [
            {"text": t.raw_text[:200], "source": t.source_name, "url": t.url}
            for t in top_topics
        ]

        results.append(
            SignalResult(
                symbol=symbol,
                direction=direction,
                signal_score=signal_score,
                mention_velocity=round(mention_velocity, 4),
                sentiment_score=round(sentiment_score, 4),
                cross_source_score=round(cross_source_score, 4),
                volume_anomaly=round(volume_anomaly, 4),
                sources_present=list(sources),
                sample_topics=sample,
            )
        )

    # Sort by signal score descending
    return sorted(results, key=lambda s: s.signal_score, reverse=True)
