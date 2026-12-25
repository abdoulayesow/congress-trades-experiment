"""Sprint 3 integration tests — full pipeline and architectural audit."""

import inspect
import ast
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from core.config import CapTraderConfig
from core.models import (
    ClaudeDecision,
    ClaudeEvaluation,
    CongressSignal,
    OrderResult,
    PoliticianRecord,
    RiskVerdict,
    SignalFilterSummary,
    TechnicalSnapshot,
    TradeAction,
    TradeStatus,
)
from core.pipeline import run_pipeline_cycle
from data.database import (
    create_trade,
    get_open_trades,
    get_trade_by_id,
    get_trade_with_context,
    update_trade_close,
    update_trade_fill,
    update_trade_stop,
)
from tests.conftest import insert_signal


# -----------------------------------------------------------------------
# Integration: full pipeline flow with mocked APIs
# -----------------------------------------------------------------------


class TestFullPipelineFlow:
    """End-to-end pipeline test: signal -> screen -> technical -> Claude ->
    risk -> execute -> stop detection -> reflection."""

    @pytest.fixture(autouse=True)
    def _stub_step_zero_five(self):
        """Step 0.5 talks to the broker; stub it clean for every test here.

        Left unpatched it fails closed and halts the cycle, which is correct
        behaviour but not what these tests are exercising. Coverage of the
        invariant itself lives in tests/test_pipeline.py.
        """
        with (
            patch(
                "execution.position_tracker.detect_unprotected_positions",
                return_value=[],
            ),
            patch(
                "execution.position_tracker.reconcile_unconfirmed_orders",
                return_value=[],
            ),
        ):
            yield

    @patch("data.congress.fetch_congress_signals")
    @patch("data.congress.store_signals")
    @patch("strategy.screener.filter_signals")
    @patch("strategy.screener.apply_convergence_gate")
    @patch("strategy.screener.label_convergence")
    @patch("strategy.screener.get_politician_record")
    @patch("data.market.fetch_historical_bars")
    @patch("strategy.technical.run_all_filters")
    @patch("ai.claude_engine.evaluate_signal")
    @patch("strategy.risk_manager.evaluate_trade")
    @patch("execution.position_tracker.sync_positions_from_alpaca")
    @patch("execution.broker.get_account_equity")
    @patch("execution.broker.execute_trade")
    @patch("execution.position_tracker.check_stop_orders")
    @patch("execution.position_tracker.process_closed_positions")
    def test_signal_to_execution(
        self, mock_proc, mock_stops, mock_exec, mock_equity,
        mock_sync, mock_risk, mock_claude, mock_tech, mock_bars,
        mock_pol, mock_conv, mock_gate, mock_filter, mock_store, mock_fetch,
        tmp_db, execution_authorized,
    ):
        mock_gate.side_effect = lambda signals, **kw: signals
        # Setup: one signal flows all the way through
        signal = CongressSignal(
            ticker="AAPL",
            politician_name="Nancy Pelosi",
            transaction_type="Purchase",
            amount_range="$1,000,001 - $5,000,000",
            signal_id=None,
        )
        # Store gives it an ID
        stored_signal = signal.model_copy()
        stored_signal.signal_id = insert_signal(ticker="AAPL", politician="Nancy Pelosi")

        mock_fetch.return_value = [signal]
        mock_store.return_value = [stored_signal]
        mock_filter.return_value = [stored_signal]
        mock_conv.return_value = [stored_signal]
        mock_pol.return_value = PoliticianRecord(name="Nancy Pelosi")
        import pandas as pd
        mock_bars.return_value = pd.DataFrame({"close": [150.0]})  # Non-empty DataFrame

        tech_snapshot = TechnicalSnapshot(
            ticker="AAPL", current_price=150.0,
            sma_50=145.0, sma_10=148.0, sma_30=146.0,
            rsi_14=50.0, volume_ratio=1.5, atr_14=3.0,
        )
        summary = SignalFilterSummary(
            signal=stored_signal,
            technical=tech_snapshot,
            filters=[],
            all_passed=True,
            politician=PoliticianRecord(name="Nancy Pelosi"),
        )
        mock_tech.return_value = summary

        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.85,
            reasoning="Strong congress signal",
            risk_notes="Low risk",
            suggested_stop_pct=15.0,
        )
        # Real claude_logs row — trades.claude_log_id is a foreign key, so a
        # synthetic id would fail the constraint rather than prove the wiring.
        import data.database as db
        claude_log_id = db.log_claude_call(
            signal_id=stored_signal.signal_id,
            prompt_version="v3",
            prompt_text="test prompt",
            response_raw='{"action":"BUY"}',
            decision=decision,
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=500,
        )
        mock_claude.return_value = ClaudeEvaluation(
            decision=decision, claude_log_id=claude_log_id,
        )

        mock_sync.return_value = []
        mock_equity.return_value = 100000.0

        verdict = RiskVerdict(
            approved=True,
            shares=100,
            stop_price=127.50,
            position_value=15000.0,
            risk_amount=2250.0,
        )
        mock_risk.return_value = verdict

        buy_result = OrderResult(
            success=True, order_id="buy-123",
            fill_price=150.25, filled_qty=100,
        )
        stop_result = OrderResult(success=True, order_id="stop-456")
        mock_exec.return_value = (buy_result, stop_result)

        mock_stops.return_value = []
        mock_proc.return_value = []

        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        assert result.signals_processed == 1
        assert result.trades_executed == 1
        assert result.status == "completed"

        # Critical Rule 3: the decision→trade link must be persisted, not NULL.
        # This is the end-to-end assertion whose absence let claude_log_id stay
        # hardcoded to None from 2026-04-14 until the 2026-08-01 strategy review.
        with db.get_db() as conn:
            row = conn.execute(
                "SELECT claude_log_id FROM trades ORDER BY id DESC LIMIT 1",
            ).fetchone()
        assert row["claude_log_id"] == claude_log_id

    @patch("data.congress.fetch_congress_signals")
    @patch("data.congress.store_signals")
    @patch("strategy.screener.filter_signals")
    @patch("strategy.screener.apply_convergence_gate")
    @patch("strategy.screener.label_convergence")
    @patch("strategy.screener.get_politician_record")
    @patch("data.market.fetch_historical_bars")
    @patch("strategy.technical.run_all_filters")
    @patch("ai.claude_engine.evaluate_signal")
    @patch("strategy.risk_manager.evaluate_trade")
    @patch("execution.position_tracker.sync_positions_from_alpaca")
    @patch("execution.broker.get_account_equity")
    @patch("execution.broker.execute_trade")
    @patch("execution.position_tracker.check_stop_orders")
    @patch("execution.position_tracker.process_closed_positions")
    def test_pipeline_fail_safe_all_steps_run(
        self, mock_proc, mock_stops, mock_exec, mock_equity,
        mock_sync, mock_risk, mock_claude, mock_tech, mock_bars,
        mock_pol, mock_conv, mock_gate, mock_filter, mock_store, mock_fetch,
        tmp_db,
    ):
        """If early steps fail, later steps still execute."""
        mock_fetch.side_effect = Exception("Quiver down")
        mock_equity.return_value = 10000.0  # Step 0 drawdown check needs a real number
        mock_stops.return_value = []
        mock_proc.return_value = []

        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        # Pipeline completed despite step 1 failure
        assert any("congress_fetch" in e for e in result.errors)
        # Step 6 still ran (stop check)
        mock_stops.assert_called_once()


# -----------------------------------------------------------------------
# S8.1 audit: full trade context is populated
# -----------------------------------------------------------------------


class TestTradeAuditTrail:
    """Verify every trade has a complete decision chain (S8.1)."""

    def test_complete_trade_record(self, tmp_db):
        sig_id = insert_signal(ticker="AAPL", politician="Nancy Pelosi")
        from data.database import log_claude_call
        log_id = log_claude_call(
            signal_id=sig_id, prompt_version="v1", prompt_text="test",
            response_raw='{"action":"BUY"}', decision=None,
            model="claude-opus-4-7", tokens_in=100, tokens_out=50, latency_ms=500,
        )
        trade_id = create_trade(
            sig_id, log_id, "AAPL", 100, 150.0, 15.0, 127.50, "v1",
        )
        update_trade_fill(trade_id, 150.25, "order-123", "2026-04-14T09:30:00")
        update_trade_stop(trade_id, "stop-456")
        update_trade_close(trade_id, 165.0, 1475.0, "2026-04-21T14:00:00")

        ctx = get_trade_with_context(trade_id)

        # S8.1 required fields — no NULLs for required fields
        assert ctx["ticker"] == "AAPL"
        assert ctx["quantity"] == 100
        assert ctx["entry_price"] == 150.0
        assert ctx["fill_price"] == 150.25
        assert ctx["trailing_stop_pct"] == 15.0
        assert ctx["stop_price"] == 127.50
        assert ctx["status"] == "closed"
        assert ctx["alpaca_order_id"] == "order-123"
        assert ctx["alpaca_stop_order_id"] == "stop-456"
        assert ctx["opened_at"] is not None
        assert ctx["closed_at"] is not None
        assert ctx["close_price"] == 165.0
        assert ctx["realized_pnl"] == 1475.0
        # Signal context
        assert ctx["politician_name"] == "Nancy Pelosi"
        # Claude context
        assert ctx["claude_prompt_version"] == "v1"


# -----------------------------------------------------------------------
# Architectural audit — no VIP bypass, no Claude in execution
# -----------------------------------------------------------------------


class TestArchitecturalAudit:
    """Reviewer audit: execution modules follow critical rules."""

    def test_no_claude_imports_in_broker(self):
        """broker.py must not import from ai/ or anthropic."""
        source = Path("execution/broker.py").read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                names = [alias.name for alias in node.names]
                for name in [module] + names:
                    assert "claude" not in name.lower(), f"broker.py imports '{name}'"
                    assert "anthropic" not in name.lower(), f"broker.py imports '{name}'"
                    assert "ai." not in name, f"broker.py imports '{name}'"

    def test_no_claude_imports_in_position_tracker(self):
        """position_tracker.py must not import from ai/ or anthropic."""
        source = Path("execution/position_tracker.py").read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                module = getattr(node, "module", "") or ""
                names = [alias.name for alias in node.names]
                for name in [module] + names:
                    assert "claude" not in name.lower(), f"position_tracker.py imports '{name}'"
                    assert "anthropic" not in name.lower(), f"position_tracker.py imports '{name}'"
                    assert "ai." not in name, f"position_tracker.py imports '{name}'"

    def test_no_bypass_params_in_broker(self):
        """broker.py functions must not accept skip/override/bypass params."""
        import execution.broker as broker
        forbidden = {"skip", "override", "bypass", "force", "vip"}

        for name, func in inspect.getmembers(broker, inspect.isfunction):
            if name.startswith("_"):
                continue
            params = set(inspect.signature(func).parameters.keys())
            violations = params & forbidden
            assert not violations, f"broker.{name}() has forbidden params: {violations}"

    def test_no_bypass_params_in_position_tracker(self):
        """position_tracker.py functions must not accept bypass params."""
        import execution.position_tracker as pt
        forbidden = {"skip", "override", "bypass", "force", "vip"}

        for name, func in inspect.getmembers(pt, inspect.isfunction):
            if name.startswith("_"):
                continue
            params = set(inspect.signature(func).parameters.keys())
            violations = params & forbidden
            assert not violations, f"position_tracker.{name}() has forbidden params: {violations}"

    def test_paper_mode_is_default_in_broker(self):
        """All broker functions with 'paper' param must default to True."""
        import execution.broker as broker

        for name, func in inspect.getmembers(broker, inspect.isfunction):
            if name.startswith("_"):
                continue
            sig = inspect.signature(func)
            if "paper" in sig.parameters:
                default = sig.parameters["paper"].default
                assert default is True, (
                    f"broker.{name}() paper param defaults to {default}, must be True"
                )

    def test_paper_mode_is_default_in_position_tracker(self):
        """All position_tracker functions with 'paper' param must default to True."""
        import execution.position_tracker as pt

        for name, func in inspect.getmembers(pt, inspect.isfunction):
            if name.startswith("_"):
                continue
            sig = inspect.signature(func)
            if "paper" in sig.parameters:
                default = sig.parameters["paper"].default
                assert default is True, (
                    f"position_tracker.{name}() paper param defaults to {default}, must be True"
                )
