"""Seed the tickers table from the correlator's ticker map."""
from app.database import AsyncSessionLocal
from app.models import Ticker
from app.pipeline.correlator import TICKER_MAP
from sqlalchemy import select


TICKER_SECTORS: dict[str, str] = {
    "AAPL": "Technology", "MSFT": "Technology", "NVDA": "Technology",
    "GOOGL": "Technology", "GOOG": "Technology", "AMZN": "Consumer Discretionary",
    "META": "Technology", "TSLA": "Consumer Discretionary", "AMD": "Technology",
    "INTC": "Technology", "QCOM": "Technology", "CRM": "Technology",
    "ORCL": "Technology", "IBM": "Technology", "TSM": "Technology",
    "ASML": "Technology", "NFLX": "Communication Services",
    "DIS": "Communication Services", "SPOT": "Communication Services",
    "SNAP": "Communication Services", "PINS": "Communication Services",
    "RBLX": "Communication Services",
    "JPM": "Financials", "GS": "Financials", "BAC": "Financials",
    "WFC": "Financials", "C": "Financials", "MS": "Financials",
    "SQ": "Financials", "PYPL": "Financials", "COIN": "Financials",
    "HOOD": "Financials", "SOFI": "Financials",
    "BRK-B": "Financials",
    "JNJ": "Healthcare", "UNH": "Healthcare",
    "XOM": "Energy",
    "WMT": "Consumer Staples", "PG": "Consumer Staples",
    "V": "Financials", "MA": "Financials",
    "GME": "Consumer Discretionary", "AMC": "Communication Services",
    "RIVN": "Consumer Discretionary", "LCID": "Consumer Discretionary",
    "NIO": "Consumer Discretionary", "UBER": "Industrials", "LYFT": "Industrials",
    "ABNB": "Consumer Discretionary", "DASH": "Consumer Discretionary",
    "PLTR": "Technology", "MSTR": "Technology", "BIDU": "Technology",
    "BABA": "Consumer Discretionary", "TCEHY": "Technology",
    "SPY": "ETF", "QQQ": "ETF", "IWM": "ETF",
    "BTC-USD": "Crypto", "ETH-USD": "Crypto",
}

TICKER_EXCHANGES: dict[str, str] = {
    "BTC-USD": "Crypto", "ETH-USD": "Crypto",
    "SPY": "NYSE", "QQQ": "NASDAQ", "IWM": "NYSE",
}


async def seed_tickers() -> None:
    async with AsyncSessionLocal() as db:
        for symbol, (name, aliases) in TICKER_MAP.items():
            result = await db.execute(select(Ticker).where(Ticker.symbol == symbol))
            existing = result.scalar_one_or_none()
            if existing:
                # Update aliases if needed
                existing.aliases = aliases
                existing.sector = TICKER_SECTORS.get(symbol)
            else:
                ticker = Ticker(
                    symbol=symbol,
                    name=name,
                    aliases=aliases,
                    sector=TICKER_SECTORS.get(symbol),
                    exchange=TICKER_EXCHANGES.get(symbol, "NASDAQ"),
                    is_active=True,
                )
                db.add(ticker)
        await db.commit()
