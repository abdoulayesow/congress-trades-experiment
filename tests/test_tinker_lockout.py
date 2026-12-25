"""Tests for S9.2 Tinker Lockout and S9.3 Risk Rejection Logging."""

import json

import pytest

from core.config import CapTraderConfig, RiskConfig
from core.models import TinkerLockoutResult
from data.database import (
    get_daily_risk_rejections,
    get_rejection_summary,
    get_system_state,
    log_risk_rejection,
    set_system_state,
)
from strategy.drawdown import (
    _OVERRIDE_FILENAME,
    check_tinker_lockout,
    get_clean_config_data,
    save_clean_config,
)


# ---------------------------------------------------------------------------
# S9.3 — Risk rejection logging
# ---------------------------------------------------------------------------


class TestRiskRejectionLogging:
    def test_log_rejection(self, tmp_db):
        from tests.conftest import insert_signal
        sig_id = insert_signal()
        rid = log_risk_rejection(
            signal_id=sig_id,
            ticker="AAPL",
            rejection_reason="heat_rejected",
            rule_violated="heat_rejected",
            current_value="12.5%",
            limit_value="10.0%",
            details="Heat would be 12.5% (limit 10.0%)",
        )
        assert rid > 0

    def test_get_daily_rejections(self, tmp_db):
        from tests.conftest import insert_signal
        s1 = insert_signal(ticker="AAPL")
        s2 = insert_signal(ticker="MSFT", politician="Dan Crenshaw")
        log_risk_rejection(s1, "AAPL", "heat_rejected", "heat_rejected", "12.5%", "10%")
        log_risk_rejection(s2, "MSFT", "positions_full", "positions_full", "5/5", "5")
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        rows = get_daily_risk_rejections(today)
        assert len(rows) == 2

    def test_get_rejection_summary(self, tmp_db):
        from tests.conftest import insert_signal
        s1 = insert_signal(ticker="AAPL")
        s2 = insert_signal(ticker="MSFT", politician="Dan Crenshaw")
        s3 = insert_signal(ticker="GOOG", politician="Tommy Tuberville")
        log_risk_rejection(s1, "AAPL", "heat_rejected", "heat_rejected", "12%", "10%")
        log_risk_rejection(s2, "MSFT", "heat_rejected", "heat_rejected", "11%", "10%")
        log_risk_rejection(s3, "GOOG", "positions_full", "positions_full", "5/5", "5")
        from datetime import datetime, timezone
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        summary = get_rejection_summary(today)
        assert summary["heat_rejected"] == 2
        assert summary["positions_full"] == 1

    def test_empty_summary_for_no_rejections(self, tmp_db):
        summary = get_rejection_summary("2026-01-01")
        assert summary == {}


# ---------------------------------------------------------------------------
# S9.2 — Config hashing
# ---------------------------------------------------------------------------


class TestConfigHash:
    def test_same_config_same_hash(self):
        c1 = CapTraderConfig()
        c2 = CapTraderConfig()
        assert c1.strategy_config_hash() == c2.strategy_config_hash()

    def test_different_risk_different_hash(self):
        c1 = CapTraderConfig()
        c2 = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        assert c1.strategy_config_hash() != c2.strategy_config_hash()

    def test_schedule_change_same_hash(self):
        """Schedule is not strategy — should not affect hash."""
        from core.config import ScheduleConfig
        c1 = CapTraderConfig()
        c2 = CapTraderConfig(schedule=ScheduleConfig(scan_times=["09:00", "14:00"]))
        assert c1.strategy_config_hash() == c2.strategy_config_hash()

    def test_hash_is_deterministic(self):
        c = CapTraderConfig()
        assert c.strategy_config_hash() == c.strategy_config_hash()


# ---------------------------------------------------------------------------
# S9.2 — Tinker lockout logic
# ---------------------------------------------------------------------------


class TestTinkerLockout:
    def test_no_lockout_first_run(self, tmp_db):
        """First run: no clean config stored, should save and return unlocked."""
        config = CapTraderConfig()
        result = check_tinker_lockout(10000, config)
        assert not result.is_locked
        assert get_system_state("clean_config_hash") is not None

    def test_no_lockout_config_unchanged(self, tmp_db):
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")
        result = check_tinker_lockout(10000, config)
        assert not result.is_locked

    def test_no_lockout_config_changed_but_no_drawdown(self, tmp_db):
        """Config changed but equity at HWM — allow it."""
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        result = check_tinker_lockout(10000, modified)
        assert not result.is_locked

    def test_lockout_config_changed_during_drawdown(self, tmp_db):
        """Config changed while equity below HWM — lockout!"""
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        result = check_tinker_lockout(9000, modified)
        assert result.is_locked
        assert result.using_clean_config
        assert "drawdown" in result.reason.lower()

    def test_lockout_logged_to_system_events(self, tmp_db):
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        check_tinker_lockout(9000, modified)

        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM system_events WHERE event_type = 'tinker_lockout_active'"
            ).fetchone()
        assert row is not None

    def test_advisory_logs_once_not_once_per_cycle(self, tmp_db):
        """CH-034: the advisory is a standing condition, not a repeating event.

        It stays true until a new high-water mark re-blesses the config, so a
        row per cycle measures how long the condition has lasted rather than
        how often anything happened. In production that reached 92 rows —
        19.2% of every system_event — and the same repetition had already led
        a reviewer to misread the CH-022 evidence pack.
        """
        from data.database import get_db

        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")
        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))

        for _ in range(5):
            assert check_tinker_lockout(9000, modified).is_locked

        with get_db() as conn:
            rows = conn.execute(
                "SELECT COUNT(*) FROM system_events "
                "WHERE event_type = 'tinker_lockout_active'"
            ).fetchone()[0]
        assert rows == 1, f"expected 1 advisory row across 5 cycles, got {rows}"

    def test_advisory_clearing_is_recorded(self, tmp_db):
        """Both directions are recorded. Clearing is the risk-reducing move
        and is exactly as much of an audit event as activating."""
        from data.database import get_db

        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")
        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))

        check_tinker_lockout(9000, modified)          # active
        check_tinker_lockout(11000, modified)         # new HWM re-blesses

        with get_db() as conn:
            kinds = [r[0] for r in conn.execute(
                "SELECT event_type FROM system_events "
                "WHERE event_type LIKE 'tinker_lockout_%' ORDER BY id"
            )]
        assert kinds == ["tinker_lockout_active", "tinker_lockout_cleared"], kinds

    def test_quiet_startup_does_not_fabricate_a_transition(self, tmp_db):
        """A fresh DB must not record a `cleared` event for a condition that
        was never active — the same seeding rule `_log_execution_pause_
        transition` uses, for the same reason: an invented transition is an
        audit trail that lies."""
        from data.database import get_db

        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        check_tinker_lockout(9000, config)   # unchanged config — never active

        with get_db() as conn:
            rows = conn.execute(
                "SELECT COUNT(*) FROM system_events "
                "WHERE event_type LIKE 'tinker_lockout_%'"
            ).fetchone()[0]
        assert rows == 0, f"expected no rows on a quiet start, got {rows}"

    def test_override_file_bypasses_lockout(self, tmp_db, tmp_path, monkeypatch):
        """Override file with >100 chars allows config change during drawdown."""
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        # Create override file
        override_path = tmp_path / _OVERRIDE_FILENAME
        override_path.write_text("x" * 150, encoding="utf-8")
        monkeypatch.setattr(
            "strategy.drawdown._OVERRIDE_FILENAME",
            str(override_path),
        )

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        result = check_tinker_lockout(9000, modified)
        assert not result.is_locked
        assert result.override_active

    def test_override_file_too_short_does_not_bypass(self, tmp_db, tmp_path, monkeypatch):
        """Override file with <=100 chars does NOT bypass lockout."""
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        override_path = tmp_path / _OVERRIDE_FILENAME
        override_path.write_text("too short", encoding="utf-8")
        monkeypatch.setattr(
            "strategy.drawdown._OVERRIDE_FILENAME",
            str(override_path),
        )

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        result = check_tinker_lockout(9000, modified)
        assert result.is_locked

    def test_override_logged_to_events(self, tmp_db, tmp_path, monkeypatch):
        config = CapTraderConfig()
        save_clean_config(config)
        set_system_state("equity_hwm", "10000")

        override_path = tmp_path / _OVERRIDE_FILENAME
        override_path.write_text("x" * 150, encoding="utf-8")
        monkeypatch.setattr(
            "strategy.drawdown._OVERRIDE_FILENAME",
            str(override_path),
        )

        modified = CapTraderConfig(risk=RiskConfig(max_open_positions=10))
        check_tinker_lockout(9000, modified)

        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM system_events WHERE event_type = 'tinker_lockout_override'"
            ).fetchone()
        assert row is not None


# ---------------------------------------------------------------------------
# S9.2 — Clean config storage
# ---------------------------------------------------------------------------


class TestCleanConfigStorage:
    def test_save_and_retrieve(self, tmp_db):
        config = CapTraderConfig()
        save_clean_config(config)
        data = get_clean_config_data()
        assert data is not None
        assert "technical" in data
        assert "risk" in data
        assert "congress" in data
        assert "claude" in data

    def test_retrieve_when_empty(self, tmp_db):
        assert get_clean_config_data() is None
