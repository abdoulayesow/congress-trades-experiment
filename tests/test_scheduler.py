"""Tests for core/scheduler.py — market day detection and scheduler creation."""

from datetime import date

import pytest

from unittest.mock import patch

from core.scheduler import is_market_day, create_scheduler, _weekly_reflection_job
from core.config import CapTraderConfig


class TestIsMarketDay:
    def test_weekday_is_market_day(self):
        # 2026-04-14 is a Tuesday
        assert is_market_day(date(2026, 4, 14)) is True

    def test_saturday_is_not_market_day(self):
        assert is_market_day(date(2026, 4, 11)) is False

    def test_sunday_is_not_market_day(self):
        assert is_market_day(date(2026, 4, 12)) is False

    def test_nyse_holiday_is_not_market_day(self):
        # 2026-12-25 is Christmas (Friday)
        assert is_market_day(date(2026, 12, 25)) is False

    def test_mlk_day_2026(self):
        assert is_market_day(date(2026, 1, 19)) is False

    def test_day_after_holiday_is_market_day(self):
        # 2026-01-20 is Tuesday after MLK Day
        assert is_market_day(date(2026, 1, 20)) is True

    def test_friday_not_holiday(self):
        assert is_market_day(date(2026, 4, 10)) is True


class TestCreateScheduler:
    def test_creates_scheduler_with_jobs(self):
        config = CapTraderConfig()
        scheduler = create_scheduler(config, paper=True)

        jobs = scheduler.get_jobs()
        assert len(jobs) == 3  # 2 pipeline scans (09:35, 13:00 — CH-014) + weekly reflection
        job_ids = {j.id for j in jobs}
        assert "pipeline_09:35" in job_ids
        assert "pipeline_13:00" in job_ids
        assert "weekly_reflection" in job_ids

    def test_scheduler_respects_custom_scan_times(self):
        config = CapTraderConfig()
        config.schedule.scan_times = ["09:30", "12:00", "15:30"]
        scheduler = create_scheduler(config, paper=True)

        jobs = scheduler.get_jobs()
        assert len(jobs) == 4  # 3 pipeline scans + 1 weekly reflection

    def test_default_scan_times_inside_regular_session(self):
        """CH-014 regression guard.

        Regular US equity session is 09:30 ET open through 16:00 ET close.
        Scan times before 09:30 ET land orders in Alpaca's pre-market queue,
        where they sit past our 60s fill poll and stamp `trades.status='failed'`
        with no trailing stop (the 2026-05-19 MRVL Day-6 failure mode).
        """
        config = CapTraderConfig()
        session_open_minutes = 9 * 60 + 30
        session_close_minutes = 16 * 60
        for t in config.schedule.scan_times:
            h, m = int(t[:2]), int(t[3:])
            minutes = h * 60 + m
            assert session_open_minutes <= minutes < session_close_minutes, (
                f"default scan_time '{t}' is outside regular session "
                f"[09:30, 16:00) ET — CH-014 regression"
            )


class TestWeeklyReflectionGate:
    """CH-040: Layer 3 must not call Claude for a closed program."""

    @staticmethod
    def _config(*, enabled: bool) -> CapTraderConfig:
        config = CapTraderConfig()
        config.execution.enabled = enabled
        return config

    def test_blocked_entries_skip_the_weekly_claude_call(self):
        """Six of these ran between the 2026-09-02 closure and 2026-10-11,
        reporting funnel attrition on a funnel that cannot lead anywhere.

        Neuter: delete the `if not config.execution.enabled: return` branch in
        _weekly_reflection_job().  -> this test goes red.
        """
        with patch("ai.weekly_reflection.generate_weekly_reflection") as gen, \
             patch("ai.weekly_reflection.reset_weekly_cost") as reset:
            _weekly_reflection_job(self._config(enabled=False))

        gen.assert_not_called()
        # The weekly accounting stays continuous either way.
        reset.assert_called_once()

    def test_enabled_entries_still_run_the_weekly_reflection(self):
        """The other direction: this is a pause, not a removal."""
        with patch("ai.weekly_reflection.generate_weekly_reflection") as gen, \
             patch("ai.weekly_reflection.reset_weekly_cost"), \
             patch("strategy.phase_gate.validate_execution_authorization",
                   return_value=[]):
            gen.return_value = None
            _weekly_reflection_job(self._config(enabled=True))

        gen.assert_called_once()

    def test_unauthorized_entries_skip_the_weekly_claude_call(self):
        """CH-041 — the flag alone was never the entry condition.

        `core/pipeline.py:378` gates entries on `execution.enabled` AND on
        `validate_execution_authorization()`. Layer 3 checked only the flag, so
        `enabled: true` with no `.execution_authorized` marker blocked entries
        correctly and still paid for the reflection.

        Neuter: delete the `if unauthorized: return` branch in
        `_weekly_reflection_job()`.  -> this test goes red.
        """
        with patch("ai.weekly_reflection.generate_weekly_reflection") as gen, \
             patch("ai.weekly_reflection.reset_weekly_cost") as reset, \
             patch("strategy.phase_gate.validate_execution_authorization",
                   return_value=[".execution_authorized is absent"]):
            _weekly_reflection_job(self._config(enabled=True))

        gen.assert_not_called()
        # The weekly accounting stays continuous on every path.
        reset.assert_called_once()
