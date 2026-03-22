"""
models.py — Pydantic data models for the Sentiment Intelligence Engine.

Defines the validated schema for every piece of ingested data and
every LLM-extracted sentiment signal. All downstream code works with
these models — never with raw dicts.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

import pandas as pd
from pydantic import BaseModel, Field, field_validator


# ── Ingested Item (Module 1 output) ────────────────────────────────
class IngestedItem(BaseModel):
    """A single piece of text ingested from a news or social source."""

    source: str = Field(
        ..., description="Origin of the data, e.g. 'newsapi' or 'reddit'"
    )
    ticker: str = Field(
        ..., description="NSE ticker symbol, e.g. 'HDFCBANK.NS'"
    )
    headline: str = Field(
        ..., description="Title / headline of the article or post"
    )
    body: Optional[str] = Field(
        default=None,
        description="Body text / description (may be None for headlines-only)",
    )
    timestamp: datetime = Field(
        ..., description="Publication timestamp (UTC or IST)"
    )

    @field_validator("headline")
    @classmethod
    def headline_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("headline must be a non-empty string")
        return v.strip()

    @field_validator("body", mode="before")
    @classmethod
    def clean_body(cls, v: str | None) -> str | None:
        if v is not None:
            v = v.strip()
            return v if v else None
        return None


# ── Sentiment Signal (Module 2 output — placeholder) ──────────────
class SentimentSignal(BaseModel):
    """Structured sentiment extracted by the LLM for a single text."""

    ticker: str
    sentiment_score: float = Field(..., ge=-1.0, le=1.0)
    confidence: float = Field(..., ge=0.0, le=1.0)
    key_themes: list[str] = Field(default_factory=list)
    time_horizon: str = Field(default="short_term")
    signal: str = Field(..., pattern=r"^(bullish|bearish|neutral)$")


# ── Helpers ─────────────────────────────────────────────────────────
def items_to_dataframe(items: list[IngestedItem]) -> pd.DataFrame:
    """Convert a list of IngestedItem models to a clean DataFrame."""
    if not items:
        return pd.DataFrame(
            columns=["source", "ticker", "headline", "body", "timestamp"]
        )
    records = [item.model_dump() for item in items]
    df = pd.DataFrame(records)
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True)
    return df
