"""Tests for the equity_snapshots dashboard mirror table (CH-020)."""

from data.database import get_equity_history, record_equity_snapshot


class TestRecordEquitySnapshot:
    def test_first_write_per_date_persists(self, tmp_db):
        record_equity_snapshot("2026-06-04", 117_340.85)
        assert get_equity_history(30) == [("2026-06-04", 117_340.85)]

    def test_subsequent_writes_for_same_date_are_ignored(self, tmp_db):
        """INSERT OR IGNORE — the cycle_end snapshot is taken at most once per ET day."""
        record_equity_snapshot("2026-06-04", 117_340.85)
        record_equity_snapshot("2026-06-04", 999_999.00)
        record_equity_snapshot("2026-06-04", 1.00)
        assert get_equity_history(30) == [("2026-06-04", 117_340.85)]


class TestGetEquityHistory:
    def test_returns_chronological_order_oldest_first(self, tmp_db):
        record_equity_snapshot("2026-06-04", 100.0)
        record_equity_snapshot("2026-06-02", 90.0)
        record_equity_snapshot("2026-06-03", 95.0)
        history = get_equity_history(30)
        assert history == [
            ("2026-06-02", 90.0),
            ("2026-06-03", 95.0),
            ("2026-06-04", 100.0),
        ]

    def test_limit_takes_most_recent(self, tmp_db):
        for day, equity in [
            ("2026-06-01", 100.0),
            ("2026-06-02", 101.0),
            ("2026-06-03", 102.0),
            ("2026-06-04", 103.0),
        ]:
            record_equity_snapshot(day, equity)
        history = get_equity_history(2)
        assert history == [("2026-06-03", 102.0), ("2026-06-04", 103.0)]

    def test_empty_db_returns_empty_list(self, tmp_db):
        assert get_equity_history(30) == []
