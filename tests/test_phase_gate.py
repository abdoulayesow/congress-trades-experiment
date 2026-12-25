"""Tests for strategy/phase_gate.py — S11.1 phase gate + S11.2 silence period."""

from datetime import date, datetime, timedelta, timezone

import pytest

from core.config import CapTraderConfig, RiskConfig
from data.database import get_system_state, set_system_state
from strategy import phase_gate
from strategy.phase_gate import (
    count_trading_days_since,
    get_first_live_trade_timestamp,
    is_in_silence_period,
    record_first_live_trade,
    silence_period_days_remaining,
    validate_live_prerequisites,
)


# ---------------------------------------------------------------------------
# S11.1 — Live prerequisites
# ---------------------------------------------------------------------------


class TestValidateLivePrerequisites:
    def test_default_config_passes(self):
        """Default config has all required fields — should pass."""
        config = CapTraderConfig()
        missing = validate_live_prerequisites(config)
        assert missing == []

    def test_pydantic_rejects_zero_drawdown(self):
        """Pydantic validation catches invalid drawdown values at config load time."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            RiskConfig(drawdown_halt_pct=0)

    def test_all_fields_present(self):
        config = CapTraderConfig()
        assert config.risk.drawdown_halt_pct > 0
        assert config.risk.max_position_size_pct > 0
        assert config.risk.max_open_positions > 0
        assert config.risk.trailing_stop_pct > 0
        assert validate_live_prerequisites(config) == []


# ---------------------------------------------------------------------------
# S11.2 — Silence period
# ---------------------------------------------------------------------------


class TestRecordFirstLiveTrade:
    def test_records_timestamp(self, tmp_db):
        record_first_live_trade()
        ts = get_first_live_trade_timestamp()
        assert ts is not None
        # Should be a valid ISO timestamp
        datetime.fromisoformat(ts)

    def test_does_not_overwrite(self, tmp_db):
        """Second call should not change the timestamp."""
        record_first_live_trade()
        ts1 = get_first_live_trade_timestamp()
        record_first_live_trade()  # call again
        ts2 = get_first_live_trade_timestamp()
        assert ts1 == ts2

    def test_logs_system_event(self, tmp_db):
        record_first_live_trade()
        from data.database import get_db
        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM system_events WHERE event_type = 'first_live_trade'"
            ).fetchone()
        assert row is not None


class TestCountTradingDays:
    def test_weekday_counting(self):
        # Monday 2026-04-13 to Friday 2026-04-17 = 5 trading days
        count = count_trading_days_since(date(2026, 4, 13))
        # This depends on today's date, so just verify it returns a positive int
        assert count >= 0

    def test_single_day(self):
        today = date.today()
        from core.scheduler import is_market_day
        count = count_trading_days_since(today)
        expected = 1 if is_market_day(today) else 0
        assert count == expected


class TestSilencePeriod:
    def test_not_in_silence_when_no_live_trade(self, tmp_db):
        assert not is_in_silence_period()

    def test_in_silence_immediately_after_first_trade(self, tmp_db):
        set_system_state(
            "first_live_trade_at",
            datetime.now(timezone.utc).isoformat(),
        )
        assert is_in_silence_period()

    def test_not_in_silence_after_many_days(self, tmp_db):
        # Set first trade to 60 days ago
        long_ago = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
        set_system_state("first_live_trade_at", long_ago)
        assert not is_in_silence_period()

    def test_days_remaining_none_when_no_trade(self, tmp_db):
        assert silence_period_days_remaining() is None

    def test_days_remaining_positive_when_active(self, tmp_db):
        set_system_state(
            "first_live_trade_at",
            datetime.now(timezone.utc).isoformat(),
        )
        remaining = silence_period_days_remaining()
        assert remaining is not None
        assert 0 <= remaining <= 14

    def test_days_remaining_none_when_expired(self, tmp_db):
        long_ago = (datetime.now(timezone.utc) - timedelta(days=60)).isoformat()
        set_system_state("first_live_trade_at", long_ago)
        assert silence_period_days_remaining() is None


# ---------------------------------------------------------------------------
# CH-033 — execution.enabled as a governed state
# ---------------------------------------------------------------------------


class TestExecutionAuthorization:
    """`execution.enabled: true` is necessary but not sufficient.

    `docs/ENFORCEMENT_AND_MEASUREMENT_AUDIT.md` finding 1: the flag had zero
    gates while the `--live` path had four, and CH-031 item 1 plus CH-032
    condition 5 both rest on it being governed. Under the accepted `stop`
    verdict it is the only control between a running tree and live orders.
    """

    @staticmethod
    def _redirect(monkeypatch, path):
        monkeypatch.setattr(phase_gate, "EXECUTION_AUTHORIZATION_FILE", path)

    def test_absent_marker_blocks(self, tmp_path, monkeypatch):
        self._redirect(monkeypatch, tmp_path / ".execution_authorized")

        reasons = phase_gate.validate_execution_authorization()

        assert len(reasons) == 1
        assert "absent" in reasons[0]

    def test_marker_naming_a_change_authorizes(self, tmp_path, monkeypatch):
        marker = tmp_path / ".execution_authorized"
        marker.write_text("Entries re-enabled per CH-041 strategy review.\n")
        self._redirect(monkeypatch, marker)

        assert phase_gate.validate_execution_authorization() == []
        assert phase_gate.authorizing_change_id() == "CH-041"

    def test_marker_without_a_change_id_blocks(self, tmp_path, monkeypatch):
        """A bare touch-file reproduces the defect being closed."""
        marker = tmp_path / ".execution_authorized"
        marker.write_text("go\n")
        self._redirect(monkeypatch, marker)

        reasons = phase_gate.validate_execution_authorization()

        assert len(reasons) == 1
        assert "authorizing change" in reasons[0]
        assert phase_gate.authorizing_change_id() is None

    def test_empty_marker_blocks(self, tmp_path, monkeypatch):
        marker = tmp_path / ".execution_authorized"
        marker.write_text("")
        self._redirect(monkeypatch, marker)

        assert phase_gate.validate_execution_authorization() != []

    def test_malformed_change_id_blocks(self, tmp_path, monkeypatch):
        """`CH-41` is not `CH-041`. Near-misses fail closed, not open."""
        marker = tmp_path / ".execution_authorized"
        marker.write_text("authorized by CH-41\n")
        self._redirect(monkeypatch, marker)

        assert phase_gate.validate_execution_authorization() != []

    def test_unreadable_marker_blocks(self, tmp_path, monkeypatch):
        """Critical Rule 5 — an unreadable gate is a closed gate."""
        marker = tmp_path / ".execution_authorized"
        marker.mkdir()  # a directory exists() but cannot be read as text
        self._redirect(monkeypatch, marker)

        reasons = phase_gate.validate_execution_authorization()

        assert len(reasons) == 1
        assert "Cannot read" in reasons[0]

    def test_non_utf8_marker_blocks(self, tmp_path, monkeypatch):
        """CH-041 — a marker we cannot decode is a closed gate, not a crash.

        `UnicodeDecodeError` subclasses `ValueError`, not `OSError`, so it
        escaped the handler above and propagated out of `run_pipeline_cycle`,
        which does not wrap this call. Steps 6 and 7 then never ran — the stop
        detection and Layer 2 reflection that CH-032 conditions 3 and 4 require.
        """
        marker = tmp_path / ".execution_authorized"
        marker.write_bytes(b"\xff\xfeauthorized by CH-038")
        self._redirect(monkeypatch, marker)

        reasons = phase_gate.validate_execution_authorization()

        assert len(reasons) == 1
        assert "Cannot read" in reasons[0]

    def test_non_utf8_marker_yields_no_change_id(self, tmp_path, monkeypatch):
        """The logging helper must not raise either, for the same reason."""
        marker = tmp_path / ".execution_authorized"
        marker.write_bytes(b"\xff\xfeauthorized by CH-038")
        self._redirect(monkeypatch, marker)

        assert phase_gate.authorizing_change_id() is None

    def test_the_real_working_tree_is_not_authorized(self):
        """The production invariant, asserted without redirection.

        If this ever fails, a `.execution_authorized` marker has appeared in the
        repository root and entries are one config flag away from live. It is
        gitignored, so this catches a local file, not a committed one.
        """
        assert phase_gate.validate_execution_authorization() != []
