"""Maps raw topic text to stock tickers using regex + dictionary lookup."""
import re
from dataclasses import dataclass

# Core ticker dictionary: symbol -> (company name, aliases)
# Expanded from common S&P 500 / frequently discussed names
TICKER_MAP: dict[str, tuple[str, list[str]]] = {
    "AAPL": ("Apple", ["Apple Inc", "Apple Computer", "iphone", "ipad", "macbook", "apple vision"]),
    "MSFT": ("Microsoft", ["Microsoft", "Azure", "Windows", "Xbox", "Copilot", "OpenAI partner"]),
    "NVDA": ("Nvidia", ["Nvidia", "NVIDIA", "GeForce", "CUDA", "H100", "A100", "Blackwell", "Jensen Huang"]),
    "GOOGL": ("Alphabet", ["Alphabet", "Google", "YouTube", "DeepMind", "Gemini", "Waymo"]),
    "GOOG": ("Alphabet Class C", ["Alphabet Class C"]),
    "AMZN": ("Amazon", ["Amazon", "AWS", "Alexa", "Prime", "Whole Foods"]),
    "META": ("Meta", ["Meta", "Facebook", "Instagram", "WhatsApp", "Threads", "Quest", "Zuckerberg"]),
    "TSLA": ("Tesla", ["Tesla", "Elon Musk", "Cybertruck", "Model 3", "Model Y", "Powerwall"]),
    "BRK-B": ("Berkshire Hathaway", ["Berkshire Hathaway", "Warren Buffett", "Buffett"]),
    "JPM": ("JPMorgan Chase", ["JPMorgan", "JP Morgan", "Chase Bank", "Jamie Dimon"]),
    "JNJ": ("Johnson & Johnson", ["Johnson & Johnson", "J&J"]),
    "V": ("Visa", ["Visa"]),
    "MA": ("Mastercard", ["Mastercard"]),
    "UNH": ("UnitedHealth", ["UnitedHealth", "United Health"]),
    "XOM": ("ExxonMobil", ["ExxonMobil", "Exxon", "Mobil"]),
    "WMT": ("Walmart", ["Walmart", "Wal-Mart"]),
    "PG": ("Procter & Gamble", ["Procter & Gamble", "P&G"]),
    "AMD": ("AMD", ["AMD", "Advanced Micro Devices", "RDNA", "Ryzen", "EPYC", "Lisa Su"]),
    "INTC": ("Intel", ["Intel", "Core Ultra", "Gaudi", "Pat Gelsinger"]),
    "QCOM": ("Qualcomm", ["Qualcomm", "Snapdragon"]),
    "CRM": ("Salesforce", ["Salesforce", "Slack"]),
    "ORCL": ("Oracle", ["Oracle"]),
    "IBM": ("IBM", ["IBM", "Red Hat", "Watson"]),
    "NFLX": ("Netflix", ["Netflix"]),
    "DIS": ("Disney", ["Disney", "Marvel", "Pixar", "ESPN", "Hulu", "Star Wars"]),
    "BABA": ("Alibaba", ["Alibaba", "AliExpress", "Taobao"]),
    "TCEHY": ("Tencent", ["Tencent", "WeChat"]),
    "TSM": ("TSMC", ["TSMC", "Taiwan Semiconductor"]),
    "ASML": ("ASML", ["ASML"]),
    "GME": ("GameStop", ["GameStop", "Game Stop"]),
    "AMC": ("AMC Entertainment", ["AMC Entertainment", "AMC Theaters", "AMC Theatres"]),
    "COIN": ("Coinbase", ["Coinbase"]),
    "MSTR": ("MicroStrategy", ["MicroStrategy", "Michael Saylor"]),
    "PLTR": ("Palantir", ["Palantir", "Peter Thiel"]),
    "SOFI": ("SoFi", ["SoFi", "Social Finance"]),
    "RIVN": ("Rivian", ["Rivian"]),
    "LCID": ("Lucid", ["Lucid Motors", "Lucid Air"]),
    "NIO": ("NIO", ["NIO"]),
    "BIDU": ("Baidu", ["Baidu", "ERNIE"]),
    "SPOT": ("Spotify", ["Spotify"]),
    "UBER": ("Uber", ["Uber"]),
    "LYFT": ("Lyft", ["Lyft"]),
    "ABNB": ("Airbnb", ["Airbnb"]),
    "DASH": ("DoorDash", ["DoorDash"]),
    "SNAP": ("Snap", ["Snapchat", "Snap Inc"]),
    "PINS": ("Pinterest", ["Pinterest"]),
    "RBLX": ("Roblox", ["Roblox"]),
    "HOOD": ("Robinhood", ["Robinhood"]),
    "SQ": ("Block", ["Block Inc", "Square", "Cash App"]),
    "PYPL": ("PayPal", ["PayPal", "Venmo"]),
    "GS": ("Goldman Sachs", ["Goldman Sachs", "Goldman"]),
    "BAC": ("Bank of America", ["Bank of America", "BofA"]),
    "WFC": ("Wells Fargo", ["Wells Fargo"]),
    "C": ("Citigroup", ["Citigroup", "Citi"]),
    "MS": ("Morgan Stanley", ["Morgan Stanley"]),
    "SPY": ("S&P 500 ETF", ["S&P 500", "S&P500", "sp500", "spx"]),
    "QQQ": ("Nasdaq 100 ETF", ["nasdaq 100", "nasdaq100", "qqq"]),
    "IWM": ("Russell 2000 ETF", ["Russell 2000", "small cap"]),
    "BTC-USD": ("Bitcoin", ["Bitcoin", "BTC", "Satoshi", "crypto", "cryptocurrency"]),
    "ETH-USD": ("Ethereum", ["Ethereum", "ETH", "Ether"]),
}

# Build reverse lookup: lowercase alias -> symbol
_ALIAS_TO_SYMBOL: dict[str, str] = {}
for symbol, (name, aliases) in TICKER_MAP.items():
    _ALIAS_TO_SYMBOL[name.lower()] = symbol
    for alias in aliases:
        _ALIAS_TO_SYMBOL[alias.lower()] = symbol


@dataclass
class TickerMatch:
    symbol: str
    method: str  # direct_symbol, alias_match
    confidence: float


def correlate(text: str) -> list[TickerMatch]:
    """Return all ticker matches found in the given text."""
    matches: dict[str, TickerMatch] = {}
    text_lower = text.lower()

    # 1. Direct $TICKER mention (highest confidence)
    for m in re.finditer(r"\$([A-Z]{1,5}(?:-[A-Z])?)\b", text):
        symbol = m.group(1)
        if symbol in TICKER_MAP:
            matches[symbol] = TickerMatch(symbol=symbol, method="direct_symbol", confidence=1.0)

    # 2. Bare ticker mention (e.g. "NVDA surged" or "TSLA earnings")
    for m in re.finditer(r"\b([A-Z]{2,5})\b", text):
        symbol = m.group(1)
        if symbol in TICKER_MAP and symbol not in matches:
            matches[symbol] = TickerMatch(symbol=symbol, method="direct_symbol", confidence=0.9)

    # 3. Alias / company name match
    for alias, symbol in _ALIAS_TO_SYMBOL.items():
        if len(alias) < 3:
            continue
        if alias in text_lower and symbol not in matches:
            matches[symbol] = TickerMatch(symbol=symbol, method="alias_match", confidence=0.8)

    return list(matches.values())
