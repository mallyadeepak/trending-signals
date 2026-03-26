from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Signal, Ticker
from app.schemas.signal import SignalResponse, TickerDetailResponse, TickerSummary

router = APIRouter(prefix="/tickers", tags=["tickers"])


@router.get("", response_model=list[TickerSummary])
async def list_tickers(
    search: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(Ticker).where(Ticker.is_active == True).order_by(Ticker.symbol)
    if search:
        pattern = f"%{search.lower()}%"
        from sqlalchemy import or_, func
        stmt = stmt.where(
            or_(
                func.lower(Ticker.symbol).like(pattern),
                func.lower(Ticker.name).like(pattern),
            )
        )
    result = await db.execute(stmt)
    tickers = result.scalars().all()
    return [TickerSummary(symbol=t.symbol, name=t.name, sector=t.sector) for t in tickers]


@router.get("/{symbol}", response_model=TickerDetailResponse)
async def get_ticker(symbol: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Ticker).where(Ticker.symbol == symbol.upper(), Ticker.is_active == True)
    )
    ticker = result.scalar_one_or_none()
    if not ticker:
        raise HTTPException(status_code=404, detail="Ticker not found")

    # Get recent signals
    sig_result = await db.execute(
        select(Signal)
        .options(selectinload(Signal.ticker))
        .where(Signal.ticker_id == ticker.id, Signal.direction != "EXPIRED")
        .order_by(desc(Signal.generated_at))
        .limit(30)
    )
    signals = sig_result.scalars().all()

    def _sig(s: Signal) -> SignalResponse:
        return SignalResponse(
            id=s.id,
            ticker=TickerSummary(symbol=ticker.symbol, name=ticker.name, sector=ticker.sector),
            direction=s.direction,
            signal_score=s.signal_score,
            mention_velocity=s.mention_velocity,
            sentiment_score=s.sentiment_score,
            cross_source_score=s.cross_source_score,
            volume_anomaly=s.volume_anomaly,
            sources_present=s.sources_present,
            sample_topics=s.sample_topics,
            generated_at=s.generated_at,
            expires_at=s.expires_at,
        )

    return TickerDetailResponse(
        symbol=ticker.symbol,
        name=ticker.name,
        sector=ticker.sector,
        exchange=ticker.exchange,
        latest_signal=_sig(signals[0]) if signals else None,
        signal_history=[_sig(s) for s in signals],
    )
