"""Tests for ai/post_trade_reflection.py — Reflection Layer 2 (S8.2)."""

import pytest

from ai.post_trade_reflection import (
    generate_post_trade_reflection,
    _build_price_action,
    _build_thesis,
    _calculate_time_held,
    _build_post_mortem,
)
from core.config import ClaudeConfig
from core.models import TradeRecord, TradeStatus
from data.database import (
    create_trade,
    get_trade_with_context,
    log_claude_call,
    update_trade_close,
    update_trade_fill,
)
from tests.conftest import insert_signal


def _make_trade(**overrides) -> TradeRecord:
    defaults = dict(
        trade_id=1,
        signal_id=1,
        ticker="AAPL",
        quantity=100,
        entry_price=150.0,
        fill_price=150.25,
        trailing_stop_pct=15.0,
        stop_price=127.50,
        status=TradeStatus.CLOSED,
        close_price=130.0,
        realized_pnl=-2025.0,
        opened_at="2026-04-14T09:30:00+00:00",
        closed_at="2026-04-21T14:00:00+00:00",
    )
    defaults.update(overrides)
    return TradeRecord(**defaults)


class TestBuildPriceAction:
    def test_loss(self):
        trade = _make_trade(fill_price=150.0, close_price=130.0)
        result = _build_price_action(trade)
        assert "fell" in result
        assert "150.00" in result
        assert "130.00" in result

    def test_gain(self):
        trade = _make_trade(fill_price=150.0, close_price=170.0)
        result = _build_price_action(trade)
        assert "rose" in result

    def test_no_exit_price(self):
        trade = _make_trade(close_price=None)
        result = _build_price_action(trade)
        assert "not recorded" in result


class TestCalculateTimeHeld:
    def test_normal_duration(self):
        days = _calculate_time_held(
            "2026-04-14T09:30:00+00:00",
            "2026-04-21T14:00:00+00:00",
        )
        assert days == 7

    def test_same_day(self):
        days = _calculate_time_held(
            "2026-04-14T09:30:00",
            "2026-04-14T15:00:00",
        )
        assert days == 0

    def test_missing_dates(self):
        assert _calculate_time_held(None, None) == 0
        assert _calculate_time_held("2026-04-14", None) == 0


class TestBuildPostMortem:
    def test_profitable(self):
        trade = _make_trade(realized_pnl=1500.0, close_price=165.0)
        context = {"claude_risk_notes": "Low risk"}
        result = _build_post_mortem(trade, context, 7)
        assert "profitable" in result
        assert "1500.00" in result

    def test_loss(self):
        trade = _make_trade(realized_pnl=-2000.0, close_price=130.0)
        context = {}
        result = _build_post_mortem(trade, context, 5)
        assert "stopped out" in result
        assert "2000.00" in result

    def test_breakeven(self):
        trade = _make_trade(realized_pnl=0.0, close_price=150.0)
        context = {}
        result = _build_post_mortem(trade, context, 3)
        assert "breakeven" in result


class TestGeneratePostTradeReflection:
    def test_full_reflection_stored_to_db(self, tmp_db):
        sig_id = insert_signal(ticker="AAPL", politician="Nancy Pelosi")
        log_id = log_claude_call(
            signal_id=sig_id,
            prompt_version="v1",
            prompt_text="test",
            response_raw="test",
            decision=None,
            model="test",
            tokens_in=0,
            tokens_out=0,
            latency_ms=0,
        )
        trade_id = create_trade(sig_id, log_id, "AAPL", 100, 150.0, 15.0, 127.50, "v1")
        update_trade_fill(trade_id, 150.25, "order-1", "2026-04-14T09:30:00+00:00")
        update_trade_close(trade_id, 130.0, -2025.0, "2026-04-21T14:00:00+00:00")

        trade = _make_trade(trade_id=trade_id, signal_id=sig_id, claude_log_id=log_id)
        config = ClaudeConfig()

        reflection = generate_post_trade_reflection(trade, config)

        assert reflection is not None
        assert reflection.ticker == "AAPL"
        assert reflection.pnl == -2025.0
        assert reflection.time_held_days == 7

        # Verify stored in DB
        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM reflections WHERE trade_id = ?", (trade_id,)
            ).fetchone()
            assert row is not None
            assert "AAPL" in row["content"]

    def test_returns_none_without_trade_id(self, tmp_db):
        trade = _make_trade(trade_id=None)
        config = ClaudeConfig()
        result = generate_post_trade_reflection(trade, config)
        assert result is None

    def test_returns_none_when_context_missing(self, tmp_db):
        trade = _make_trade(trade_id=99999)
        config = ClaudeConfig()
        result = generate_post_trade_reflection(trade, config)
        assert result is None
