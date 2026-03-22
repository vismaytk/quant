"""
main.py — CLI entry point for the Market Sentiment Intelligence Engine.

Usage
-----
    python main.py ingest          # Run Module 1 data ingestion
    python main.py ingest --help   # Show ingestion options

Future modules will add more sub-commands (sentiment, backtest, train, dashboard).
"""

from __future__ import annotations

import sys
from loguru import logger

# ── Configure loguru ────────────────────────────────────────────────
# Remove default handler and add a pretty one
logger.remove()
logger.add(
    sys.stderr,
    format=(
        "<green>{time:HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> — "
        "<level>{message}</level>"
    ),
    level="DEBUG",
    colorize=True,
)
logger.add(
    "logs/engine_{time:YYYY-MM-DD}.log",
    rotation="1 day",
    retention="7 days",
    level="DEBUG",
)


def cmd_ingest() -> None:
    """Run the full data-ingestion pipeline (Module 1)."""
    from data_ingestor import DataIngestor

    logger.info("═══ Module 1 — Data Ingestion ═══")
    ingestor = DataIngestor()
    df = ingestor.ingest()

    if df.empty:
        logger.warning("Pipeline finished but no data was ingested.")
    else:
        logger.success(
            "Pipeline complete — {} rows ingested and saved to data/raw_ingested.csv",
            len(df),
        )
        # Show a quick preview
        print("\n" + df.to_string(max_rows=10, max_cols=5) + "\n")


# ── CLI routing ─────────────────────────────────────────────────────
COMMANDS = {
    "ingest": cmd_ingest,
}


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print(
            "Usage: python main.py <command>\n"
            f"Available commands: {', '.join(COMMANDS)}"
        )
        sys.exit(1)

    command = sys.argv[1]
    COMMANDS[command]()


if __name__ == "__main__":
    main()
