"""Shared time helpers — UTC ISO + ET trading-day.

Several modules need the same now-as-ISO and ET-calendar-date logic. Keeping
the canonical form here avoids the (a) cross-module back-imports and (b) tiny
hand-rolled variants in pipeline.py, database.py, push_state.py.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")


def utc_now_iso() -> str:
    """Current UTC time as ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


def et_today_iso() -> str:
    """Today's ET calendar date as YYYY-MM-DD (the trading-day key)."""
    return datetime.now(ET).strftime("%Y-%m-%d")
