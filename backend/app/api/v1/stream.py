"""Server-Sent Events endpoint for real-time signal updates."""
import asyncio
import json
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import AsyncSessionLocal
from app.models import Signal
from app.schemas.signal import SignalResponse, TickerSummary

router = APIRouter(prefix="/stream", tags=["stream"])


async def signal_event_generator():
    last_seen_at = datetime.now(timezone.utc) - timedelta(minutes=1)

    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(Signal)
                    .options(selectinload(Signal.ticker))
                    .where(
                        Signal.generated_at > last_seen_at,
                        Signal.direction != "EXPIRED",
                    )
                    .order_by(desc(Signal.generated_at))
                    .limit(20)
                )
                new_signals = result.scalars().all()

                if new_signals:
                    last_seen_at = new_signals[0].generated_at
                    for signal in new_signals:
                        payload = SignalResponse(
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
                        data = json.dumps(payload.model_dump(mode="json"))
                        yield f"data: {data}\n\n"
                else:
                    # Heartbeat
                    yield f": heartbeat\n\n"

        except Exception:
            yield f": error\n\n"

        await asyncio.sleep(15)


@router.get("")
async def signal_stream():
    return StreamingResponse(
        signal_event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
