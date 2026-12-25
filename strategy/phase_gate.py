"""Phase transition gates: paper-to-live prerequisites and silence period.

S11.1: Validates that required safety features are configured before live mode.
S11.2: Enforces 14-trading-day silence period from first live trade.
CH-033: Makes `execution.enabled` a governed state enforced in code rather than
        a bare config flag honoured by convention.
"""

import logging
import re
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from core.config import CapTraderConfig
from core.scheduler import is_market_day
from data.database import get_system_state, log_system_event, set_system_state

logger = logging.getLogger("captrader")


# ---------------------------------------------------------------------------
# S11.1 — Live mode prerequisites
# ---------------------------------------------------------------------------


def validate_live_prerequisites(config: CapTraderConfig) -> list[str]:
    """Check that all required safety features are configured for live mode.

    Returns a list of missing prerequisites (empty = all good).
    The service should refuse to enter live mode if this list is non-empty.
    """
    missing: list[str] = []

    # Drawdown limits must be configured (not just defaults — verify they exist)
    if config.risk.drawdown_halt_pct <= 0:
        missing.append("Drawdown halt threshold not configured (risk.drawdown_halt_pct)")
    if config.risk.drawdown_warning_pct <= 0:
        missing.append("Drawdown warning threshold not configured (risk.drawdown_warning_pct)")
    if config.risk.drawdown_critical_pct <= 0:
        missing.append("Drawdown critical threshold not configured (risk.drawdown_critical_pct)")

    # Max position size must be configured
    if config.risk.max_position_size_pct <= 0:
        missing.append("Max position size not configured (risk.max_position_size_pct)")

    # Max open positions must be reasonable
    if config.risk.max_open_positions <= 0:
        missing.append("Max open positions not configured (risk.max_open_positions)")

    # Trailing stop must be configured
    if config.risk.trailing_stop_pct <= 0:
        missing.append("Trailing stop percentage not configured (risk.trailing_stop_pct)")

    return missing


# ---------------------------------------------------------------------------
# S11.2 — 14-trading-day silence period
# ---------------------------------------------------------------------------

_SILENCE_PERIOD_TRADING_DAYS = 14


def record_first_live_trade() -> None:
    """Stamp the first live trade timestamp. Called once on first live startup."""
    existing = get_system_state("first_live_trade_at")
    if existing:
        logger.debug("First live trade already recorded at %s", existing)
        return

    now = datetime.now(timezone.utc).isoformat()
    set_system_state("first_live_trade_at", now)
    log_system_event("first_live_trade", f"timestamp={now}")
    logger.info("First live trade timestamp recorded: %s", now)


def get_first_live_trade_timestamp() -> str | None:
    """Get the first live trade timestamp, or None if never traded live."""
    return get_system_state("first_live_trade_at")


def count_trading_days_since(start_date: date) -> int:
    """Count the number of trading days from start_date to today (inclusive)."""
    current = start_date
    today = date.today()
    count = 0

    while current <= today:
        if is_market_day(current):
            count += 1
        current += timedelta(days=1)

    return count


def is_in_silence_period() -> bool:
    """Check if we're within the 14-trading-day silence window.

    Returns True if first_live_trade_at is set and fewer than 14
    trading days have elapsed since then.
    """
    return silence_period_days_remaining() is not None


def silence_period_days_remaining() -> int | None:
    """Return trading days remaining in the silence period, or None if not active."""
    ts = get_first_live_trade_timestamp()
    if ts is None:
        return None

    try:
        first_trade_date = datetime.fromisoformat(ts).date()
    except ValueError:
        return None

    days_elapsed = count_trading_days_since(first_trade_date)

    if days_elapsed > _SILENCE_PERIOD_TRADING_DAYS:
        return None  # Silence period is over

    return _SILENCE_PERIOD_TRADING_DAYS - days_elapsed


# ---------------------------------------------------------------------------
# CH-033 — execution.enabled is a governed state, enforced rather than honoured
# ---------------------------------------------------------------------------
#
# `docs/ENFORCEMENT_AND_MEASUREMENT_AUDIT.md` finding 1: before this, flipping
# `execution.enabled` to true in config.yaml was sufficient to resume order
# placement. `grep -n "execution" strategy/phase_gate.py` returned nothing and
# there was exactly one consequential read, at `core/pipeline.py`. The `--live`
# path is defended four ways (ALPACA_PAPER, --live, prerequisites,
# .live_confirmed); this one had zero gates — while CH-031 item 1 and CH-032
# condition 5 both rest on the flag being governed.
#
# Under the accepted CH-032 `stop` verdict this flag is the only control
# standing between a running tree and live order placement, so it is now
# enforced in code. CH-032 condition 5 forbids deleting the flag, phase_gate,
# the --live path or .live_confirmed, so hardening is the only available action.
#
# Deliberately NOT a startup abort. CH-032 condition 4 requires the service to
# stay up until IBP/NVDA/UBS close so position_tracker records their fills; a
# process that exits on misconfiguration would strand open positions with no
# reconciliation. The failure mode is therefore "entries stay off and say so
# loudly", which is also what Critical Rule 5 (fail safe, not fail open) asks
# for: the safe direction here is not trading, not crashing.

EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")

# The marker must name the change that authorized it. A bare touch-file would
# reproduce the defect this closes — a state anyone can create with no record
# of who decided it or on what basis.
_AUTHORIZING_CH = re.compile(r"\bCH-\d{3}\b")


def validate_execution_authorization() -> list[str]:
    """Governance preconditions for opening NEW positions.

    Returns a list of reasons entries may not be opened (empty = authorized).
    Call this only when ``config.execution.enabled`` is true; ``enabled=false``
    is the normal paused state and is not an authorization failure.

    Setting ``execution.enabled: true`` is necessary but **not sufficient**.
    Entries additionally require ``.execution_authorized`` in the working
    directory, naming the CH that authorized the reversal. Per VISION §7 that
    reversal requires a strategy review, and VISION wins on precedence over
    anything in ``config.yaml``.
    """
    if not EXECUTION_AUTHORIZATION_FILE.exists():
        return [
            f"execution.enabled=true but {EXECUTION_AUTHORIZATION_FILE} is absent. "
            "Entries require a recorded governance authorization, not just the "
            "config flag (VISION §7; CH-032 condition 5; CH-033)."
        ]

    # CH-041. `UnicodeDecodeError` subclasses `ValueError`, not `OSError`, so
    # a marker with non-UTF-8 bytes used to escape this handler entirely. The
    # call site in `run_pipeline_cycle` is not wrapped, so the cycle died
    # before Steps 6 and 7 — CH-032 conditions 3 and 4. A marker we cannot
    # decode is treated as not authorizing; decoding it lossily would let a
    # corrupt file authorize entries, which is the wrong direction.
    try:
        text = EXECUTION_AUTHORIZATION_FILE.read_text()
    except (OSError, UnicodeDecodeError) as e:
        return [f"Cannot read {EXECUTION_AUTHORIZATION_FILE}: {e}"]

    if not _AUTHORIZING_CH.search(text):
        return [
            f"{EXECUTION_AUTHORIZATION_FILE} does not name an authorizing change "
            "(expected a CH-NNN reference). An unattributed marker is not an "
            "audit trail."
        ]

    return []


def authorizing_change_id() -> str | None:
    """The CH that authorized entries, for logging. None if unauthorized."""
    if not EXECUTION_AUTHORIZATION_FILE.exists():
        return None
    try:
        match = _AUTHORIZING_CH.search(EXECUTION_AUTHORIZATION_FILE.read_text())
    except (OSError, UnicodeDecodeError):
        # A logging helper must never be the reason a cycle dies (CH-041).
        return None
    return match.group(0) if match else None
