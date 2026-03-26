from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router
from app.database import engine, Base
from app.services.seed import seed_tickers


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables (idempotent fallback; alembic is preferred)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # Seed ticker data
    await seed_tickers()
    yield


app = FastAPI(
    title="Trending Signals API",
    description="Real-time stock trading signals from web trending data",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/health")
async def health():
    return {"status": "ok"}
