"""Tests for ai/reflection.py — historical context retrieval."""

import sqlite3

import pytest

from ai.reflection import fetch_historical_context
from core.models import PastTradeContext


def _seed_trade(tmp_path, ticker, politician, action="BUY", confidence=0.8,
                entry_price=100.0, close_price=110.0, pnl=500.0,
                reasoning="Test reasoning", opened_at="2026-04-01",
                closed_at="2026-04-10"):
    """Insert a signal, claude_log, and trade into the test DB."""
    import data.database as db

    with db.get_db() as conn:
        # Insert signal
        cur = conn.execute(
            """INSERT INTO signals (ticker, politician_name, transaction_type)
               VALUES (?, ?, 'Purchase')""",
            (ticker, politician),
        )
        signal_id = cur.lastrowid

        # Insert claude_log
        cur = conn.execute(
            """INSERT INTO claude_logs
               (signal_id, prompt_version, prompt_text, response_raw,
                action, confidence, reasoning, model, tokens_in, tokens_out, latency_ms)
               VALUES (?, 'v1', 'test prompt', 'test response',
                       ?, ?, ?, 'test-model', 100, 50, 500)""",
            (signal_id, action, confidence, reasoning),
        )
        claude_log_id = cur.lastrowid

        # Insert trade
        conn.execute(
            """INSERT INTO trades
               (signal_id, claude_log_id, ticker, quantity, entry_price,
                close_price, realized_pnl, status, opened_at, closed_at)
               VALUES (?, ?, ?, 10, ?, ?, ?, 'closed', ?, ?)""",
            (signal_id, claude_log_id, ticker, entry_price,
             close_price, pnl, opened_at, closed_at),
        )


class TestFetchHistoricalContext:
    def test_no_history_returns_empty(self, tmp_db):
        result = fetch_historical_context("AAPL", "Nancy Pelosi")
        assert result == []

    def test_finds_trades_by_ticker(self, tmp_db):
        _seed_trade(tmp_db, "AAPL", "Nancy Pelosi", entry_price=150.0, pnl=300.0)
        result = fetch_historical_context("AAPL", "Other Person")
        assert len(result) == 1
        assert result[0].ticker == "AAPL"
        assert result[0].politician_name == "Nancy Pelosi"
        assert result[0].entry_price == 150.0

    def test_finds_trades_by_politician(self, tmp_db):
        _seed_trade(tmp_db, "MSFT", "Nancy Pelosi")
        result = fetch_historical_context("AAPL", "Nancy Pelosi")
        assert len(result) == 1
        assert result[0].ticker == "MSFT"
        assert result[0].politician_name == "Nancy Pelosi"

    def test_deduplicates_across_queries(self, tmp_db):
        # Same trade should appear once even though it matches both ticker and politician
        _seed_trade(tmp_db, "AAPL", "Nancy Pelosi", opened_at="2026-04-01")
        result = fetch_historical_context("AAPL", "Nancy Pelosi")
        assert len(result) == 1

    def test_respects_max_results(self, tmp_db):
        for i in range(5):
            _seed_trade(
                tmp_db, "AAPL", f"Politician {i}",
                opened_at=f"2026-04-0{i + 1}",
            )
        result = fetch_historical_context("AAPL", "Other", max_results=3)
        assert len(result) == 3

    def test_ticker_matches_prioritized_over_politician(self, tmp_db):
        # Ticker match
        _seed_trade(tmp_db, "AAPL", "Other Person", opened_at="2026-04-01")
        # Politician match
        _seed_trade(tmp_db, "MSFT", "Nancy Pelosi", opened_at="2026-04-02")
        result = fetch_historical_context("AAPL", "Nancy Pelosi", max_results=2)
        assert len(result) == 2
        # Ticker match should come first
        assert result[0].ticker == "AAPL"
        assert result[1].ticker == "MSFT"

    def test_returns_past_trade_context_models(self, tmp_db):
        _seed_trade(
            tmp_db, "AAPL", "Nancy Pelosi",
            action="BUY", confidence=0.85,
            entry_price=150.0, close_price=160.0, pnl=500.0,
            reasoning="Strong signal",
        )
        result = fetch_historical_context("AAPL", "Nancy Pelosi")
        assert len(result) == 1
        ctx = result[0]
        assert isinstance(ctx, PastTradeContext)
        assert ctx.action == "BUY"
        assert ctx.confidence == 0.85
        assert ctx.reasoning == "Strong signal"
        assert ctx.realized_pnl == 500.0
