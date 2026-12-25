"""Tests for scripts/backfill_politician_win_rate.py (CH-022 precondition)."""

import sqlite3
from datetime import date, timedelta

import pandas as pd
import pytest

from scripts.backfill_politician_win_rate import (
    PoliticianStats,
    compute_politician_stats,
    write_stats,
)


def _bars(start: date, days: int, prices: list[float]) -> pd.DataFrame:
    """Build a DataFrame with a UTC daily DatetimeIndex starting at `start`."""
    assert len(prices) == days, "len(prices) must equal days"
    idx = pd.date_range(start=start, periods=days, freq="D", tz="UTC")
    return pd.DataFrame({"close": prices}, index=idx)


# Anchor "today" so MIN_ELAPSED_DAYS / EVAL_WINDOW_DAYS produce stable arithmetic.
TODAY = date(2026, 6, 26)
# Buy date 60 days ago — comfortably past the 14d minimum and well inside 365d.
T_BUY = TODAY - timedelta(days=60)
# Bars cover from buy through today, inclusive.
BARS_START = T_BUY
BARS_LEN = (TODAY - BARS_START).days + 1


class TestComputePoliticianStats:
    def test_above_spy_counts_as_profitable(self):
        # Stock +10%, SPY +5% over the 60-day window → excess = +5% → profitable.
        ticker = _bars(BARS_START, BARS_LEN, [100.0 + i * (10.0 / BARS_LEN) for i in range(BARS_LEN)])
        spy = _bars(BARS_START, BARS_LEN, [100.0 + i * (5.0 / BARS_LEN) for i in range(BARS_LEN)])
        purchases = [("Alice", "AAPL", T_BUY.isoformat())]
        stats = compute_politician_stats(purchases, {"AAPL": ticker}, spy, today=TODAY)
        assert len(stats) == 1
        assert stats[0] == PoliticianStats("Alice", 1, 1)
        assert stats[0].win_rate == 1.0

    def test_below_spy_counts_as_unprofitable(self):
        ticker = _bars(BARS_START, BARS_LEN, [100.0 for _ in range(BARS_LEN)])  # flat
        spy = _bars(BARS_START, BARS_LEN, [100.0 + i * (10.0 / BARS_LEN) for i in range(BARS_LEN)])
        purchases = [("Bob", "TSLA", T_BUY.isoformat())]
        stats = compute_politician_stats(purchases, {"TSLA": ticker}, spy, today=TODAY)
        assert stats[0] == PoliticianStats("Bob", 1, 0)
        assert stats[0].win_rate == 0.0

    def test_mixed_purchases_yield_fractional_win_rate(self):
        ticker_a = _bars(BARS_START, BARS_LEN, [100.0 + i for i in range(BARS_LEN)])      # +N%
        ticker_b = _bars(BARS_START, BARS_LEN, [100.0 - i * 0.5 for i in range(BARS_LEN)])  # -N%
        spy = _bars(BARS_START, BARS_LEN, [100.0 for _ in range(BARS_LEN)])
        purchases = [("Cara", "A", T_BUY.isoformat()), ("Cara", "B", T_BUY.isoformat())]
        stats = compute_politician_stats(purchases, {"A": ticker_a, "B": ticker_b}, spy, today=TODAY)
        assert stats[0] == PoliticianStats("Cara", 2, 1)
        assert stats[0].win_rate == 0.5

    def test_too_recent_purchase_skipped(self):
        # 7 days < MIN_ELAPSED_DAYS=14 → skip.
        recent = TODAY - timedelta(days=7)
        ticker = _bars(recent - timedelta(days=1), 10, [100.0] * 10)
        spy = _bars(recent - timedelta(days=1), 10, [100.0] * 10)
        purchases = [("Dan", "X", recent.isoformat())]
        stats = compute_politician_stats(purchases, {"X": ticker}, spy, today=TODAY)
        assert stats == []

    def test_missing_market_data_skipped(self):
        spy = _bars(BARS_START, BARS_LEN, [100.0] * BARS_LEN)
        purchases = [("Eve", "MISSING", T_BUY.isoformat())]
        stats = compute_politician_stats(purchases, {}, spy, today=TODAY)
        assert stats == []  # ticker_bars dict has no entry → skip


class TestWriteStats:
    def test_writes_new_politician(self, tmp_db):
        stats = [PoliticianStats("Frank", 5, 3)]
        written = write_stats(stats, seeded_from="backfill_v1_2026-06-26")
        assert written == 1
        conn = sqlite3.connect(str(tmp_db))
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM politicians WHERE name='Frank'").fetchone()
        conn.close()
        assert row["total_trades_tracked"] == 5
        assert row["profitable_trades"] == 3
        assert row["win_rate"] == pytest.approx(0.6)
        assert row["seeded_from"] == "backfill_v1_2026-06-26"

    def test_upsert_overwrites_existing(self, tmp_db):
        write_stats([PoliticianStats("Gina", 2, 1)], seeded_from="run-1")
        write_stats([PoliticianStats("Gina", 10, 7)], seeded_from="run-2")
        conn = sqlite3.connect(str(tmp_db))
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM politicians WHERE name='Gina'").fetchone()
        conn.close()
        assert row["total_trades_tracked"] == 10  # not 12
        assert row["profitable_trades"] == 7
        assert row["seeded_from"] == "run-2"
