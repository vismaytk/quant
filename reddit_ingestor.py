"""
reddit_ingestor.py — Fetches posts from financial subreddits via PRAW.

Searches r/IndiaInvestments and r/stocks for each ticker's keywords
and normalises every matching submission into an IngestedItem.
"""

from __future__ import annotations

from datetime import datetime, timezone

import praw
from loguru import logger
from praw.exceptions import PRAWException

from config import (
    REDDIT_POST_LIMIT,
    REDDIT_TIME_FILTER,
    SUBREDDITS,
    TICKER_KEYWORDS,
    TICKERS,
    settings,
)
from models import IngestedItem


class RedditIngestor:
    """Pull posts from Reddit for each tracked ticker using PRAW."""

    def __init__(self) -> None:
        if not settings.reddit_client_id or not settings.reddit_client_secret:
            raise RuntimeError(
                "Reddit credentials missing. "
                "Copy .env.example → .env and add REDDIT_CLIENT_ID / SECRET."
            )
        self._reddit = praw.Reddit(
            client_id=settings.reddit_client_id,
            client_secret=settings.reddit_client_secret,
            user_agent=settings.reddit_user_agent,
        )
        # Read-only mode — no login needed
        self._reddit.read_only = True
        logger.info("RedditIngestor initialised (read-only)")

    # ── Public API ──────────────────────────────────────────────────
    def fetch_posts(
        self,
        subreddit_name: str,
        ticker: str,
        limit: int = REDDIT_POST_LIMIT,
    ) -> list[IngestedItem]:
        """Search a subreddit for posts related to a ticker."""

        keywords = TICKER_KEYWORDS.get(ticker, [ticker.replace(".NS", "")])
        query = " OR ".join(keywords)

        logger.debug(
            "Reddit search r/{} for {}: q={!r}  limit={}  time={}",
            subreddit_name, ticker, query, limit, REDDIT_TIME_FILTER,
        )

        try:
            subreddit = self._reddit.subreddit(subreddit_name)
            submissions = subreddit.search(
                query=query,
                sort="new",
                time_filter=REDDIT_TIME_FILTER,
                limit=limit,
            )
        except PRAWException as exc:
            logger.warning(
                "PRAW error searching r/{} for {}: {}", subreddit_name, ticker, exc
            )
            return []
        except Exception as exc:
            logger.warning(
                "Unexpected error searching r/{} for {}: {}", subreddit_name, ticker, exc
            )
            return []

        items: list[IngestedItem] = []
        for submission in submissions:
            try:
                item = IngestedItem(
                    source="reddit",
                    ticker=ticker,
                    headline=submission.title,
                    body=submission.selftext or None,
                    timestamp=datetime.fromtimestamp(
                        submission.created_utc, tz=timezone.utc
                    ),
                )
                items.append(item)
            except Exception as exc:
                logger.debug(
                    "Skipping submission: {} — {}", submission.title[:50], exc
                )

        logger.info(
            "Reddit r/{} ➜ {} posts for {}", subreddit_name, len(items), ticker
        )
        return items

    def fetch_all(self) -> list[IngestedItem]:
        """Fetch posts for every ticker across all configured subreddits."""
        all_items: list[IngestedItem] = []
        for sub in SUBREDDITS:
            for ticker in TICKERS:
                all_items.extend(self.fetch_posts(sub, ticker))
        logger.info(
            "Reddit total: {} posts across {} subreddits × {} tickers",
            len(all_items), len(SUBREDDITS), len(TICKERS),
        )
        return all_items
