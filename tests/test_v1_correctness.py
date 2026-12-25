"""V1 correctness bundle — no behaviour change to the admitted set.

Three defects, none of which move the strategy config hash:

1. `check_earnings_proximity` collapsed fetch-failure, no-print-scheduled and
   stale-date into one `(None, None)`. All three fail closed, correctly, but
   20.6% of technical evaluations were being rejected as "unavailable" with
   no way to tell how many were the safest possible candidate.
2. `filter_signals` logged only the disclosure clock, so a 116-day-old
   purchase disclosed yesterday was recorded as "3 days fresh".
3. Config models ignored unknown keys, so V3's rename of
   earnings_blackout_days would silently fall back to a default.
"""

from datetime import date

import pytest
from pydantic import ValidationError

from core.config import CapTraderConfig, CongressConfig, TechnicalConfig
from core.models import CongressSignal, EarningsOutcome
from strategy.screener import filter_signals, signal_ages
from strategy.technical import check_earnings


def _signal(disc, tx):
    return CongressSignal(
        ticker="X", politician_name="P", transaction_type="Purchase",
        amount_range="$15,001 - $50,000",
        disclosure_date=disc, transaction_date=tx,
    )


class TestEarningsFilterFailsClosed:
    """Only a confirmed out-of-window date passes. Everything else fails."""

    @pytest.mark.parametrize(
        "outcome,expected_value",
        [
            (EarningsOutcome.WITHIN, "earnings on 2026-08-10"),
            (EarningsOutcome.NONE_SCHEDULED, "none_scheduled"),
            (EarningsOutcome.UNKNOWN, "unavailable"),
        ],
    )
    def test_non_outside_outcomes_fail(self, monkeypatch, outcome, expected_value):
        monkeypatch.setattr(
            "strategy.technical.check_earnings_proximity",
            lambda *a, **k: (outcome, "2026-08-10"),
        )
        result = check_earnings("X", 1, TechnicalConfig())
        assert result.passed is False
        assert result.value == expected_value

    def test_outside_passes(self, monkeypatch):
        monkeypatch.setattr(
            "strategy.technical.check_earnings_proximity",
            lambda *a, **k: (EarningsOutcome.OUTSIDE, "2026-12-01"),
        )
        assert check_earnings("X", 1, TechnicalConfig()).passed is True

    def test_unrecognised_outcome_fails_closed(self, monkeypatch):
        """Allow-list, not deny-list. An unknown value must not pass.

        Written after an earlier draft of this bundle used a deny-list and a
        mock returning None fell through to `passed=True` — a fail-open in
        the filter whose entire job is failing closed.
        """
        monkeypatch.setattr(
            "strategy.technical.check_earnings_proximity",
            lambda *a, **k: (None, None),
        )
        result = check_earnings("X", 1, TechnicalConfig())
        assert result.passed is False

    def test_threshold_says_calendar_not_trading(self, monkeypatch):
        """market.py has always computed calendar days; the label said trading."""
        monkeypatch.setattr(
            "strategy.technical.check_earnings_proximity",
            lambda *a, **k: (EarningsOutcome.OUTSIDE, "2026-12-01"),
        )
        assert "calendar days" in check_earnings("X", 1, TechnicalConfig()).threshold


class TestBothClocks:
    def test_the_july_shape(self):
        """CH-024's finding, as a test: fresh on one clock, stale on the other."""
        disclosure_age, transaction_age = signal_ages(
            _signal("2026-08-01", "2026-04-07"), date(2026, 8, 4),
        )
        assert disclosure_age == 3
        assert transaction_age == 119

    def test_gate_still_uses_disclosure_clock(self):
        """V1 changes no admissions. A stale transaction still gets through."""
        admitted = filter_signals(
            [_signal("2026-08-01", "2026-04-07")], CongressConfig(),
            today=date(2026, 8, 4),
        )
        assert len(admitted) == 1, "V1 must not change the admitted set"

    def test_dateless_signal_rejected(self):
        assert filter_signals(
            [_signal(None, None)], CongressConfig(), today=date(2026, 8, 4),
        ) == []


class TestStrictConfig:
    def test_unknown_key_raises(self):
        with pytest.raises(ValidationError):
            TechnicalConfig(earnings_blackout_dayz=5)

    def test_renamed_key_cannot_silently_default(self):
        """The V3 failure mode this guard exists to prevent."""
        with pytest.raises(ValidationError):
            TechnicalConfig(earnings_exclusion_days=21)

    def test_live_config_still_loads(self):
        """The shipped config.yaml must not trip the new strictness."""
        import yaml
        from pathlib import Path

        raw = yaml.safe_load(Path("config.yaml").read_text())
        CapTraderConfig(**raw)


class TestLookaheadGuard:
    def test_window_wider_than_lookahead_raises(self):
        """A window past the 90-day horizon reads a truncated future and
        reports 'nothing scheduled' for prints it never asked about."""
        from data.market import FINNHUB_LOOKAHEAD_DAYS, check_earnings_proximity

        with pytest.raises(ValueError, match="FINNHUB_LOOKAHEAD_DAYS"):
            check_earnings_proximity("X", blackout_days=FINNHUB_LOOKAHEAD_DAYS)
