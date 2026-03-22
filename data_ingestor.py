"""
data_ingestor.py — Orchestrates NewsAPI + Reddit ingestion into a single DataFrame.

Merges results from both sources, deduplicates, converts timestamps to IST,
and persists the output to CSV for auditability.
"""

from __future__ import annotations

from datetime import timezone, timedelta

import pandas as pd
from loguru import logger

from config import DATA_DIR
from models import IngestedItem, items_to_dataframe
from news_ingestor import NewsIngestor
from reddit_ingestor import RedditIngestor


# Indian Standard Time offset
IST = timezone(timedelta(hours=5, minutes=30))


class DataIngestor:
    """
    High-level orchestrator that pulls from all data sources,
    merges, deduplicates, and saves a clean CSV.
    """

    def __init__(self) -> None:
        self._news = NewsIngestor()
        self._reddit = RedditIngestor()
        logger.info("DataIngestor ready (NewsAPI + Reddit)")

    def ingest(self) -> pd.DataFrame:
        """
        Run the full ingestion pipeline.

        Returns
        -------
        pd.DataFrame
            Columns: [source, ticker, headline, body, timestamp]
            Timestamps are in IST.
        """
        # 1 — Gather from all sources
        logger.info("Starting ingestion pipeline …")
        items: list[IngestedItem] = []

        try:
            items.extend(self._news.fetch_all())
        except Exception as exc:
            logger.error("News ingestion failed: {}", exc)

        try:
            items.extend(self._reddit.fetch_all())
        except Exception as exc:
            logger.error("Reddit ingestion failed: {}", exc)

        if not items:
            logger.warning("No items ingested from any source!")
            return items_to_dataframe([])

        # 2 — Convert to DataFrame
        df = items_to_dataframe(items)

        # 3 — Deduplicate by headline (keep first occurrence)
        before = len(df)
        df = df.drop_duplicates(subset=["headline", "ticker"], keep="first")
        dupes = before - len(df)
        if dupes:
            logger.info("Removed {} duplicate headlines", dupes)

        # 4 — Convert timestamps to IST
        df["timestamp"] = df["timestamp"].dt.tz_convert(IST)

        # 5 — Sort newest-first
        df = df.sort_values("timestamp", ascending=False).reset_index(drop=True)

        # 6 — Persist to CSV
        csv_path = DATA_DIR / "raw_ingested.csv"
        df.to_csv(csv_path, index=False)
        logger.info("Saved {} rows → {}", len(df), csv_path)

        # 7 — Log summary
        self._log_summary(df)

        return df

    @staticmethod
    def _log_summary(df: pd.DataFrame) -> None:
        """Print a nice breakdown of what was ingested."""
        logger.info("─── Ingestion Summary ───")
        logger.info("Total items : {}", len(df))
        logger.info(
            "By source   : {}",
            df["source"].value_counts().to_dict(),
        )
        logger.info(
            "By ticker   : {}",
            df["ticker"].value_counts().to_dict(),
        )
        logger.info("Date range  : {} → {}",
            df["timestamp"].min().strftime("%Y-%m-%d %H:%M IST"),
            df["timestamp"].max().strftime("%Y-%m-%d %H:%M IST"),
        )
