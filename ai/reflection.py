"""Reflection Layer 1: pre-decision historical context retrieval.

Before every Claude call, queries SQLite for similar past situations
(same ticker, same politician) and provides them as context.
"""

import logging
from collections.abc import Callable

from pydantic import ValidationError

from core.models import PastTradeContext
from data.database import get_trades_by_politician, get_trades_by_ticker

logger = logging.getLogger("captrader")


def fetch_historical_context(
    ticker: str,
    politician_name: str,
    max_results: int = 3,
) -> list[PastTradeContext]:
    """Query SQLite for past trades relevant to this signal.

    Searches by same ticker first, then same politician.
    Deduplicates and returns up to max_results most recent.
    """
    seen: set[tuple[str, str | None]] = set()
    results: list[PastTradeContext] = []

    # Priority 1: same ticker
    for ctx in _hydrate_trade_rows(get_trades_by_ticker, ticker, max_results):
        key = (ctx.ticker, ctx.opened_at)
        if key not in seen:
            seen.add(key)
            results.append(ctx)

    # Priority 2: same politician (different tickers)
    if len(results) < max_results:
        remaining = max_results - len(results)
        for ctx in _hydrate_trade_rows(
            get_trades_by_politician, politician_name, remaining
        ):
            key = (ctx.ticker, ctx.opened_at)
            if key not in seen:
                seen.add(key)
                results.append(ctx)

    if results:
        logger.info(
            "Found %d past trade(s) for context (ticker=%s, politician=%s)",
            len(results),
            ticker,
            politician_name,
        )

    return results[:max_results]


def _hydrate_trade_rows(
    query_fn: Callable[[str], list[dict]],
    key: str,
    limit: int,
) -> list[PastTradeContext]:
    """Run a DB query function and convert rows to PastTradeContext."""
    try:
        rows = query_fn(key, limit=limit)
    except Exception:
        logger.warning("Failed to query past trades for %s", key, exc_info=True)
        return []

    results = []
    for row in rows:
        try:
            results.append(
                PastTradeContext(
                    ticker=row["ticker"],
                    politician_name=row["politician_name"],
                    action=row["action"] or "UNKNOWN",
                    confidence=row["confidence"] or 0.0,
                    entry_price=row["entry_price"],
                    close_price=row["close_price"],
                    realized_pnl=row["realized_pnl"],
                    reasoning=row["reasoning"] or "",
                    opened_at=row["opened_at"],
                    closed_at=row["closed_at"],
                )
            )
        except (KeyError, TypeError, ValidationError):
            logger.debug("Skipping unparseable trade row: %s", row)
    return results
