"""Tests for strategy/technical.py — indicator calculations and filter checks."""

import sqlite3
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from core.config import TechnicalConfig
from core.models import CongressSignal, EarningsOutcome, FilterResult, TechnicalSnapshot
from data.database import SCHEMA
from strategy.technical import (
    calculate_indicators,
    check_atr,
    check_earnings,
    check_rsi,
    check_trend,
    check_volume,
    run_all_filters,
)


def make_price_df(
    num_days: int = 100,
    base_price: float = 100.0,
    trend: float = 0.1,
    volume_base: int = 1000000,
) -> pd.DataFrame:
    """Create a synthetic price DataFrame for testing."""
    dates = pd.date_range(end="2026-04-10", periods=num_days, freq="B")
    prices = base_price + np.arange(num_days) * trend
    # Add some noise
    np.random.seed(42)
    noise = np.random.randn(num_days) * 0.5

    close = prices + noise
    high = close + abs(np.random.randn(num_days) * 0.3)
    low = close - abs(np.random.randn(num_days) * 0.3)
    open_prices = close + np.random.randn(num_days) * 0.2
    volume = volume_base + np.random.randint(-100000, 100000, num_days)

    df = pd.DataFrame({
        "open": open_prices,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume.astype(float),
    }, index=dates)

    return df


class TestCalculateIndicators:
    def test_all_indicators_populated(self):
        df = make_price_df(num_days=100)
        config = TechnicalConfig()
        snapshot = calculate_indicators(df, "AAPL", config)

        assert snapshot.ticker == "AAPL"
        assert snapshot.current_price > 0
        assert snapshot.sma_50 is not None
        assert snapshot.sma_10 is not None
        assert snapshot.sma_30 is not None
        assert snapshot.rsi_14 is not None
        assert snapshot.volume_current is not None
        assert snapshot.volume_avg_20 is not None
        assert snapshot.volume_ratio is not None
        assert snapshot.atr_14 is not None

    def test_sma_values_reasonable(self):
        df = make_price_df(num_days=100, base_price=100, trend=0.1)
        config = TechnicalConfig()
        snapshot = calculate_indicators(df, "AAPL", config)

        # With uptrend, SMA-10 should be > SMA-50 (shorter MA tracks recent higher prices)
        assert snapshot.sma_10 > snapshot.sma_50

    def test_rsi_in_range(self):
        df = make_price_df(num_days=100)
        config = TechnicalConfig()
        snapshot = calculate_indicators(df, "AAPL", config)

        assert 0 <= snapshot.rsi_14 <= 100

    def test_insufficient_data(self):
        """Short DataFrame should still return a snapshot (with None indicators)."""
        df = make_price_df(num_days=5)
        config = TechnicalConfig()
        snapshot = calculate_indicators(df, "AAPL", config)

        assert snapshot.current_price > 0
        # SMA-50 should be None with only 5 data points
        assert snapshot.sma_50 is None


class TestCheckTrend:
    def test_passes_when_uptrending(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL",
            current_price=150.0,
            sma_50=140.0,   # price above SMA-50
            sma_10=148.0,   # SMA-10 > SMA-30
            sma_30=145.0,
        )
        config = TechnicalConfig()
        result = check_trend(snapshot, signal_id=1, config=config)

        assert result.passed is True
        assert result.filter_name == "trend"

    def test_fails_price_below_sma50(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL",
            current_price=135.0,  # below SMA-50
            sma_50=140.0,
            sma_10=148.0,
            sma_30=145.0,
        )
        result = check_trend(snapshot, signal_id=1, config=TechnicalConfig())
        assert result.passed is False

    def test_fails_momentum(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL",
            current_price=150.0,
            sma_50=140.0,
            sma_10=143.0,   # SMA-10 < SMA-30
            sma_30=145.0,
        )
        result = check_trend(snapshot, signal_id=1, config=TechnicalConfig())
        assert result.passed is False

    def test_fails_insufficient_data(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL",
            current_price=150.0,
            sma_50=None,
        )
        result = check_trend(snapshot, signal_id=1, config=TechnicalConfig())
        assert result.passed is False
        assert "insufficient" in result.value


class TestCheckRSI:
    def test_passes_in_range(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=50.0)
        config = TechnicalConfig(rsi_lower=35, rsi_upper=65)
        result = check_rsi(snapshot, signal_id=1, config=config)
        assert result.passed is True

    def test_fails_overbought(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=75.0)
        config = TechnicalConfig(rsi_lower=35, rsi_upper=65)
        result = check_rsi(snapshot, signal_id=1, config=config)
        assert result.passed is False

    def test_fails_oversold(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=25.0)
        config = TechnicalConfig(rsi_lower=35, rsi_upper=65)
        result = check_rsi(snapshot, signal_id=1, config=config)
        assert result.passed is False

    def test_boundary_lower(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=35.0)
        config = TechnicalConfig(rsi_lower=35, rsi_upper=65)
        result = check_rsi(snapshot, signal_id=1, config=config)
        assert result.passed is True

    def test_boundary_upper(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=65.0)
        config = TechnicalConfig(rsi_lower=35, rsi_upper=65)
        result = check_rsi(snapshot, signal_id=1, config=config)
        assert result.passed is True

    def test_fails_insufficient_data(self):
        snapshot = TechnicalSnapshot(ticker="AAPL", current_price=150.0, rsi_14=None)
        result = check_rsi(snapshot, signal_id=1, config=TechnicalConfig())
        assert result.passed is False


class TestCheckVolume:
    def test_passes_above_threshold(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, volume_ratio=1.5
        )
        config = TechnicalConfig(volume_ratio_min=1.0)
        result = check_volume(snapshot, signal_id=1, config=config)
        assert result.passed is True

    def test_fails_below_threshold(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, volume_ratio=0.7
        )
        config = TechnicalConfig(volume_ratio_min=1.0)
        result = check_volume(snapshot, signal_id=1, config=config)
        assert result.passed is False

    def test_exact_threshold_passes(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, volume_ratio=1.0
        )
        config = TechnicalConfig(volume_ratio_min=1.0)
        result = check_volume(snapshot, signal_id=1, config=config)
        assert result.passed is True

    def test_fails_insufficient_data(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, volume_ratio=None
        )
        result = check_volume(snapshot, signal_id=1, config=TechnicalConfig())
        assert result.passed is False


class TestCheckATR:
    def test_always_passes(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, atr_14=3.5
        )
        result = check_atr(snapshot, signal_id=1)
        assert result.passed is True
        assert "3.50" in result.value

    def test_passes_even_without_data(self):
        snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0, atr_14=None
        )
        result = check_atr(snapshot, signal_id=1)
        assert result.passed is True
        assert "insufficient" in result.value


class TestCheckEarnings:
    @patch("strategy.technical.check_earnings_proximity")
    def test_within_blackout_fails(self, mock_check):
        mock_check.return_value = (EarningsOutcome.WITHIN, "2026-04-15")
        config = TechnicalConfig(earnings_blackout_days=5)
        result = check_earnings("AAPL", signal_id=1, config=config)
        assert result.passed is False
        assert "2026-04-15" in result.value

    @patch("strategy.technical.check_earnings_proximity")
    def test_outside_blackout_passes(self, mock_check):
        mock_check.return_value = (EarningsOutcome.OUTSIDE, "2026-05-15")
        config = TechnicalConfig(earnings_blackout_days=5)
        result = check_earnings("AAPL", signal_id=1, config=config)
        assert result.passed is True

    @patch("strategy.technical.check_earnings_proximity")
    def test_unavailable_fails_closed(self, mock_check):
        """CH-009: earnings data unavailable must fail-closed per CLAUDE.md rule 5."""
        mock_check.return_value = (EarningsOutcome.UNKNOWN, None)
        config = TechnicalConfig(earnings_blackout_days=5)
        result = check_earnings("AAPL", signal_id=1, config=config)
        assert result.passed is False
        assert result.value == "unavailable"


class TestRunAllFilters:
    """Integration tests for run_all_filters (S3.7)."""

    @pytest.fixture
    def tmp_db(self, tmp_path, monkeypatch):
        db_path = tmp_path / "test.db"
        monkeypatch.setattr("data.database.DB_PATH", db_path)
        conn = sqlite3.connect(str(db_path))
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(SCHEMA)
        # Insert a signal row so FK constraint is satisfied
        conn.execute(
            "INSERT INTO signals (id, ticker, politician_name, transaction_type) VALUES (1, 'AAPL', 'Test', 'Purchase')"
        )
        conn.commit()
        conn.close()
        return db_path

    @patch("strategy.technical.check_earnings_proximity")
    def test_all_pass(self, mock_earnings, tmp_db):
        mock_earnings.return_value = (EarningsOutcome.OUTSIDE, "2026-06-01")
        # Uptrending data with good RSI and volume
        df = make_price_df(num_days=100, base_price=100, trend=0.1)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=1,
        )
        config = TechnicalConfig()
        summary = run_all_filters(signal, df, config)

        assert summary.technical is not None
        assert len(summary.filters) == 5
        # All gate filters should pass for this uptrending data
        assert summary.all_passed is True

    @patch("strategy.technical.check_earnings_proximity")
    def test_one_filter_fails(self, mock_earnings, tmp_db):
        mock_earnings.return_value = (EarningsOutcome.WITHIN, "2026-04-15")  # earnings within blackout
        df = make_price_df(num_days=100)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=1,
        )
        config = TechnicalConfig()
        summary = run_all_filters(signal, df, config)

        assert summary.all_passed is False
        earnings_filter = [f for f in summary.filters if f.filter_name == "earnings"][0]
        assert earnings_filter.passed is False

    @patch("strategy.technical.check_earnings_proximity")
    def test_filter_results_stored_to_db(self, mock_earnings, tmp_db):
        mock_earnings.return_value = (EarningsOutcome.UNKNOWN, None)
        df = make_price_df(num_days=100)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=1,
        )
        run_all_filters(signal, df, TechnicalConfig())

        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute("SELECT COUNT(*) FROM filter_results WHERE signal_id = 1").fetchone()[0]
        conn.close()
        assert count == 5  # trend, rsi, volume, atr, earnings

    @patch("strategy.technical.check_earnings_proximity")
    def test_summary_includes_politician(self, mock_earnings, tmp_db):
        mock_earnings.return_value = (EarningsOutcome.UNKNOWN, None)
        from core.models import PoliticianRecord
        politician = PoliticianRecord(name="Test", party="D", win_rate=0.7)
        df = make_price_df(num_days=100)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=1,
        )
        summary = run_all_filters(signal, df, TechnicalConfig(), politician=politician)
        assert summary.politician is not None
        assert summary.politician.win_rate == 0.7

    def test_requires_signal_id(self, tmp_db):
        df = make_price_df(num_days=100)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=None,
        )
        with pytest.raises(ValueError, match="signal_id"):
            run_all_filters(signal, df, TechnicalConfig())

    @patch("strategy.technical.check_earnings_proximity")
    def test_re_evaluation_appends_rather_than_overwriting(
        self, mock_earnings, tmp_db,
    ):
        """CH-024: every evaluation is kept, not collapsed to the latest.

        This deliberately reverses the previous dedup behaviour. A UNIQUE
        (signal_id, filter_name) index meant a signal re-evaluated on a later
        scan silently erased its own history — which is why the weekly
        reflection reported a phantom "technical bypass" every Sunday, and why
        the funnel counts in the 2026-08-01 strategy review could only be
        stated as a lower bound.
        """
        mock_earnings.return_value = (EarningsOutcome.UNKNOWN, None)
        df = make_price_df(num_days=100)
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test",
            transaction_type="Purchase",
            signal_id=1,
        )
        run_all_filters(signal, df, TechnicalConfig())
        run_all_filters(signal, df, TechnicalConfig())

        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute(
            "SELECT COUNT(*) FROM filter_results WHERE signal_id = 1",
        ).fetchone()[0]
        distinct_filters = conn.execute(
            "SELECT COUNT(DISTINCT filter_name) FROM filter_results WHERE signal_id = 1",
        ).fetchone()[0]
        conn.close()

        assert distinct_filters == 5
        assert count == 10, f"expected both evaluations retained, got {count} rows"
