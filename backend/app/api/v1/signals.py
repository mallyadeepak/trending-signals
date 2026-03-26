from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Signal, Ticker
from app.schemas.signal import SignalResponse, TickerSummary

router = APIRouter(prefix="/signals", tags=["signals"])


def _to_response(signal: Signal) -> SignalResponse:
    return SignalResponse(
        id=signal.id,
        ticker=TickerSummary(
            symbol=signal.ticker.symbol,
            name=signal.ticker.name,
            sector=signal.ticker.sector,
        ),
        direction=signal.direction,
        signal_score=signal.signal_score,
        mention_velocity=signal.mention_velocity,
        sentiment_score=signal.sentiment_score,
        cross_source_score=signal.cross_source_score,
        volume_anomaly=signal.volume_anomaly,
        sources_present=signal.sources_present,
        sample_topics=signal.sample_topics,
        generated_at=signal.generated_at,
        expires_at=signal.expires_at,
    )


@router.get("", response_model=list[SignalResponse])
async def list_signals(
    direction: str | None = Query(None, description="BUY, SELL, or WATCH"),
    min_score: float = Query(0.0, ge=0.0, le=1.0),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Signal)
        .options(selectinload(Signal.ticker))
        .where(Signal.direction != "EXPIRED")
        .where(Signal.signal_score >= min_score)
        .order_by(desc(Signal.signal_score), desc(Signal.generated_at))
        .offset(offset)
        .limit(limit)
    )
    if direction:
        stmt = stmt.where(Signal.direction == direction.upper())

    result = await db.execute(stmt)
    signals = result.scalars().all()
    return [_to_response(s) for s in signals]


@router.get("/{signal_id}", response_model=SignalResponse)
async def get_signal(signal_id: UUID, db: AsyncSession = Depends(get_db)):
    from fastapi import HTTPException

    result = await db.execute(
        select(Signal)
        .options(selectinload(Signal.ticker))
        .where(Signal.id == signal_id)
    )
    signal = result.scalar_one_or_none()
    if not signal:
        raise HTTPException(status_code=404, detail="Signal not found")
    return _to_response(signal)
