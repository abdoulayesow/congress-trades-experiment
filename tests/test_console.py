"""Tests for monitoring/console.py — rich console output (S7.2, S8.3)."""

from io import StringIO
from pathlib import Path

import pytest
from rich.console import Console

from core.config import CapTraderConfig
from core.models import DailySummary, DrawdownLevel, DrawdownStatus, PositionSnapshot
from monitoring.console import (
    alert_buy,
    alert_error,
    alert_stop_triggered,
    is_last_scan_of_day,
    print_daily_summary,
    render_startup_banner,
)


class TestAlertBuy:
    def test_does_not_crash(self, capsys):
        alert_buy("AAPL", 100, 150.25, 127.50, 0.85, "Strong congress signal")
        captured = capsys.readouterr()
        assert "AAPL" in captured.out
        assert "BUY EXECUTED" in captured.out


class TestAlertStopTriggered:
    def test_does_not_crash(self, capsys):
        alert_stop_triggered("AAPL", 150.0, 130.0, -2000.0, "7 days")
        captured = capsys.readouterr()
        assert "AAPL" in captured.out
        assert "STOP TRIGGERED" in captured.out

    def test_profitable_stop(self, capsys):
        alert_stop_triggered("NVDA", 800.0, 950.0, 7500.0, "14 days")
        captured = capsys.readouterr()
        assert "NVDA" in captured.out


class TestAlertError:
    def test_does_not_crash(self, capsys):
        alert_error("Trailing Stop Placement", "Failed to place stop for AAPL")
        captured = capsys.readouterr()
        assert "ERROR" in captured.out
        assert "AAPL" in captured.out


class TestPrintDailySummary:
    def test_prints_with_positions(self, capsys, tmp_path, monkeypatch):
        monkeypatch.setattr("monitoring.console._DAILY_LOG_PATH", tmp_path / "daily.log")

        summary = DailySummary(
            portfolio_value=100000.0,
            daily_pnl=500.0,
            open_positions=[
                PositionSnapshot(
                    ticker="AAPL", qty=100, market_value=15025.0,
                    entry_price=150.0, current_price=150.25, unrealized_pnl=25.0,
                ),
            ],
            signals_processed=10,
            trades_executed=1,
            signals_rejected=["MSFT: technical filters failed"],
            risk_engine_status="active",
        )

        print_daily_summary(summary)
        captured = capsys.readouterr()
        assert "DAILY SUMMARY" in captured.out
        assert "100,000" in captured.out
        assert "AAPL" in captured.out

        # Check log file was written
        log_content = (tmp_path / "daily.log").read_text()
        assert "DAILY SUMMARY" in log_content
        assert "AAPL" in log_content

    def test_prints_with_no_positions(self, capsys, tmp_path, monkeypatch):
        monkeypatch.setattr("monitoring.console._DAILY_LOG_PATH", tmp_path / "daily.log")

        summary = DailySummary(
            portfolio_value=100000.0,
            daily_pnl=0.0,
            open_positions=[],
            signals_processed=0,
            trades_executed=0,
            signals_rejected=[],
            risk_engine_status="active",
        )

        print_daily_summary(summary)
        captured = capsys.readouterr()
        assert "No open positions" in captured.out

    def test_truncates_many_rejections(self, capsys, tmp_path, monkeypatch):
        monkeypatch.setattr("monitoring.console._DAILY_LOG_PATH", tmp_path / "daily.log")

        summary = DailySummary(
            portfolio_value=100000.0,
            daily_pnl=-200.0,
            open_positions=[],
            signals_processed=20,
            trades_executed=0,
            signals_rejected=[f"STOCK{i}: rejected" for i in range(10)],
            risk_engine_status="active",
        )

        print_daily_summary(summary)
        captured = capsys.readouterr()
        assert "and 5 more" in captured.out


class TestRenderStartupBanner:
    @pytest.fixture
    def base_kwargs(self):
        return dict(
            config=CapTraderConfig(),
            log_level="INFO",
            open_position_count=0,
            last_scan_at=None,
            drawdown=None,
            silence_days_remaining=None,
            version="0.1.0",
        )

    def test_paper_mode(self, capsys, base_kwargs):
        render_startup_banner(paper=True, **base_kwargs)
        out = capsys.readouterr().out
        assert "CapTrader v0.1.0" in out
        assert "Paper" in out
        assert "LIVE" not in out

    def test_live_mode(self, capsys, base_kwargs):
        render_startup_banner(paper=False, **base_kwargs)
        out = capsys.readouterr().out
        assert "LIVE" in out

    def test_renders_scan_times_and_versions(self, capsys, base_kwargs):
        render_startup_banner(paper=True, **base_kwargs)
        out = capsys.readouterr().out
        config = base_kwargs["config"]
        for t in config.schedule.scan_times:
            assert t in out
        assert config.schedule.timezone in out
        assert config.claude.decision_prompt_version in out
        assert config.claude.reflection_prompt_version in out
        assert f"v{config.claude.decision_prompt_version}" not in out
        assert f"v{config.claude.reflection_prompt_version}" not in out

    def test_no_prior_scan_renders_em_dash(self, capsys, base_kwargs):
        render_startup_banner(paper=True, **base_kwargs)
        out = capsys.readouterr().out
        assert "—" in out
        assert "None" not in out

    def test_drawdown_warning_styling(self, capsys, base_kwargs):
        drawdown = DrawdownStatus(
            level=DrawdownLevel.WARNING,
            equity=85_000.0,
            high_water_mark=100_000.0,
            drawdown_pct=15.0,
            is_halted=False,
        )
        render_startup_banner(paper=True, **{**base_kwargs, "drawdown": drawdown})
        out = capsys.readouterr().out
        assert "15.0%" in out
        assert "100,000" in out
        assert "HALTED" not in out

    def test_drawdown_halt_marks_halted(self, capsys, base_kwargs):
        drawdown = DrawdownStatus(
            level=DrawdownLevel.HALT,
            equity=78_000.0,
            high_water_mark=100_000.0,
            drawdown_pct=22.0,
            is_halted=True,
        )
        render_startup_banner(paper=True, **{**base_kwargs, "drawdown": drawdown})
        out = capsys.readouterr().out
        assert "22.0%" in out
        assert "HALTED" in out

    def test_silence_period_rendered(self, capsys, base_kwargs):
        render_startup_banner(paper=True, **{**base_kwargs, "silence_days_remaining": 10})
        out = capsys.readouterr().out
        assert "Silence period" in out
        assert "10 trading day" in out

    def test_silence_period_absent_when_none(self, capsys, base_kwargs):
        render_startup_banner(paper=True, **base_kwargs)
        out = capsys.readouterr().out
        assert "Silence period" not in out


class TestIsLastScanOfDay:
    def test_matches_last_time(self):
        assert is_last_scan_of_day(["08:00", "13:00"], "13:00") is True

    def test_not_last_time(self):
        assert is_last_scan_of_day(["08:00", "13:00"], "08:00") is False

    def test_single_scan_time(self):
        assert is_last_scan_of_day(["09:30"], "09:30") is True

    def test_empty_scan_times(self):
        assert is_last_scan_of_day([], "08:00") is False

    def test_sorts_correctly(self):
        assert is_last_scan_of_day(["13:00", "08:00", "15:30"], "15:30") is True
