"""Tests for strategy/risk_manager.py — deterministic risk engine.

Includes S5.6 architectural audit tests that programmatically verify
no VIP bypass mechanisms exist.
"""

import inspect

import pytest

from core.config import RiskConfig
from core.models import RiskRejection
from strategy.risk_manager import (
    MAX_TRAILING_STOP_PCT,
    MIN_TRAILING_STOP_PCT,
    calculate_open_position_risks,
    calculate_portfolio_heat,
    check_ticker_concentration,
    calculate_position_size,
    check_max_positions,
    check_portfolio_heat,
    check_position_size_limit,
    check_weekly_trade_count,
    evaluate_trade,
    resolve_stop_pct,
)


@pytest.fixture
def config():
    return RiskConfig(
        max_risk_per_trade_pct=2.0,
        max_open_positions=5,
        max_portfolio_heat_pct=10.0,
        max_position_size_pct=20.0,
        max_trades_per_week=3,
        trailing_stop_pct=15.0,
    )


# ---------------------------------------------------------------------------
# S5.1 — Position sizing
# ---------------------------------------------------------------------------


class TestCalculatePositionSize:
    def test_normal_case(self):
        # equity=100k, price=$100, stop=15%, risk=2%
        # risk_amount = 100000 * 0.02 = 2000
        # risk_per_share = 100 * 0.15 = 15
        # shares = 2000 / 15 = 133.33 -> 133
        assert calculate_position_size(100_000, 100.0, 15.0, 2.0) == 133

    def test_rounds_down(self):
        # 50000 * 0.02 / (200 * 0.15) = 1000 / 30 = 33.33 -> 33
        assert calculate_position_size(50_000, 200.0, 15.0, 2.0) == 33

    def test_zero_shares_expensive_stock(self):
        # 1000 * 0.02 / (5000 * 0.15) = 20 / 750 = 0.026 -> 0
        assert calculate_position_size(1_000, 5000.0, 15.0, 2.0) == 0

    def test_zero_entry_price(self):
        assert calculate_position_size(100_000, 0.0, 15.0, 2.0) == 0

    def test_zero_stop_pct(self):
        assert calculate_position_size(100_000, 100.0, 0.0, 2.0) == 0

    def test_negative_entry_price(self):
        assert calculate_position_size(100_000, -50.0, 15.0, 2.0) == 0

    def test_small_account_large_stop(self):
        # 10000 * 0.02 / (50 * 0.20) = 200 / 10 = 20
        assert calculate_position_size(10_000, 50.0, 20.0, 2.0) == 20


# ---------------------------------------------------------------------------
# S5.2 — Max open positions
# ---------------------------------------------------------------------------


class TestCheckMaxPositions:
    def test_under_limit(self):
        assert check_max_positions(3, 5) is True

    def test_at_limit(self):
        assert check_max_positions(5, 5) is False

    def test_over_limit(self):
        assert check_max_positions(6, 5) is False

    def test_zero_positions(self):
        assert check_max_positions(0, 5) is True


# ---------------------------------------------------------------------------
# S5.3 — Portfolio heat
# ---------------------------------------------------------------------------


class TestCalculatePortfolioHeat:
    def test_normal(self):
        # risks: [500, 300, 200] out of 10000 equity = 10%
        assert calculate_portfolio_heat([500, 300, 200], 10_000) == pytest.approx(10.0)

    def test_empty_positions(self):
        assert calculate_portfolio_heat([], 100_000) == 0.0

    def test_zero_equity(self):
        assert calculate_portfolio_heat([500], 0) == 0.0


class TestCheckPortfolioHeat:
    def test_under_limit(self):
        assert check_portfolio_heat(5.0, 2.0, 10.0) is True

    def test_at_limit(self):
        assert check_portfolio_heat(8.0, 2.0, 10.0) is True

    def test_would_exceed(self):
        assert check_portfolio_heat(9.0, 2.0, 10.0) is False


# ---------------------------------------------------------------------------
# S5.4 — Max single position size
# ---------------------------------------------------------------------------


class TestCheckPositionSizeLimit:
    def test_no_reduction_needed(self):
        # 50 shares * $100 = $5000, limit = 20% of $100k = $20k
        assert check_position_size_limit(50, 100.0, 100_000, 20.0) == 50

    def test_reduction_needed(self):
        # 300 shares * $100 = $30k, limit = 20% of $100k = $20k
        # max shares = floor(20000 / 100) = 200
        assert check_position_size_limit(300, 100.0, 100_000, 20.0) == 200

    def test_at_exact_limit(self):
        # 200 shares * $100 = $20k = exactly 20% of $100k
        assert check_position_size_limit(200, 100.0, 100_000, 20.0) == 200

    def test_zero_equity(self):
        assert check_position_size_limit(100, 50.0, 0, 20.0) == 0

    def test_zero_price(self):
        assert check_position_size_limit(100, 0.0, 100_000, 20.0) == 0


# ---------------------------------------------------------------------------
# S5.5 — Max trades per week
# ---------------------------------------------------------------------------


class TestCheckWeeklyTradeCount:
    def test_under_limit(self):
        assert check_weekly_trade_count(1, 3) is True

    def test_at_limit(self):
        assert check_weekly_trade_count(3, 3) is False

    def test_over_limit(self):
        assert check_weekly_trade_count(5, 3) is False

    def test_zero_trades(self):
        assert check_weekly_trade_count(0, 3) is True


# ---------------------------------------------------------------------------
# evaluate_trade integration tests
# ---------------------------------------------------------------------------


class TestEvaluateTrade:
    def test_all_checks_pass(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=100.0,
            stop_pct=15.0,
            current_positions=2,
            current_heat_pct=4.0,
            trades_this_week=1,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is True
        assert verdict.shares > 0
        assert verdict.stop_price == pytest.approx(85.0)  # 100 * (1 - 0.15)
        assert verdict.position_value > 0
        assert verdict.risk_amount > 0

    def test_weekly_limit_rejection(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=100.0,
            stop_pct=15.0,
            current_positions=0,
            current_heat_pct=0.0,
            trades_this_week=3,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.WEEKLY_LIMIT

    def test_elevated_candidate_volume_still_capped(self, config):
        """CH-022 Reviewer guardrail (b): weekly cap binds when funnel widens.

        Simulates the post-CH-022 scenario: convergence demotion + politician
        gate produces an elevated candidate stream. Loops 10 attempted trades
        in a single cycle; cap should approve exactly max_trades_per_week.
        """
        approved_count = 0
        rejected_for_weekly_limit = 0
        for _ in range(10):
            verdict = evaluate_trade(
                equity=100_000,
                entry_price=100.0,
                stop_pct=15.0,
                current_positions=0,
                current_heat_pct=0.0,
                trades_this_week=approved_count,
                config=config,
                existing_ticker_value=0.0,
            )
            if verdict.approved:
                approved_count += 1
            elif verdict.rejection_reason == RiskRejection.WEEKLY_LIMIT:
                rejected_for_weekly_limit += 1
        assert approved_count == config.max_trades_per_week
        assert rejected_for_weekly_limit == 10 - config.max_trades_per_week

    def test_positions_full_rejection(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=100.0,
            stop_pct=15.0,
            current_positions=5,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.POSITIONS_FULL

    def test_size_rejected(self, config):
        verdict = evaluate_trade(
            equity=100,  # Tiny account
            entry_price=5000.0,
            stop_pct=15.0,
            current_positions=0,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.SIZE_REJECTED

    def test_heat_rejected(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=100.0,
            stop_pct=15.0,
            current_positions=2,
            current_heat_pct=9.5,  # Close to 10% limit
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.HEAT_REJECTED

    def test_position_cap_reduces_shares(self, config):
        # With 1% risk and $10 stock on a $100k account,
        # sizing would give many shares. Cap at 20% = $20k / $10 = 2000 max.
        config.max_risk_per_trade_pct = 10.0  # Very high risk tolerance
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=10.0,
            stop_pct=5.0,
            current_positions=0,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is True
        # Position value should not exceed 20% of equity ($20k)
        assert verdict.position_value <= 100_000 * 0.20

    def test_stop_price_calculation(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=200.0,
            stop_pct=18.0,
            current_positions=0,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )
        assert verdict.approved is True
        assert verdict.stop_price == pytest.approx(164.0)  # 200 * (1 - 0.18)


# ---------------------------------------------------------------------------
# Per-ticker concentration — the MRVL gap (strategy review 2026-08-01)
# ---------------------------------------------------------------------------


class TestTickerConcentration:
    """max_position_size_pct must bound the holding, not one order.

    Enforced per trade row, it was evaded by splitting one thesis across two
    rows: MRVL's legs were $12,337 each (both under the 20% cap of a $100k
    account) for a combined 24.7%. The 2026-05-24 weekly reflection flagged
    the concentration and no control was ever added.
    """

    def test_first_position_within_cap_is_allowed(self):
        assert check_ticker_concentration(0.0, 12_337.0, 100_000.0, 20.0) is True

    def test_second_leg_breaching_combined_cap_is_blocked(self):
        """The exact MRVL case: each leg legal, the pair not."""
        assert check_ticker_concentration(
            12_337.0, 12_337.0, 100_000.0, 20.0,
        ) is False

    def test_second_leg_within_combined_cap_is_allowed(self):
        assert check_ticker_concentration(
            5_000.0, 5_000.0, 100_000.0, 20.0,
        ) is True

    def test_boundary_is_inclusive(self):
        assert check_ticker_concentration(
            10_000.0, 10_000.0, 100_000.0, 20.0,
        ) is True

    def test_zero_equity_rejects(self):
        assert check_ticker_concentration(0.0, 1_000.0, 0.0, 20.0) is False

    def test_evaluate_trade_rejects_on_ticker_concentration(self, config):
        """Wired into the fixed check sequence, with its own rejection reason."""
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=168.98,
            stop_pct=15.0,
            current_positions=1,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=19_000.0,
        )

        assert verdict.approved is False
        assert verdict.rejection_reason == RiskRejection.TICKER_CONCENTRATION

    def test_exposure_argument_is_mandatory(self):
        """No default: 0.0 makes the check a no-op, so it must be stated.

        Check 4 already bounds a single order against the cap, so with
        existing_ticker_value=0.0 the concentration check can never reject.
        A default would let a new call site disable it while looking correct.
        """
        with pytest.raises(TypeError):
            evaluate_trade(
                equity=100_000,
                entry_price=168.98,
                stop_pct=15.0,
                current_positions=1,
                current_heat_pct=0.0,
                trades_this_week=0,
                config=RiskConfig(),
            )

    def test_zero_exposure_still_permits_a_first_position(self, config):
        verdict = evaluate_trade(
            equity=100_000,
            entry_price=168.98,
            stop_pct=15.0,
            current_positions=1,
            current_heat_pct=0.0,
            trades_this_week=0,
            config=config,
            existing_ticker_value=0.0,
        )

        assert verdict.approved is True


# ---------------------------------------------------------------------------
# Stop-width clamp — Critical Rule 1 / D6 (strategy review 2026-08-01)
# ---------------------------------------------------------------------------


class TestResolveStopPct:
    """The AI layer proposes a stop width; Python decides what is used.

    Before this clamp, the suggested width flowed unbounded into position
    sizing, where shares vary as 1/stop_pct — a 6x notional swing across the
    5-30% the model layer accepts.
    """

    def test_value_inside_envelope_passes_through(self):
        assert resolve_stop_pct(16.0) == 16.0

    def test_every_historical_suggestion_is_unchanged(self):
        """Measured before ship: the clamp has zero effect on real history.

        All 131 logged suggestions were 15, 16, 17 or 18 percent. This is a
        correctness guard against a future out-of-band value, not a change to
        how the system has actually been trading.
        """
        for observed in (15.0, 16.0, 17.0, 18.0):
            assert resolve_stop_pct(observed) == observed

    def test_too_tight_is_raised_to_floor(self):
        """A tight stop inflates share count — the dangerous direction."""
        assert resolve_stop_pct(5.0) == MIN_TRAILING_STOP_PCT
        assert resolve_stop_pct(10.28) == MIN_TRAILING_STOP_PCT

    def test_too_wide_is_lowered_to_ceiling(self):
        assert resolve_stop_pct(30.0) == MAX_TRAILING_STOP_PCT

    def test_boundaries_are_inclusive(self):
        assert resolve_stop_pct(MIN_TRAILING_STOP_PCT) == MIN_TRAILING_STOP_PCT
        assert resolve_stop_pct(MAX_TRAILING_STOP_PCT) == MAX_TRAILING_STOP_PCT

    def test_clamped_value_shrinks_position_size(self):
        """The clamp binds where it matters: shares, not just the stop label."""
        unclamped = calculate_position_size(100_000, 168.98, 10.28, 2.0)
        clamped = calculate_position_size(
            100_000, 168.98, resolve_stop_pct(10.28), 2.0,
        )
        assert unclamped == 115
        assert clamped == 78


# ---------------------------------------------------------------------------
# Heat measured on the stop each trade actually uses
# ---------------------------------------------------------------------------


class TestCalculateOpenPositionRisks:
    """Heat must be computed from the same number that sized the trade.

    It previously used config.risk.trailing_stop_pct for every position while
    each trade carried its own width, so the heat cap — the largest source of
    rejections — was measured against a number that sized nothing.
    """

    @staticmethod
    def _position(ticker="TSM", qty=32, entry_price=452.73):
        from core.models import PositionSnapshot

        return PositionSnapshot(
            ticker=ticker,
            qty=qty,
            market_value=qty * entry_price,
            entry_price=entry_price,
            current_price=entry_price,
            unrealized_pnl=0.0,
        )

    def test_uses_the_trades_own_stop_not_the_config_default(self):
        positions = [self._position()]
        trades = [{"ticker": "TSM", "quantity": 32, "trailing_stop_pct": 16.0}]

        risks = calculate_open_position_risks(positions, trades, default_stop_pct=15.0)

        assert risks == [pytest.approx(452.73 * 32 * 0.16)]

    def test_falls_back_to_config_when_no_trade_row_matches(self):
        """Broker holds it, DB does not know about it — log and use the default."""
        positions = [self._position()]

        risks = calculate_open_position_risks(positions, [], default_stop_pct=15.0)

        assert risks == [pytest.approx(452.73 * 32 * 0.15)]

    def test_multiple_legs_on_one_ticker_are_quantity_weighted(self):
        """MRVL ran two legs on one thesis; one Alpaca position covers both."""
        positions = [self._position(ticker="MRVL", qty=146, entry_price=167.0)]
        trades = [
            {"ticker": "MRVL", "quantity": 73, "trailing_stop_pct": 15.0},
            {"ticker": "MRVL", "quantity": 73, "trailing_stop_pct": 19.0},
        ]

        risks = calculate_open_position_risks(positions, trades, default_stop_pct=15.0)

        assert risks == [pytest.approx(167.0 * 146 * 0.17)]

    def test_trade_rows_with_null_stop_are_ignored(self):
        positions = [self._position()]
        trades = [{"ticker": "TSM", "quantity": 32, "trailing_stop_pct": None}]

        risks = calculate_open_position_risks(positions, trades, default_stop_pct=15.0)

        assert risks == [pytest.approx(452.73 * 32 * 0.15)]

    def test_no_positions_gives_no_risk(self):
        assert calculate_open_position_risks([], [], default_stop_pct=15.0) == []


# ---------------------------------------------------------------------------
# S5.6 — No VIP bypass (architectural audit)
# ---------------------------------------------------------------------------


class TestNoVIPBypass:
    """Programmatic verification that no bypass mechanism exists."""

    FORBIDDEN_PARAM_NAMES = {
        "skip", "override", "force", "bypass", "ignore",
        "high_conviction", "vip", "priority",
    }

    def _get_public_functions(self):
        """Get all public functions from risk_manager module."""
        import strategy.risk_manager as rm
        return [
            (name, getattr(rm, name))
            for name in dir(rm)
            if not name.startswith("_") and callable(getattr(rm, name))
        ]

    def test_no_skip_parameters(self):
        """No public function has a parameter suggesting bypass capability."""
        for func_name, func in self._get_public_functions():
            sig = inspect.signature(func)
            for param_name in sig.parameters:
                assert param_name.lower() not in self.FORBIDDEN_PARAM_NAMES, (
                    f"{func_name} has forbidden parameter '{param_name}'"
                )

    def test_no_kwargs(self):
        """No public function accepts **kwargs (which could hide bypass flags)."""
        for func_name, func in self._get_public_functions():
            sig = inspect.signature(func)
            for param in sig.parameters.values():
                assert param.kind != inspect.Parameter.VAR_KEYWORD, (
                    f"{func_name} accepts **kwargs — potential bypass vector"
                )

    def test_no_claude_imports(self):
        """risk_manager must never import from ai/ or reference Claude."""
        import strategy.risk_manager as rm
        source = inspect.getsource(rm)

        forbidden_patterns = [
            "import ai",
            "from ai",
            "import anthropic",
            "from anthropic",
            "ClaudeDecision",
            "claude_engine",
        ]
        for pattern in forbidden_patterns:
            assert pattern not in source, (
                f"risk_manager.py contains forbidden pattern: '{pattern}'"
            )

    def test_no_env_var_reads(self):
        """risk_manager must not read environment variables."""
        import strategy.risk_manager as rm
        source = inspect.getsource(rm)

        assert "os.getenv" not in source
        assert "os.environ" not in source
        assert "dotenv" not in source

    def test_evaluate_trade_returns_risk_verdict(self):
        """evaluate_trade has a pinned, fixed parameter list.

        The pin is a D3 guard: every parameter must be an input the checks
        consume, never a lever that skips one. `existing_ticker_value` was
        added 2026-08-01 for the per-ticker concentration check; it defaults
        to 0.0, so an omitted value yields the strictest evaluation. See
        TestTickerConcentration for the test that holds that property.

        Changing this list means changing the risk engine's interface — it
        should require deliberate justification, which is the point.
        """
        sig = inspect.signature(evaluate_trade)
        params = list(sig.parameters.keys())
        assert params == [
            "equity", "entry_price", "stop_pct",
            "current_positions", "current_heat_pct",
            "trades_this_week", "config",
            "existing_ticker_value",
        ]
