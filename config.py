"""
config.py — Central configuration for the Sentiment Intelligence Engine.

Loads credentials from .env via pydantic-settings and defines all
project-wide constants (tickers, subreddits, lookback windows).
"""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


# ── Project paths ───────────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)


# ── Env-driven secrets ─────────────────────────────────────────────
class Settings(BaseSettings):
    """Reads API keys from .env automatically."""

    newsapi_key: str = Field(default="", alias="NEWSAPI_KEY")
    reddit_client_id: str = Field(default="", alias="REDDIT_CLIENT_ID")
    reddit_client_secret: str = Field(default="", alias="REDDIT_CLIENT_SECRET")
    reddit_user_agent: str = Field(
        default="SentimentEngine/1.0", alias="REDDIT_USER_AGENT"
    )

    model_config = {"env_file": str(ROOT_DIR / ".env"), "extra": "ignore"}


settings = Settings()


# ── Tickers & keyword mapping ──────────────────────────────────────
TICKERS: list[str] = [
    "HDFCBANK.NS",
    "ICICIBANK.NS",
    "RELIANCE.NS",
    "INFY.NS",
    "TCS.NS",
]

# Plain-English search keywords for each ticker (used by NewsAPI & Reddit)
TICKER_KEYWORDS: dict[str, list[str]] = {
    "HDFCBANK.NS":  ["HDFC Bank", "HDFCBANK", "HDFC"],
    "ICICIBANK.NS": ["ICICI Bank", "ICICIBANK", "ICICI"],
    "RELIANCE.NS":  ["Reliance Industries", "RELIANCE", "Reliance Jio", "RIL"],
    "INFY.NS":      ["Infosys", "INFY"],
    "TCS.NS":       ["TCS", "Tata Consultancy"],
}

# ── Reddit config ──────────────────────────────────────────────────
SUBREDDITS: list[str] = ["IndiaInvestments", "stocks"]
REDDIT_POST_LIMIT: int = 25          # posts per subreddit × ticker search
REDDIT_TIME_FILTER: str = "week"     # "hour", "day", "week", "month", etc.

# ── NewsAPI config ─────────────────────────────────────────────────
NEWS_LOOKBACK_DAYS: int = 7          # how far back to fetch articles
NEWS_PAGE_SIZE: int = 100            # max articles per request
NEWS_LANGUAGE: str = "en"
