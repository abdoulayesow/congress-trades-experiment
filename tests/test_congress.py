"""Tests for data/congress.py — Quiver API fetch and signal storage."""

import json
import os
import sqlite3
from unittest.mock import MagicMock, patch

import pytest
import requests

from core.models import CongressSignal
from data.congress import fetch_congress_signals, store_signals


SAMPLE_QUIVER_RESPONSE = [
    {
        "Representative": "Nancy Pelosi",
        "Party": "D",
        "State": "CA",
        "Ticker": "NVDA",
        "Transaction": "Purchase",
        "Range": "$500,001 - $1,000,000",
        "TransactionDate": "2026-04-01",
        "ReportDate": "2026-04-08",
    },
    {
        "Representative": "Dan Crenshaw",
        "Party": "R",
        "State": "TX",
        "Ticker": "MSFT",
        "Transaction": "Sale",
        "Range": "$15,001 - $50,000",
        "TransactionDate": "2026-04-02",
        "ReportDate": "2026-04-09",
    },
]


class TestFetchCongressSignals:
    """Tests for fetch_congress_signals."""

    @patch("data.congress.requests.get")
    def test_parse_valid_response(self, mock_get, monkeypatch):
        monkeypatch.setenv("QUIVER_API_KEY", "test-key")
        mock_resp = MagicMock()
        mock_resp.json.return_value = SAMPLE_QUIVER_RESPONSE
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        signals = fetch_congress_signals()

        assert len(signals) == 2
        assert signals[0].ticker == "NVDA"
        assert signals[0].politician_name == "Nancy Pelosi"
        assert signals[0].party == "D"
        assert signals[0].transaction_type == "Purchase"
        assert signals[0].amount_range == "$500,001 - $1,000,000"
        assert signals[1].ticker == "MSFT"
        assert signals[1].politician_name == "Dan Crenshaw"

    @patch("data.congress.requests.get")
    def test_empty_response_returns_empty_list(self, mock_get, monkeypatch):
        monkeypatch.setenv("QUIVER_API_KEY", "test-key")
        mock_resp = MagicMock()
        mock_resp.json.return_value = []
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        signals = fetch_congress_signals()
        assert signals == []

    @patch("data.congress.requests.get")
    def test_api_error_returns_empty_list(self, mock_get, monkeypatch):
        monkeypatch.setenv("QUIVER_API_KEY", "test-key")
        mock_get.side_effect = requests.RequestException("Connection timeout")

        signals = fetch_congress_signals()
        assert signals == []

    def test_missing_api_key_returns_empty(self, monkeypatch):
        monkeypatch.delenv("QUIVER_API_KEY", raising=False)
        signals = fetch_congress_signals()
        assert signals == []

    @patch("data.congress.requests.get")
    def test_incomplete_records_skipped(self, mock_get, monkeypatch):
        monkeypatch.setenv("QUIVER_API_KEY", "test-key")
        mock_resp = MagicMock()
        mock_resp.json.return_value = [
            {"Representative": "Test", "Ticker": "", "Transaction": "Purchase"},
            SAMPLE_QUIVER_RESPONSE[0],
        ]
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        signals = fetch_congress_signals()
        assert len(signals) == 1
        assert signals[0].ticker == "NVDA"

    @patch("data.congress.requests.get")
    def test_raw_data_preserved(self, mock_get, monkeypatch):
        monkeypatch.setenv("QUIVER_API_KEY", "test-key")
        mock_resp = MagicMock()
        mock_resp.json.return_value = [SAMPLE_QUIVER_RESPONSE[0]]
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        signals = fetch_congress_signals()
        raw = json.loads(signals[0].raw_data)
        assert raw["Representative"] == "Nancy Pelosi"


class TestStoreSignals:
    """Tests for store_signals."""

    def test_store_sets_signal_id(self, tmp_db):
        signals = [
            CongressSignal(
                ticker="AAPL",
                politician_name="Test Person",
                transaction_type="Purchase",
                transaction_date="2026-04-01",
            ),
        ]
        result = store_signals(signals)
        assert len(result) == 1
        assert result[0].signal_id is not None
        assert result[0].signal_id > 0

    def test_deduplication(self, tmp_db):
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test Person",
            transaction_type="Purchase",
            transaction_date="2026-04-01",
        )
        first = store_signals([signal])
        second = store_signals([signal])

        assert first[0].signal_id == second[0].signal_id

        # Verify only one row in DB
        conn = sqlite3.connect(str(tmp_db))
        count = conn.execute("SELECT COUNT(*) FROM signals").fetchone()[0]
        conn.close()
        assert count == 1

    def test_different_signals_get_different_ids(self, tmp_db):
        signals = [
            CongressSignal(
                ticker="AAPL",
                politician_name="Person A",
                transaction_type="Purchase",
                transaction_date="2026-04-01",
            ),
            CongressSignal(
                ticker="MSFT",
                politician_name="Person B",
                transaction_type="Purchase",
                transaction_date="2026-04-02",
            ),
        ]
        result = store_signals(signals)
        assert result[0].signal_id != result[1].signal_id

    def test_dedupe_in_return_list(self, tmp_db):
        """store_signals returns one entry per (ticker, politician, date)
        even when the input list contains duplicates."""
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Test Person",
            transaction_type="Purchase",
            transaction_date="2026-04-01",
        )
        result = store_signals([signal, signal])
        assert len(result) == 1
        assert result[0].signal_id is not None

    def test_all_fields_persisted(self, tmp_db):
        signal = CongressSignal(
            ticker="NVDA",
            politician_name="Nancy Pelosi",
            party="D",
            state="CA",
            transaction_type="Purchase",
            amount_range="$500,001 - $1,000,000",
            transaction_date="2026-04-01",
            disclosure_date="2026-04-08",
            raw_data='{"test": true}',
        )
        store_signals([signal])

        conn = sqlite3.connect(str(tmp_db))
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM signals WHERE ticker = 'NVDA'").fetchone()
        conn.close()

        assert row["politician_name"] == "Nancy Pelosi"
        assert row["party"] == "D"
        assert row["state"] == "CA"
        assert row["amount_range"] == "$500,001 - $1,000,000"
        assert row["disclosure_date"] == "2026-04-08"
        assert row["source"] == "quiver"
