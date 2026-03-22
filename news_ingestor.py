"""
news_ingestor.py — Fetches financial news headlines from NewsAPI.

Uses the newsapi-python client to search for articles matching each
ticker's keywords, then normalises each result into an IngestedItem.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from loguru import logger
from newsapi import NewsApiClient
from newsapi.newsapi_exception import NewsAPIException

from config import (
    NEWS_LANGUAGE,
    NEWS_LOOKBACK_DAYS,
    NEWS_PAGE_SIZE,
    TICKER_KEYWORDS,
    TICKERS,
    settings,
)
from models import IngestedItem


class NewsIngestor:
    """Pull headlines from NewsAPI for each tracked ticker."""

    def __init__(self) -> None:
        if not settings.newsapi_key:
            raise RuntimeError(
                "NEWSAPI_KEY is missing. "
                "Copy .env.example → .env and add your key."
            )
        self._client = NewsApiClient(api_key=settings.newsapi_key)
        logger.info("NewsIngestor initialised")

    # ── Public API ──────────────────────────────────────────────────
    def fetch_headlines(
        self,
        ticker: str,
        from_date: datetime | None = None,
        to_date: datetime | None = None,
    ) -> list[IngestedItem]:
        """Fetch articles for a single ticker and return IngestedItems."""

        keywords = TICKER_KEYWORDS.get(ticker, [ticker.replace(".NS", "")])
        query = " OR ".join(f'"{kw}"' for kw in keywords)

        now = datetime.now(tz=timezone.utc)
        if to_date is None:
            to_date = now
        if from_date is None:
            from_date = now - timedelta(days=NEWS_LOOKBACK_DAYS)

        logger.debug(
            "NewsAPI query for {}: q={!r}  from={}  to={}",
            ticker, query,
            from_date.strftime("%Y-%m-%d"),
            to_date.strftime("%Y-%m-%d"),
        )

        try:
            response = self._client.get_everything(
                q=query,
                from_param=from_date.strftime("%Y-%m-%dT%H:%M:%S"),
                to=to_date.strftime("%Y-%m-%dT%H:%M:%S"),
                language=NEWS_LANGUAGE,
                sort_by="publishedAt",
                page_size=NEWS_PAGE_SIZE,
            )
        except NewsAPIException as exc:
            logger.warning("NewsAPI error for {}: {}", ticker, exc)
            return []

        articles: list[dict] = response.get("articles", [])
        items: list[IngestedItem] = []

        for art in articles:
            # Skip removed / placeholder articles
            if art.get("title") in (None, "", "[Removed]"):
                continue
            try:
                item = IngestedItem(
                    source="newsapi",
                    ticker=ticker,
                    headline=art["title"],
                    body=art.get("description"),
                    timestamp=self._parse_timestamp(art.get("publishedAt", "")),
                )
                items.append(item)
            except Exception as exc:
                logger.debug("Skipping article: {} — {}", art.get("title", "?"), exc)

        logger.info(
            "NewsAPI ➜ {} articles for {}", len(items), ticker
        )
        return items

    def fetch_all(self) -> list[IngestedItem]:
        """Fetch articles for every tracked ticker."""
        all_items: list[IngestedItem] = []
        for ticker in TICKERS:
            all_items.extend(self.fetch_headlines(ticker))
        logger.info("NewsAPI total: {} articles across {} tickers", len(all_items), len(TICKERS))
        return all_items

    # ── Helpers ─────────────────────────────────────────────────────
    @staticmethod
    def _parse_timestamp(ts_str: str) -> datetime:
        """Parse ISO-8601 timestamp from NewsAPI into a timezone-aware datetime."""
        if not ts_str:
            return datetime.now(tz=timezone.utc)
        # NewsAPI usually returns  "2024-03-05T10:30:00Z"
        ts_str = ts_str.replace("Z", "+00:00")
        return datetime.fromisoformat(ts_str)
