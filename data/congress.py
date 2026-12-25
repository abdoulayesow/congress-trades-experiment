"""Quiver Quantitative API client for congressional trade disclosures.

Fetches the latest congress trading data and stores it to the signals table.
"""

import json
import logging
import os

import requests

from core.models import CongressSignal
from data.database import get_db

logger = logging.getLogger("captrader")

QUIVER_URL = "https://api.quiverquant.com/beta/live/congresstrading"


def fetch_congress_signals() -> list[CongressSignal]:
    """Fetch latest congressional trade disclosures from Quiver API.

    Returns parsed list of CongressSignal. On API error, logs warning
    and returns empty list (never raises).
    """
    api_key = os.environ.get("QUIVER_API_KEY", "")
    if not api_key:
        logger.error("QUIVER_API_KEY not set, cannot fetch congress signals")
        return []

    try:
        response = requests.get(
            QUIVER_URL,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        logger.warning("Quiver API error: %s", e)
        return []
    except (ValueError, KeyError) as e:
        logger.warning("Quiver API response parse error: %s", e)
        return []

    signals = []
    for record in data:
        try:
            signal = CongressSignal(
                ticker=record.get("Ticker", ""),
                politician_name=record.get("Representative", ""),
                party=record.get("Party", None),
                state=record.get("State", None),
                transaction_type=record.get("Transaction", ""),
                amount_range=record.get("Range", None),
                transaction_date=record.get("TransactionDate", None),
                disclosure_date=record.get("ReportDate", None),
                raw_data=json.dumps(record),
            )
            if signal.ticker and signal.politician_name and signal.transaction_type:
                signals.append(signal)
            else:
                logger.debug("Skipping incomplete record: %s", record)
        except Exception as e:
            logger.debug("Skipping unparseable record: %s — %s", record, e)

    logger.info("Fetched %d congress signals from Quiver", len(signals))
    return signals


def store_signals(signals: list[CongressSignal]) -> list[CongressSignal]:
    """Insert signals into the signals table, deduplicating by key fields.

    Returns each unique signal once with signal_id set. Dedupes both
    against rows already in DB and against repeats within the input list
    (Quiver occasionally emits more than one record per composite key).
    """
    stored: list[CongressSignal] = []
    seen: set[tuple[str, str, str | None]] = set()
    new_count = 0
    with get_db() as conn:
        for signal in signals:
            dedup_key = (signal.ticker, signal.politician_name, signal.transaction_date)
            if dedup_key in seen:
                continue
            seen.add(dedup_key)

            cursor = conn.execute(
                """INSERT OR IGNORE INTO signals
                   (ticker, politician_name, party, state, transaction_type,
                    amount_range, transaction_date, disclosure_date,
                    convergence_count, source, raw_data)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    signal.ticker,
                    signal.politician_name,
                    signal.party,
                    signal.state,
                    signal.transaction_type,
                    signal.amount_range,
                    signal.transaction_date,
                    signal.disclosure_date,
                    signal.convergence_count,
                    signal.source,
                    signal.raw_data,
                ),
            )

            if cursor.rowcount > 0:
                signal.signal_id = cursor.lastrowid
                new_count += 1
                logger.debug(
                    "Stored signal (id=%d): %s by %s",
                    signal.signal_id,
                    signal.ticker,
                    signal.politician_name,
                )
            else:
                row = conn.execute(
                    """SELECT id FROM signals
                       WHERE ticker = ? AND politician_name = ? AND transaction_date = ?""",
                    (signal.ticker, signal.politician_name, signal.transaction_date),
                ).fetchone()
                signal.signal_id = row["id"] if row else None
                logger.debug(
                    "Signal already exists: %s by %s",
                    signal.ticker,
                    signal.politician_name,
                )

            stored.append(signal)

    logger.info(
        "Stored %d signals (%d new, %d duplicate)",
        len(stored),
        new_count,
        len(stored) - new_count,
    )
    return stored
