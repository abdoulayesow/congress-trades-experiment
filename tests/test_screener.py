"""Tests for strategy/screener.py — congress signal screening."""

import sqlite3
from datetime import date

import pytest

from core.config import CongressConfig
from core.models import CongressSignal, PoliticianRecord
from strategy.screener import (
    apply_convergence_gate,
    apply_politician_quality_gate,
    collapse_per_ticker,
    label_convergence,
    label_politician_records,
    filter_signals,
    get_politician_record,
    parse_amount_range,
    signal_ages,
    update_politician_record,
)


def make_signal(
    ticker="AAPL",
    politician="Test Person",
    tx_type="Purchase",
    amount="$15,001 - $50,000",
    tx_date="2026-04-05",
    disc_date="2026-04-08",
) -> CongressSignal:
    return CongressSignal(
        ticker=ticker,
        politician_name=politician,
        transaction_type=tx_type,
        amount_range=amount,
        transaction_date=tx_date,
        disclosure_date=disc_date,
    )


class TestParseAmountRange:
    def test_standard_range(self):
        assert parse_amount_range("$15,001 - $50,000") == 15001

    def test_large_range(self):
        assert parse_amount_range("$500,001 - $1,000,000") == 500001

    def test_small_range(self):
        assert parse_amount_range("$1,001 - $15,000") == 1001

    def test_no_dollar_sign(self):
        assert parse_amount_range("15001 - 50000") == 15001

    def test_none_returns_zero(self):
        assert parse_amount_range(None) == 0

    def test_empty_string_returns_zero(self):
        assert parse_amount_range("") == 0

    def test_malformed_returns_zero(self):
        assert parse_amount_range("unknown") == 0


class TestFilterSignals:
    def test_purchase_only(self):
        config = CongressConfig()
        signals = [
            make_signal(tx_type="Purchase"),
            make_signal(ticker="MSFT", tx_type="Sale"),
        ]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert len(result) == 1
        assert result[0].ticker == "AAPL"

    def test_minimum_amount_filter(self):
        config = CongressConfig(min_amount=15000)
        signals = [
            make_signal(amount="$15,001 - $50,000"),  # passes
            make_signal(ticker="MSFT", amount="$1,001 - $15,000"),  # fails (1001 < 15000)
        ]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert len(result) == 1
        assert result[0].ticker == "AAPL"

    def test_disclosure_age_filter(self):
        config = CongressConfig(max_disclosure_age_days=7)
        signals = [
            make_signal(disc_date="2026-04-08"),  # 2 days old = pass
            make_signal(ticker="MSFT", disc_date="2026-03-25"),  # 16 days old = fail
        ]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert len(result) == 1
        assert result[0].ticker == "AAPL"

    def test_stale_signal_logged_as_skipped(self):
        config = CongressConfig(max_disclosure_age_days=7)
        signals = [make_signal(disc_date="2026-03-01")]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert result == []

    def test_all_filters_combined(self):
        config = CongressConfig(min_amount=15000, max_disclosure_age_days=7)
        signals = [
            make_signal(),  # passes all
            make_signal(ticker="FAIL1", tx_type="Sale"),
            make_signal(ticker="FAIL2", amount="$1,001 - $15,000"),
            make_signal(ticker="FAIL3", disc_date="2026-01-01"),
        ]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert len(result) == 1
        assert result[0].ticker == "AAPL"

    def test_unparseable_disclosure_falls_back_to_transaction_clock(self):
        """One bad clock is survivable — the other still establishes age.

        This test used to be called `test_unparseable_date_allows_through`
        and asserted a blanket fail-open. It passed then for the wrong
        reason: make_signal supplies a valid tx_date, so the signal was
        never actually dateless.
        """
        config = CongressConfig()
        signals = [make_signal(disc_date="not-a-date", tx_date="2026-04-05")]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert len(result) == 1

    def test_no_parseable_date_at_all_fails_closed(self):
        """A signal whose age cannot be established is not fresh (Rule 5)."""
        config = CongressConfig()
        signals = [make_signal(disc_date="not-a-date", tx_date="also-garbage")]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert result == []

    def test_missing_both_dates_fails_closed(self):
        config = CongressConfig()
        signals = [make_signal(disc_date=None, tx_date=None)]
        result = filter_signals(signals, config, today=date(2026, 4, 10))
        assert result == []


class TestSignalAges:
    """Both clocks, reported separately — the defect CH-024 surfaced.

    A purchase made 116 days before it was disclosed is 3 days old on the
    disclosure clock and 119 on the transaction clock. The screener gates on
    the first; until now it only ever logged the first, so a four-month-old
    conviction was recorded as 'fresh'.
    """

    def test_both_clocks_reported(self):
        s = make_signal(tx_date="2026-04-01", disc_date="2026-08-01")
        assert signal_ages(s, date(2026, 8, 4)) == (3, 125)

    def test_same_day_disclosure(self):
        s = make_signal(tx_date="2026-08-01", disc_date="2026-08-01")
        assert signal_ages(s, date(2026, 8, 1)) == (0, 0)

    def test_unparseable_disclosure_yields_none_for_that_clock_only(self):
        s = make_signal(disc_date="nope", tx_date="2026-08-01")
        assert signal_ages(s, date(2026, 8, 4)) == (None, 3)

    def test_missing_transaction_date(self):
        s = make_signal(disc_date="2026-08-01", tx_date=None)
        assert signal_ages(s, date(2026, 8, 4)) == (3, None)

    def test_both_unparseable(self):
        s = make_signal(disc_date="x", tx_date="y")
        assert signal_ages(s, date(2026, 8, 4)) == (None, None)


class TestLabelConvergence:
    def test_two_politicians_same_ticker(self):
        signals = [
            make_signal(ticker="AAPL", politician="Person A"),
            make_signal(ticker="AAPL", politician="Person B"),
        ]
        result = label_convergence(signals, threshold=2)
        assert all(s.convergence_count == 2 for s in result)

    def test_single_politician_stays_at_one(self):
        signals = [make_signal(ticker="AAPL", politician="Person A")]
        result = label_convergence(signals, threshold=2)
        assert result[0].convergence_count == 1

    def test_different_tickers_independent(self):
        signals = [
            make_signal(ticker="AAPL", politician="Person A"),
            make_signal(ticker="MSFT", politician="Person B"),
        ]
        result = label_convergence(signals, threshold=2)
        assert all(s.convergence_count == 1 for s in result)

    def test_three_politicians_same_ticker(self):
        signals = [
            make_signal(ticker="NVDA", politician="A"),
            make_signal(ticker="NVDA", politician="B"),
            make_signal(ticker="NVDA", politician="C"),
        ]
        result = label_convergence(signals, threshold=2)
        assert all(s.convergence_count == 3 for s in result)


class TestApplyConvergenceGate:
    """CH-008: gate filters out signals below convergence_threshold."""

    def test_drops_signals_below_min_count(self):
        signals = [
            make_signal(ticker="AAPL", politician="A"),
            make_signal(ticker="MSFT", politician="B"),
        ]
        label_convergence(signals, threshold=2)
        # Both ended at convergence_count=1 (one politician per ticker)
        result = apply_convergence_gate(signals, min_count=2)
        assert result == []

    def test_keeps_signals_at_or_above_min_count(self):
        signals = [
            make_signal(ticker="AAPL", politician="A"),
            make_signal(ticker="AAPL", politician="B"),
        ]
        label_convergence(signals, threshold=2)
        result = apply_convergence_gate(signals, min_count=2)
        assert len(result) == 2
        assert all(s.ticker == "AAPL" for s in result)

    def test_mixed_tickers_partial_pass(self):
        signals = [
            make_signal(ticker="NVDA", politician="A"),
            make_signal(ticker="NVDA", politician="B"),
            make_signal(ticker="NVDA", politician="C"),
            make_signal(ticker="LONE", politician="D"),
        ]
        label_convergence(signals, threshold=2)
        result = apply_convergence_gate(signals, min_count=2)
        assert {s.ticker for s in result} == {"NVDA"}
        assert len(result) == 3

    def test_empty_input_returns_empty(self):
        assert apply_convergence_gate([], min_count=2) == []


class TestApplyPoliticianQualityGate:
    """CH-022: politician track-record gate with neutral-prior admit path."""

    def _signal_with_record(self, name: str, total: int, win_rate: float) -> CongressSignal:
        signal = CongressSignal(
            ticker="AAPL",
            politician_name=name,
            transaction_type="Purchase",
        )
        signal.politician_record = PoliticianRecord(
            name=name,
            total_trades_tracked=total,
            profitable_trades=int(round(total * win_rate)),
            win_rate=win_rate,
        )
        return signal

    def test_below_sample_threshold_admits_by_default(self):
        signal = self._signal_with_record("New Entrant", total=3, win_rate=0.0)
        passed = apply_politician_quality_gate(
            [signal], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == [signal]

    def test_above_sample_above_min_win_rate_passes(self):
        signal = self._signal_with_record("High Performer", total=10, win_rate=0.7)
        passed = apply_politician_quality_gate(
            [signal], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == [signal]

    def test_above_sample_below_min_win_rate_rejected(self):
        signal = self._signal_with_record("Low Performer", total=10, win_rate=0.3)
        passed = apply_politician_quality_gate(
            [signal], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == []

    def test_boundary_at_exactly_min_win_rate_passes(self):
        signal = self._signal_with_record("Boundary", total=10, win_rate=0.5)
        passed = apply_politician_quality_gate(
            [signal], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == [signal]

    def test_missing_politician_record_admits_by_default(self):
        signal = CongressSignal(
            ticker="AAPL", politician_name="Untracked", transaction_type="Purchase",
        )
        assert signal.politician_record is None
        passed = apply_politician_quality_gate(
            [signal], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == [signal]

    def test_empty_input_returns_empty(self):
        passed = apply_politician_quality_gate(
            [], min_win_rate=0.5, min_sample_purchases=5,
        )
        assert passed == []


class TestLabelPoliticianRecords:
    """CH-022: label step populates politician_record with one DB lookup per name."""

    def test_populates_record_on_each_signal(self, tmp_db):
        conn = sqlite3.connect(str(tmp_db))
        conn.execute(
            """INSERT INTO politicians (name, total_trades_tracked, profitable_trades, win_rate)
               VALUES ('Alice', 10, 7, 0.7)""",
        )
        conn.commit()
        conn.close()
        signals = [
            CongressSignal(ticker="AAPL", politician_name="Alice", transaction_type="Purchase"),
            CongressSignal(ticker="MSFT", politician_name="Alice", transaction_type="Purchase"),
        ]
        labeled = label_politician_records(signals)
        assert all(s.politician_record is not None for s in labeled)
        assert all(s.politician_record.win_rate == 0.7 for s in labeled)
        # Same name → same cached record instance.
        assert labeled[0].politician_record is labeled[1].politician_record


class TestCollapsePerTicker:
    """CH-015: same-cycle duplicate-signal protection.

    Convergence labels every signal in a cluster; without this collapse,
    downstream Claude + risk-sizing fire once per signal — 2× position on
    a single thesis. Tiebreaker: highest amount bucket, then most recent
    disclosure_date.
    """

    def test_collapse_per_ticker_picks_highest_amount(self):
        signals = [
            make_signal(ticker="MRVL", politician="Donalds",
                        amount="$1,001 - $15,000"),
            make_signal(ticker="MRVL", politician="Salazar",
                        amount="$15,001 - $50,000"),
        ]
        result = collapse_per_ticker(signals)
        assert len(result) == 1
        assert result[0].politician_name == "Salazar"

    def test_collapse_per_ticker_preserves_convergence_count(self):
        signals = [
            make_signal(ticker="MRVL", politician="A"),
            make_signal(ticker="MRVL", politician="B"),
        ]
        label_convergence(signals, threshold=2)
        result = collapse_per_ticker(signals)
        assert len(result) == 1
        assert result[0].convergence_count == 2

    def test_collapse_per_ticker_disjoint_tickers_passthrough(self):
        signals = [
            make_signal(ticker="MRVL", politician="A"),
            make_signal(ticker="MSFT", politician="B"),
            make_signal(ticker="NVDA", politician="C"),
        ]
        result = collapse_per_ticker(signals)
        assert len(result) == 3
        assert {s.ticker for s in result} == {"MRVL", "MSFT", "NVDA"}

    def test_collapse_per_ticker_disclosure_date_tiebreak(self):
        signals = [
            make_signal(ticker="TSLA", politician="Older",
                        amount="$15,001 - $50,000", disc_date="2026-05-01"),
            make_signal(ticker="TSLA", politician="Newer",
                        amount="$15,001 - $50,000", disc_date="2026-05-10"),
        ]
        result = collapse_per_ticker(signals)
        assert len(result) == 1
        assert result[0].politician_name == "Newer"


class TestPoliticianTracking:
    def test_new_politician_created_with_zero_stats(self, tmp_db):
        record = get_politician_record("New Politician")
        assert record.name == "New Politician"
        assert record.total_trades_tracked == 0
        assert record.profitable_trades == 0
        assert record.win_rate == 0.0

    def test_existing_politician_returned(self, tmp_db):
        # Insert a politician with stats
        conn = sqlite3.connect(str(tmp_db))
        conn.execute(
            "INSERT INTO politicians (name, party, state, total_trades_tracked, profitable_trades, win_rate) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            ("Nancy Pelosi", "D", "CA", 10, 7, 0.7),
        )
        conn.commit()
        conn.close()

        record = get_politician_record("Nancy Pelosi")
        assert record.party == "D"
        assert record.total_trades_tracked == 10
        assert record.win_rate == 0.7

    def test_update_profitable_trade(self, tmp_db):
        get_politician_record("Test Person")  # create
        update_politician_record("Test Person", profitable=True)

        record = get_politician_record("Test Person")
        assert record.total_trades_tracked == 1
        assert record.profitable_trades == 1
        assert record.win_rate == 1.0

    def test_update_losing_trade(self, tmp_db):
        get_politician_record("Test Person")
        update_politician_record("Test Person", profitable=False)

        record = get_politician_record("Test Person")
        assert record.total_trades_tracked == 1
        assert record.profitable_trades == 0
        assert record.win_rate == 0.0

    def test_update_multiple_trades(self, tmp_db):
        get_politician_record("Test Person")
        update_politician_record("Test Person", profitable=True)
        update_politician_record("Test Person", profitable=True)
        update_politician_record("Test Person", profitable=False)

        record = get_politician_record("Test Person")
        assert record.total_trades_tracked == 3
        assert record.profitable_trades == 2
        assert abs(record.win_rate - 2 / 3) < 0.001
