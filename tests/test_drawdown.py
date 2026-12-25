"""Tests for strategy/drawdown.py — S9.1 drawdown alerts and auto-halt."""

import pytest

from core.config import RiskConfig
from core.models import DrawdownLevel
from strategy.drawdown import (
    calculate_drawdown_pct,
    check_drawdown_level,
    clear_halt,
    get_halt_info,
    is_halted,
    set_halt,
    update_high_water_mark,
)
from data.database import get_system_state, set_system_state


# ---------------------------------------------------------------------------
# calculate_drawdown_pct
# ---------------------------------------------------------------------------


class TestCalculateDrawdownPct:
    def test_no_drawdown(self):
        assert calculate_drawdown_pct(10000, 10000) == 0.0

    def test_equity_above_hwm(self):
        assert calculate_drawdown_pct(11000, 10000) == 0.0

    def test_ten_percent_drawdown(self):
        assert calculate_drawdown_pct(9000, 10000) == pytest.approx(10.0)

    def test_twenty_percent_drawdown(self):
        assert calculate_drawdown_pct(8000, 10000) == pytest.approx(20.0)

    def test_fifty_percent_drawdown(self):
        assert calculate_drawdown_pct(5000, 10000) == pytest.approx(50.0)

    def test_zero_hwm_returns_zero(self):
        assert calculate_drawdown_pct(5000, 0) == 0.0

    def test_negative_hwm_returns_zero(self):
        assert calculate_drawdown_pct(5000, -100) == 0.0

    def test_small_drawdown_precision(self):
        result = calculate_drawdown_pct(9950, 10000)
        assert result == pytest.approx(0.5)


# ---------------------------------------------------------------------------
# update_high_water_mark
# ---------------------------------------------------------------------------


class TestUpdateHighWaterMark:
    def test_sets_initial_hwm(self, tmp_db):
        hwm = update_high_water_mark(10000)
        assert hwm == 10000
        assert get_system_state("equity_hwm") == "10000"

    def test_increases_hwm(self, tmp_db):
        update_high_water_mark(10000)
        hwm = update_high_water_mark(11000)
        assert hwm == 11000

    def test_hwm_never_decreases(self, tmp_db):
        update_high_water_mark(10000)
        hwm = update_high_water_mark(8000)
        assert hwm == 10000

    def test_hwm_stays_at_exact_match(self, tmp_db):
        update_high_water_mark(10000)
        hwm = update_high_water_mark(10000)
        assert hwm == 10000


# ---------------------------------------------------------------------------
# Halt state management
# ---------------------------------------------------------------------------


class TestHaltState:
    def test_not_halted_by_default(self, tmp_db):
        assert not is_halted()

    def test_set_halt(self, tmp_db):
        set_halt("Test drawdown exceeded")
        assert is_halted()

    def test_halt_info(self, tmp_db):
        set_halt("Test reason")
        info = get_halt_info()
        assert info["reason"] == "Test reason"
        assert info["timestamp"]  # non-empty

    def test_clear_halt(self, tmp_db):
        set_halt("Test")
        clear_halt()
        assert not is_halted()

    def test_halt_info_empty_when_not_halted(self, tmp_db):
        assert get_halt_info() == {}

    def test_set_halt_logs_event(self, tmp_db):
        """Halt activation should be logged as a system event."""
        set_halt("Test")
        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM system_events WHERE event_type = 'drawdown_halt'"
            ).fetchone()
        assert row is not None

    def test_clear_halt_logs_event(self, tmp_db):
        set_halt("Test")
        clear_halt()
        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM system_events WHERE event_type = 'halt_cleared'"
            ).fetchone()
        assert row is not None


# ---------------------------------------------------------------------------
# check_drawdown_level — integration
# ---------------------------------------------------------------------------


def _default_risk_config(**overrides) -> RiskConfig:
    defaults = {
        "drawdown_warning_pct": 10.0,
        "drawdown_critical_pct": 15.0,
        "drawdown_halt_pct": 20.0,
    }
    defaults.update(overrides)
    return RiskConfig(**defaults)


class TestCheckDrawdownLevel:
    def test_ok_level_no_drawdown(self, tmp_db):
        status = check_drawdown_level(10000, _default_risk_config())
        assert status.level == DrawdownLevel.OK
        assert status.drawdown_pct == 0.0
        assert not status.is_halted

    def test_ok_after_small_decline(self, tmp_db):
        """5% drawdown — below warning threshold."""
        set_system_state("equity_hwm", "10000")
        status = check_drawdown_level(9500, _default_risk_config())
        assert status.level == DrawdownLevel.OK

    def test_warning_at_threshold(self, tmp_db):
        set_system_state("equity_hwm", "10000")
        status = check_drawdown_level(9000, _default_risk_config())
        assert status.level == DrawdownLevel.WARNING
        assert status.drawdown_pct == pytest.approx(10.0)
        assert not status.is_halted

    def test_critical_at_threshold(self, tmp_db):
        set_system_state("equity_hwm", "10000")
        status = check_drawdown_level(8500, _default_risk_config())
        assert status.level == DrawdownLevel.CRITICAL
        assert not status.is_halted

    def test_halt_at_threshold(self, tmp_db):
        set_system_state("equity_hwm", "10000")
        status = check_drawdown_level(8000, _default_risk_config())
        assert status.level == DrawdownLevel.HALT
        assert status.is_halted

    def test_halt_persists_after_recovery_above_critical(self, tmp_db):
        """Once halted, recovering to 15% drawdown doesn't clear halt."""
        set_system_state("equity_hwm", "10000")
        check_drawdown_level(8000, _default_risk_config())  # triggers halt
        status = check_drawdown_level(8600, _default_risk_config())
        assert status.is_halted  # halt persists until manually cleared

    def test_halt_cleared_manually(self, tmp_db):
        set_system_state("equity_hwm", "10000")
        check_drawdown_level(8000, _default_risk_config())
        clear_halt()
        # Now equity recovers
        status = check_drawdown_level(9500, _default_risk_config())
        assert not status.is_halted

    def test_hwm_updates_with_new_high(self, tmp_db):
        status = check_drawdown_level(10000, _default_risk_config())
        assert status.high_water_mark == 10000
        status = check_drawdown_level(11000, _default_risk_config())
        assert status.high_water_mark == 11000

    def test_custom_thresholds(self, tmp_db):
        """Custom config with tighter thresholds."""
        config = _default_risk_config(
            drawdown_warning_pct=5.0,
            drawdown_critical_pct=8.0,
            drawdown_halt_pct=12.0,
        )
        set_system_state("equity_hwm", "10000")
        status = check_drawdown_level(9400, config)
        assert status.level == DrawdownLevel.WARNING

        status = check_drawdown_level(9100, config)
        assert status.level == DrawdownLevel.CRITICAL

        status = check_drawdown_level(8700, config)
        assert status.level == DrawdownLevel.HALT


# ---------------------------------------------------------------------------
# Pipeline halt gate (integration smoke test)
# ---------------------------------------------------------------------------


class TestPipelineHaltGate:
    def test_halted_pipeline_skips_trading(self, tmp_db, monkeypatch):
        """When halted, run_pipeline_cycle should skip Steps 1-5."""
        from core.config import CapTraderConfig

        config = CapTraderConfig()

        # Simulate halt
        set_halt("Test halt")

        # Mock all external calls that Steps 6-7 would make
        monkeypatch.setattr(
            "execution.position_tracker.check_stop_orders",
            lambda paper: [],
        )
        monkeypatch.setattr(
            "execution.position_tracker.process_closed_positions",
            lambda filled: [],
        )

        # Mock the equity call for Step 0
        monkeypatch.setattr(
            "execution.broker.get_account_equity",
            lambda paper: 8000.0,
        )

        # Set a HWM so drawdown check works
        set_system_state("equity_hwm", "10000")

        from core.pipeline import run_pipeline_cycle
        result = run_pipeline_cycle(config, paper=True)

        # Should complete without executing any trades
        assert result.trades_executed == 0
        assert result.signals_processed == 0
