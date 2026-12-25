"""Sprint 2 integration test — full flow from SignalFilterSummary to RiskVerdict."""

from unittest.mock import patch

import pytest

from ai.claude_engine import evaluate_signal
from core.config import ClaudeConfig, RiskConfig
from core.models import (
    ClaudeDecision,
    CongressSignal,
    FilterResult,
    PoliticianRecord,
    RiskRejection,
    SignalFilterSummary,
    TechnicalSnapshot,
    TradeAction,
)
from strategy.risk_manager import evaluate_trade


@pytest.fixture
def claude_config():
    return ClaudeConfig(
        model="claude-opus-4-7",
        decision_prompt_version="v1",
        confidence_threshold=0.7,
        api_timeout_seconds=30,
        max_retries=3,
    )


@pytest.fixture
def risk_config():
    return RiskConfig(
        max_risk_per_trade_pct=2.0,
        max_open_positions=5,
        max_portfolio_heat_pct=10.0,
        max_position_size_pct=20.0,
        max_trades_per_week=3,
        trailing_stop_pct=15.0,
    )


def _make_summary(signal_id: int) -> SignalFilterSummary:
    return SignalFilterSummary(
        signal=CongressSignal(
            ticker="AAPL",
            politician_name="Nancy Pelosi",
            party="D",
            state="CA",
            transaction_type="Purchase",
            amount_range="$50,001 - $100,000",
            transaction_date="2026-04-01",
            disclosure_date="2026-04-05",
            convergence_count=2,
            signal_id=signal_id,
        ),
        technical=TechnicalSnapshot(
            ticker="AAPL",
            current_price=175.50,
            sma_50=165.00,
            sma_10=172.00,
            sma_30=168.00,
            rsi_14=52.3,
            volume_ratio=1.25,
            atr_14=3.50,
        ),
        filters=[
            FilterResult(signal_id=signal_id, filter_name="trend", passed=True),
            FilterResult(signal_id=signal_id, filter_name="rsi", passed=True),
            FilterResult(signal_id=signal_id, filter_name="volume", passed=True),
        ],
        all_passed=True,
        politician=PoliticianRecord(
            name="Nancy Pelosi",
            party="D",
            state="CA",
            total_trades_tracked=10,
            profitable_trades=7,
            win_rate=70.0,
        ),
    )


class TestFullPipeline:
    """End-to-end: SignalFilterSummary -> Claude BUY -> risk check -> verdict."""

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_buy_signal_approved(self, mock_history, mock_call,
                                  tmp_db, claude_config, risk_config):
        """Happy path: Claude says BUY with high confidence, risk approves."""
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.85,
            reasoning="Strong congressional signal with bullish technicals.",
            risk_notes="Monitor RSI for overbought conditions.",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata(
            response_raw='{"action":"BUY","confidence":0.85}',
            model="test-model", tokens_in=200, tokens_out=100, latency_ms=800,
        ))

        signal_id = insert_signal()
        summary = _make_summary(signal_id)

        # Step 1: Claude evaluation
        claude_result = evaluate_signal(summary, claude_config)
        assert claude_result is not None
        assert claude_result.decision.action == TradeAction.BUY

        # Step 2: Risk evaluation
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=175.50,
            stop_pct=claude_result.decision.suggested_stop_pct,
            current_positions=2,
            current_heat_pct=4.0,
            trades_this_week=1,
            config=risk_config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is True
        assert verdict.shares > 0
        assert verdict.stop_price == pytest.approx(175.50 * 0.85)

        # Verify claude_logs was populated
        import data.database as db
        with db.get_db() as conn:
            log = conn.execute("SELECT * FROM claude_logs").fetchone()
            assert log is not None
            assert log["action"] == "BUY"
            assert log["confidence"] == 0.85
            assert log["signal_id"] == signal_id

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_claude_skip_prevents_risk_check(self, mock_history, mock_call,
                                              tmp_db, claude_config, risk_config):
        """Claude says SKIP — risk check is never reached."""
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.SKIP,
            confidence=0.9,
            reasoning="Weak technical setup.",
            risk_notes="RSI overbought.",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata())

        signal_id = insert_signal()
        summary = _make_summary(signal_id)
        claude_result = evaluate_signal(summary, claude_config)

        # Claude returned SKIP, so evaluate_signal returns None
        assert claude_result is None

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_buy_signal_risk_rejected(self, mock_history, mock_call,
                                       tmp_db, claude_config, risk_config):
        """Claude says BUY but risk engine rejects (positions full)."""
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.9,
            reasoning="Very strong signal.",
            risk_notes="Low risk.",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata())

        signal_id = insert_signal()
        summary = _make_summary(signal_id)
        claude_result = evaluate_signal(summary, claude_config)
        assert claude_result is not None

        # Risk rejects: positions full
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=175.50,
            stop_pct=claude_result.decision.suggested_stop_pct,
            current_positions=5,  # At limit
            current_heat_pct=0.0,
            trades_this_week=0,
            config=risk_config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.POSITIONS_FULL
