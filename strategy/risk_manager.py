"""DETERMINISTIC RISK ENGINE. No Claude dependency. No skip parameters.

Every trade candidate passes through the same fixed sequence of checks.
No function accepts flags to bypass or override any check.
See PERSONAS.md D3 (No VIP bypass).
"""

import logging
import math

from core.config import RiskConfig
from core.models import PositionSnapshot, RiskRejection, RiskVerdict

logger = logging.getLogger("captrader")

# Documented stop-width envelope (STORY_MAP.md S4.2, prompts/claude_decision.v3.md
# both specify 15-20%). Deliberately module constants rather than config fields:
# this is a specification bound, not an operator dial. Exposing it in config.yaml
# would create a tinker surface on the exact parameter the 2026-08-01 strategy
# review ruled must not be loosened, and would change the strategy config hash.
MIN_TRAILING_STOP_PCT = 15.0
MAX_TRAILING_STOP_PCT = 20.0


def resolve_stop_pct(suggested_stop_pct: float) -> float:
    """Clamp Claude's suggested stop width into the documented envelope.

    The AI layer proposes a stop; deterministic Python decides what is used.
    Without this, the suggested width (validated only to 5-30% at the model
    layer) flowed straight into position sizing, where `shares` varies as
    `1/stop_pct` — a 6x swing in notional exposure chosen upstream. Dollar risk
    stayed pinned at 2% of equity, but notional is what determines gap loss, and
    a trailing stop cannot defend a gap (see META, 2026-07-30, -10.18%
    overnight).

    This function takes a plain float and returns a plain float: no decision
    object crosses into this module (D6).

    Returns the value that sizes the trade, sets stop_price, is stored on the
    trade row, and is sent to the broker — one number, one source, end to end.
    """
    clamped = min(max(suggested_stop_pct, MIN_TRAILING_STOP_PCT), MAX_TRAILING_STOP_PCT)
    if clamped != suggested_stop_pct:
        logger.warning(
            "Stop width clamped: Claude suggested %.2f%%, using %.2f%% "
            "(envelope %.1f-%.1f%%)",
            suggested_stop_pct, clamped, MIN_TRAILING_STOP_PCT, MAX_TRAILING_STOP_PCT,
        )
    return clamped


def calculate_position_size(
    equity: float,
    entry_price: float,
    stop_pct: float,
    max_risk_pct: float,
) -> int:
    """Calculate shares using the 2% risk rule.

    Formula: shares = (equity * max_risk_pct/100) / (entry_price * stop_pct/100)
    Always rounds down to whole shares. Returns 0 if too expensive.
    """
    if entry_price <= 0 or stop_pct <= 0:
        return 0

    risk_amount = equity * (max_risk_pct / 100)
    risk_per_share = entry_price * (stop_pct / 100)
    shares = math.floor(risk_amount / risk_per_share)
    return max(shares, 0)


def check_max_positions(current_positions: int, max_positions: int) -> bool:
    """Return True if a new position can be opened."""
    return current_positions < max_positions


def calculate_portfolio_heat(
    open_position_risks: list[float],
    equity: float,
) -> float:
    """Calculate portfolio heat as percentage of equity.

    Args:
        open_position_risks: Dollar risk amount per open position.
        equity: Total account equity.

    Returns:
        Heat as a percentage (e.g., 8.5 means 8.5%).
    """
    if equity <= 0:
        return 0.0
    total_risk = sum(open_position_risks)
    return (total_risk / equity) * 100


def calculate_open_position_risks(
    positions: list["PositionSnapshot"],
    open_trades: list[dict],
    default_stop_pct: float,
) -> list[float]:
    """Dollar risk per open position, using each trade's ACTUAL stop width.

    Heat used to be computed with `config.risk.trailing_stop_pct` for every
    position while each trade was sized and stopped on its own value, so the
    portfolio-heat cap — one of five deterministic risk checks, and the largest
    single source of rejections — was measured against a number that sized
    nothing. A wider-than-config stop understated true risk, which is a
    fail-open direction.

    A ticker may hold several trade rows (MRVL ran two legs on one thesis), so
    stops are quantity-weighted per ticker. Positions with no matching open
    trade fall back to the config default and are logged: that combination
    means the DB has lost track of something the broker is holding.
    """
    legs_by_ticker: dict[str, list[tuple[int, float]]] = {}
    for trade in open_trades:
        stop_pct = trade.get("trailing_stop_pct")
        if stop_pct is None:
            continue
        legs_by_ticker.setdefault(trade["ticker"], []).append(
            (trade.get("quantity") or 0, stop_pct)
        )

    risks = []
    for position in positions:
        legs = legs_by_ticker.get(position.ticker, [])
        tracked_qty = sum(qty for qty, _ in legs)
        if tracked_qty > 0:
            stop_pct = sum(qty * pct for qty, pct in legs) / tracked_qty
        else:
            stop_pct = default_stop_pct
            logger.warning(
                "Heat: no open trade row for %s — falling back to config stop "
                "%.1f%%. The DB has lost track of a position the broker holds.",
                position.ticker, default_stop_pct,
            )
        risks.append(position.entry_price * position.qty * (stop_pct / 100))
    return risks


def check_portfolio_heat(
    current_heat_pct: float,
    new_trade_risk_pct: float,
    max_heat_pct: float,
) -> bool:
    """Return True if adding new_trade_risk_pct stays under max_heat_pct."""
    return (current_heat_pct + new_trade_risk_pct) <= max_heat_pct


def max_position_value(equity: float, max_position_pct: float) -> float:
    """Dollar ceiling for exposure to a single ticker.

    One derivation shared by the sizing clamp and the concentration check, so
    the cap cannot be computed two ways.
    """
    return equity * (max_position_pct / 100)


def calculate_ticker_exposure(
    positions: list[PositionSnapshot],
) -> dict[str, float]:
    """Cost basis currently held per ticker, for the concentration check."""
    exposure: dict[str, float] = {}
    for position in positions:
        exposure[position.ticker] = (
            exposure.get(position.ticker, 0.0) + position.entry_price * position.qty
        )
    return exposure


def check_position_size_limit(
    shares: int,
    entry_price: float,
    equity: float,
    max_position_pct: float,
) -> int:
    """Return adjusted share count that fits within max_position_pct.

    If shares * price exceeds the limit, reduces shares to fit.
    """
    if equity <= 0 or entry_price <= 0:
        return 0

    max_value = max_position_value(equity, max_position_pct)
    position_value = shares * entry_price

    if position_value <= max_value:
        return shares

    return math.floor(max_value / entry_price)


def check_ticker_concentration(
    existing_ticker_value: float,
    new_position_value: float,
    equity: float,
    max_position_pct: float,
) -> bool:
    """Return True if total exposure to one ticker stays under the cap.

    `check_position_size_limit` sizes a single order against the cap but is
    blind to what is already held, so the cap was enforceable per trade row
    rather than per ticker. Nothing in the pipeline consulted open positions
    before sizing, and nothing anywhere prevented buying a name twice.

    Deterministic and blind to everything except dollars: no politician, no
    confidence, no conviction weighting (D3).
    """
    if equity <= 0:
        return False
    return (existing_ticker_value + new_position_value) <= max_position_value(
        equity, max_position_pct,
    )


def check_weekly_trade_count(
    trades_this_week: int,
    max_trades_per_week: int,
) -> bool:
    """Return True if under the weekly limit."""
    return trades_this_week < max_trades_per_week


def evaluate_trade(
    equity: float,
    entry_price: float,
    stop_pct: float,
    current_positions: int,
    current_heat_pct: float,
    trades_this_week: int,
    config: RiskConfig,
    *,
    existing_ticker_value: float,
) -> RiskVerdict:
    """Run ALL risk checks in fixed order. Returns RiskVerdict.

    Check order: weekly limit -> max positions -> position sizing ->
    position size cap -> ticker concentration -> portfolio heat.

    `existing_ticker_value` is the dollar value already held in this ticker.
    It is keyword-only with NO default deliberately: 0.0 makes the
    concentration check a guaranteed pass (Check 4 already bounds a single
    order), so a default would let a new call site silently disable the check
    while appearing to satisfy it. Callers must state the exposure.

    No parameters to skip checks. No early return that bypasses checks.
    """
    # Check 1: Weekly trade limit
    if not check_weekly_trade_count(trades_this_week, config.max_trades_per_week):
        logger.info("Risk rejected: weekly trade limit (%d/%d)",
                     trades_this_week, config.max_trades_per_week)
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.WEEKLY_LIMIT,
            rejection_detail=f"Already {trades_this_week}/{config.max_trades_per_week} trades this week",
        )

    # Check 2: Max open positions
    if not check_max_positions(current_positions, config.max_open_positions):
        logger.info("Risk rejected: max positions (%d/%d)",
                     current_positions, config.max_open_positions)
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.POSITIONS_FULL,
            rejection_detail=f"Already {current_positions}/{config.max_open_positions} positions open",
        )

    # Check 3: Position sizing
    shares = calculate_position_size(
        equity, entry_price, stop_pct, config.max_risk_per_trade_pct,
    )
    if shares == 0:
        logger.info("Risk rejected: position size is 0 shares (equity=%.2f, price=%.2f, stop=%.1f%%)",
                     equity, entry_price, stop_pct)
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.SIZE_REJECTED,
            rejection_detail=f"0 shares at entry=${entry_price:.2f} with {stop_pct:.1f}% stop",
        )

    # Check 4: Position size cap
    shares = check_position_size_limit(
        shares, entry_price, equity, config.max_position_size_pct,
    )
    if shares == 0:
        logger.info("Risk rejected: position size capped to 0 shares")
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.SIZE_REJECTED,
            rejection_detail=f"Position cap reduced shares to 0",
        )

    # Check 5: Per-ticker concentration (total exposure, not just this order)
    if not check_ticker_concentration(
        existing_ticker_value, shares * entry_price, equity,
        config.max_position_size_pct,
    ):
        total_pct = (
            (existing_ticker_value + shares * entry_price) / equity * 100
            if equity > 0 else 0
        )
        logger.info(
            "Risk rejected: ticker concentration would be %.1f%% (limit %.1f%%)",
            total_pct, config.max_position_size_pct,
        )
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.TICKER_CONCENTRATION,
            rejection_detail=(
                f"Ticker exposure would be {total_pct:.1f}% "
                f"(limit {config.max_position_size_pct:.1f}%)"
            ),
        )

    # Check 6: Portfolio heat
    risk_per_share = entry_price * (stop_pct / 100)
    stop_price = entry_price - risk_per_share
    risk_amount = shares * risk_per_share
    new_trade_risk_pct = (risk_amount / equity) * 100 if equity > 0 else 0

    if not check_portfolio_heat(current_heat_pct, new_trade_risk_pct, config.max_portfolio_heat_pct):
        logger.info("Risk rejected: portfolio heat would be %.1f%% (limit %.1f%%)",
                     current_heat_pct + new_trade_risk_pct, config.max_portfolio_heat_pct)
        return RiskVerdict(
            approved=False,
            rejection_reason=RiskRejection.HEAT_REJECTED,
            rejection_detail=f"Heat would be {current_heat_pct + new_trade_risk_pct:.1f}% (limit {config.max_portfolio_heat_pct:.1f}%)",
        )

    # All checks passed
    position_value = shares * entry_price
    logger.info(
        "Risk approved: %d shares at $%.2f (value=$%.2f, risk=$%.2f, heat+%.1f%%)",
        shares, entry_price, position_value, risk_amount, new_trade_risk_pct,
    )

    return RiskVerdict(
        approved=True,
        shares=shares,
        stop_price=stop_price,
        position_value=position_value,
        risk_amount=risk_amount,
    )
