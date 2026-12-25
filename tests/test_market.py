"""Tests for data/market.py — Alpaca market data and earnings check."""

import sqlite3
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest
from alpaca.data.enums import DataFeed

from core.models import EarningsOutcome
from data.market import check_earnings_proximity, fetch_historical_bars


class TestFetchHistoricalBars:
    @patch("data.market._get_alpaca_data_client")
    def test_returns_dataframe(self, mock_client_fn):
        mock_bar = MagicMock()
        mock_bar.open = 150.0
        mock_bar.high = 155.0
        mock_bar.low = 149.0
        mock_bar.close = 153.0
        mock_bar.volume = 1000000
        mock_bar.timestamp = datetime(2026, 4, 10, 16, 0, 0)

        mock_client = MagicMock()
        mock_client.get_stock_bars.return_value = {"AAPL": [mock_bar]}
        mock_client_fn.return_value = mock_client

        df = fetch_historical_bars("AAPL", days=200)

        assert df is not None
        assert len(df) == 1
        assert list(df.columns) == ["open", "high", "low", "close", "volume"]
        assert df.iloc[0]["close"] == 153.0

    @patch("data.market._get_alpaca_data_client")
    def test_api_error_is_unknown_not_none_scheduled(self, mock_client_fn):
        mock_client = MagicMock()
        mock_client.get_stock_bars.side_effect = Exception("API Error")
        mock_client_fn.return_value = mock_client

        df = fetch_historical_bars("AAPL")
        assert df is None

    @patch("data.market._get_alpaca_data_client")
    def test_empty_bars_returns_none(self, mock_client_fn):
        mock_client = MagicMock()
        mock_client.get_stock_bars.return_value = {"AAPL": []}
        mock_client_fn.return_value = mock_client

        df = fetch_historical_bars("AAPL")
        assert df is None

    @patch("data.market._get_alpaca_data_client")
    def test_request_uses_iex_feed(self, mock_client_fn):
        # Pins CH-001: the paper-tier Alpaca subscription requires IEX feed;
        # SIP (alpaca-py default) returns "subscription does not permit" errors.
        mock_client = MagicMock()
        mock_client.get_stock_bars.return_value = {"AAPL": []}
        mock_client_fn.return_value = mock_client

        fetch_historical_bars("AAPL")

        request = mock_client.get_stock_bars.call_args[0][0]
        assert request.feed == DataFeed.IEX


def _finnhub_response(*dates: str) -> MagicMock:
    """Build a mock requests.get return value with a Finnhub earningsCalendar."""
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "earningsCalendar": [
            {"date": d, "symbol": "AAPL", "epsEstimate": 1.5} for d in dates
        ],
    }
    mock_resp.raise_for_status.return_value = None
    return mock_resp


class TestCheckEarningsProximity:
    """Cache-first earnings proximity via Finnhub."""

    @pytest.fixture(autouse=True)
    def set_api_key(self, monkeypatch):
        monkeypatch.setenv("FINNHUB_API_KEY", "test-key")

    @patch("data.market.requests.get")
    def test_earnings_within_blackout(self, mock_get, tmp_db):
        future_date = (datetime.now().date() + timedelta(days=3)).strftime("%Y-%m-%d")
        mock_get.return_value = _finnhub_response(future_date)

        outcome, date_str = check_earnings_proximity("AAPL", blackout_days=5)
        assert outcome is EarningsOutcome.WITHIN
        assert date_str == future_date

    @patch("data.market.requests.get")
    def test_earnings_outside_blackout(self, mock_get, tmp_db):
        future_date = (datetime.now().date() + timedelta(days=30)).strftime("%Y-%m-%d")
        mock_get.return_value = _finnhub_response(future_date)

        outcome, date_str = check_earnings_proximity("AAPL", blackout_days=5)
        assert outcome is EarningsOutcome.OUTSIDE
        assert date_str == future_date

    @patch("data.market.requests.get")
    def test_finnhub_no_upcoming_earnings(self, mock_get, tmp_db):
        mock_get.return_value = _finnhub_response()  # empty list

        outcome, date_str = check_earnings_proximity("AAPL")
        assert outcome is EarningsOutcome.NONE_SCHEDULED
        assert date_str is None

    @patch("data.market.requests.get")
    def test_finnhub_picks_earliest_future_date(self, mock_get, tmp_db):
        soon = (datetime.now().date() + timedelta(days=3)).strftime("%Y-%m-%d")
        later = (datetime.now().date() + timedelta(days=60)).strftime("%Y-%m-%d")
        mock_get.return_value = _finnhub_response(later, soon)

        outcome, date_str = check_earnings_proximity("AAPL", blackout_days=5)
        assert outcome is EarningsOutcome.WITHIN
        assert date_str == soon

    @patch("data.market.requests.get")
    def test_api_error_is_unknown_not_none_scheduled(self, mock_get, tmp_db):
        mock_get.side_effect = Exception("Connection error")

        outcome, date_str = check_earnings_proximity("AAPL")
        assert outcome is EarningsOutcome.UNKNOWN
        assert date_str is None

    def test_missing_api_key_is_unknown(self, monkeypatch, tmp_db):
        monkeypatch.delenv("FINNHUB_API_KEY", raising=False)
        outcome, date_str = check_earnings_proximity("AAPL")
        assert outcome is EarningsOutcome.UNKNOWN
        assert date_str is None

    @patch("data.market.requests.get")
    def test_cache_hit_skips_http(self, mock_get, tmp_db):
        from data.database import set_cached_earnings

        future_date = (datetime.now().date() + timedelta(days=10)).strftime("%Y-%m-%d")
        set_cached_earnings("AAPL", future_date)

        outcome, date_str = check_earnings_proximity("AAPL", blackout_days=5)
        assert outcome is EarningsOutcome.OUTSIDE
        assert date_str == future_date
        mock_get.assert_not_called()

    @patch("data.market.requests.get")
    def test_cache_writes_after_fetch(self, mock_get, tmp_db):
        future_date = (datetime.now().date() + timedelta(days=10)).strftime("%Y-%m-%d")
        mock_get.return_value = _finnhub_response(future_date)

        check_earnings_proximity("AAPL", blackout_days=5)

        conn = sqlite3.connect(str(tmp_db))
        row = conn.execute(
            "SELECT next_earnings_date FROM earnings_cache WHERE ticker = ?",
            ("AAPL",),
        ).fetchone()
        conn.close()
        assert row is not None
        assert row[0] == future_date

    @patch("data.market.requests.get")
    def test_cache_expired_refreshes(self, mock_get, tmp_db):
        future_date = (datetime.now().date() + timedelta(days=10)).strftime("%Y-%m-%d")
        mock_get.return_value = _finnhub_response(future_date)

        # Seed cache with stale row (fetched 25h ago)
        conn = sqlite3.connect(str(tmp_db))
        conn.execute(
            """INSERT INTO earnings_cache (ticker, next_earnings_date, fetched_at)
               VALUES (?, ?, datetime('now', '-25 hours'))""",
            ("AAPL", "2099-01-01"),
        )
        conn.commit()
        conn.close()

        check_earnings_proximity("AAPL", blackout_days=5)
        mock_get.assert_called_once()

    @patch("data.market.requests.get")
    def test_cached_no_upcoming_is_none_scheduled(self, mock_get, tmp_db):
        """Cached value of NULL means Finnhub confirmed no upcoming earnings —
        must be distinguished from a cache miss (which would trigger refetch).
        """
        from data.database import set_cached_earnings

        set_cached_earnings("AAPL", None)

        outcome, date_str = check_earnings_proximity("AAPL")
        assert outcome is EarningsOutcome.NONE_SCHEDULED
        assert date_str is None
        mock_get.assert_not_called()
