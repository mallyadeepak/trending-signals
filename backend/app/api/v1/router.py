from fastapi import APIRouter

from app.api.v1 import signals, tickers, trending, sources, stream

router = APIRouter(prefix="/api/v1")
router.include_router(signals.router)
router.include_router(tickers.router)
router.include_router(trending.router)
router.include_router(sources.router)
router.include_router(stream.router)
