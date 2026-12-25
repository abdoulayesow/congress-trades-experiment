"""Portfolio drawdown monitor: high-water mark, drawdown alerts, auto-halt.

This module handles portfolio-level equity state — separate from
risk_manager.py which handles per-trade risk checks. The pipeline
calls this module in Step 0 before any trade evaluation.

Includes:
- S9.1: Drawdown alerts (warning/critical) and auto-halt at configurable threshold
- S9.2: Tinker Lockout — freezes config during drawdowns
"""

import json
import logging
from pathlib import Path

from core.config import CapTraderConfig, RiskConfig
from core.models import DrawdownLevel, DrawdownStatus, TinkerLockoutResult
from data.database import get_system_state, log_system_event, set_system_state

logger = logging.getLogger("captrader")


# ---------------------------------------------------------------------------
# S9.1 — Drawdown calculation and high-water mark
# ---------------------------------------------------------------------------


def calculate_drawdown_pct(equity: float, high_water_mark: float) -> float:
    """Calculate drawdown as a percentage from the high-water mark.

    Returns 0.0 if equity is at or above the HWM. Always non-negative.
    """
    if high_water_mark <= 0:
        return 0.0
    if equity >= high_water_mark:
        return 0.0
    return ((high_water_mark - equity) / high_water_mark) * 100


def update_high_water_mark(equity: float) -> float:
    """Update the equity high-water mark if equity sets a new high.

    Reads the stored HWM from DB, updates if equity is higher.
    Returns the current HWM (may be unchanged).
    """
    stored = get_system_state("equity_hwm")
    hwm = float(stored) if stored else 0.0

    if equity > hwm:
        hwm = equity
        set_system_state("equity_hwm", str(hwm))
        logger.debug("Equity HWM updated to %.2f", hwm)

    return hwm


def check_drawdown_level(
    equity: float,
    config: RiskConfig,
) -> DrawdownStatus:
    """Check portfolio drawdown against configured thresholds.

    Updates HWM, calculates drawdown, determines alert level,
    and manages halt state. Returns full DrawdownStatus.
    """
    hwm = update_high_water_mark(equity)
    drawdown_pct = calculate_drawdown_pct(equity, hwm)

    # Determine level from thresholds
    if drawdown_pct >= config.drawdown_halt_pct:
        level = DrawdownLevel.HALT
    elif drawdown_pct >= config.drawdown_critical_pct:
        level = DrawdownLevel.CRITICAL
    elif drawdown_pct >= config.drawdown_warning_pct:
        level = DrawdownLevel.WARNING
    else:
        level = DrawdownLevel.OK

    # Manage halt state — derive final value without extra DB reads
    was_halted = is_halted()
    if level == DrawdownLevel.HALT and not was_halted:
        set_halt(f"Drawdown {drawdown_pct:.1f}% exceeded halt threshold {config.drawdown_halt_pct:.1f}%")

    halted = True if level == DrawdownLevel.HALT else was_halted

    return DrawdownStatus(
        level=level,
        equity=equity,
        high_water_mark=hwm,
        drawdown_pct=drawdown_pct,
        is_halted=halted,
    )


# ---------------------------------------------------------------------------
# S9.1 — Halt state management
# ---------------------------------------------------------------------------


def is_halted() -> bool:
    """Check if trading is currently halted due to drawdown."""
    return get_system_state("halt_active") == "true"


def set_halt(reason: str) -> None:
    """Activate the trading halt. Persists until manually cleared."""
    from datetime import datetime, timezone

    set_system_state("halt_active", "true")
    set_system_state("halt_reason", reason)
    set_system_state("halt_timestamp", datetime.now(timezone.utc).isoformat())
    log_system_event("drawdown_halt", reason)
    logger.warning("TRADING HALTED: %s", reason)


def clear_halt() -> None:
    """Manually clear the trading halt. Operator action required."""
    set_system_state("halt_active", "false")
    set_system_state("halt_reason", "")
    set_system_state("halt_timestamp", "")
    log_system_event("halt_cleared", "Manually cleared by operator")
    logger.info("Trading halt cleared by operator")


def get_halt_info() -> dict[str, str]:
    """Return halt details (reason and timestamp). Empty if not halted."""
    if not is_halted():
        return {}
    return {
        "reason": get_system_state("halt_reason") or "",
        "timestamp": get_system_state("halt_timestamp") or "",
    }


# ---------------------------------------------------------------------------
# S9.2 — Tinker Lockout
# ---------------------------------------------------------------------------

_OVERRIDE_FILENAME = "I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md"
_MIN_OVERRIDE_CHARS = 100


def _check_override_file() -> bool:
    """Return True if the override file exists with >100 characters."""
    path = Path(_OVERRIDE_FILENAME)
    if not path.exists():
        return False
    try:
        content = path.read_text(encoding="utf-8")
        return len(content.strip()) > _MIN_OVERRIDE_CHARS
    except OSError:
        return False


def save_clean_config(config: CapTraderConfig) -> None:
    """Snapshot current config as the 'clean' baseline for tinker lockout."""
    canonical_json = config.strategy_config_json()
    config_hash = config.strategy_config_hash()
    set_system_state("clean_config_json", canonical_json)
    set_system_state("clean_config_hash", config_hash)
    logger.debug("Clean config snapshot saved (hash=%s)", config_hash)


_LOCKOUT_ACTIVE_STATE_KEY = "tinker_lockout_advisory_active"


def _log_lockout_transition(active: bool, detail: str) -> None:
    """Write a `tinker_lockout_active` row only when the advisory actually flips.

    CH-034. The advisory is a *standing condition*, not an event: it stays true
    for as long as the config differs from the clean snapshot while equity sits
    below the high-water mark, and it self-clears only when a new HWM triggers
    `save_clean_config`. Emitting a row per cycle therefore measures how long
    the condition has lasted, not how often anything happened.

    That is the exact harm the comment in `check_tinker_lockout` already
    records: 65 repeated rows once led a reviewer to conclude the CH-022
    measurement was invalid. The wording was fixed then; the repetition was
    not, and by 2026-09-02 it had reached **92 rows — 19.2% of every
    system_event in the database**. An audit trail whose most common entry is
    one unchanging advisory buries the events it exists to preserve.

    Same contract as `core/pipeline.py::_log_execution_pause_transition`,
    deliberately: both directions recorded, first observation seeded silently
    so a fresh DB does not fabricate a transition that never occurred.

    The defence itself is untouched — it still evaluates every cycle, still
    returns `is_locked`, and `logger.warning` still fires every cycle so the
    current state is visible in the log without consulting the DB.
    """
    try:
        previous = get_system_state(_LOCKOUT_ACTIVE_STATE_KEY)
        current = "1" if active else "0"
        if previous is None:
            set_system_state(_LOCKOUT_ACTIVE_STATE_KEY, current)
            if not active:
                return
        elif previous == current:
            return
        else:
            set_system_state(_LOCKOUT_ACTIVE_STATE_KEY, current)
        if active:
            log_system_event("tinker_lockout_active", detail)
        else:
            log_system_event("tinker_lockout_cleared", detail)
    except Exception as e:
        logger.warning("Could not record tinker-lockout transition: %s", e)


def check_tinker_lockout(
    equity: float,
    config: CapTraderConfig,
) -> TinkerLockoutResult:
    """Check if the tinker lockout should freeze config changes.

    Lockout activates when:
    1. Equity is below the 14-trading-day rolling high-water mark, AND
    2. Strategy config hash differs from the stored clean config.

    Override: I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md with >100 chars.
    """
    # Get stored clean config hash
    clean_hash = get_system_state("clean_config_hash")
    current_hash = config.strategy_config_hash()

    # If no clean config stored yet, save current as clean
    if clean_hash is None:
        save_clean_config(config)
        _log_lockout_transition(False, "Clean config baseline seeded")
        return TinkerLockoutResult(is_locked=False)

    # Read HWM once — used by both branches below
    hwm = float(get_system_state("equity_hwm") or "0")

    # If config hasn't changed, no lockout needed — update clean snapshot
    if current_hash == clean_hash:
        if equity >= hwm:
            save_clean_config(config)
        _log_lockout_transition(False, f"Config matches clean snapshot ({clean_hash})")
        return TinkerLockoutResult(is_locked=False)

    # Config changed — check if we're in a drawdown
    if hwm <= 0 or equity >= hwm:
        # Not in drawdown — allow the config change, update clean snapshot
        save_clean_config(config)
        _log_lockout_transition(
            False,
            f"Not in drawdown — config {current_hash} adopted as the clean snapshot",
        )
        return TinkerLockoutResult(is_locked=False)

    # In drawdown AND config changed — lockout!
    # Check for override file
    override_active = _check_override_file()

    if override_active:
        log_system_event(
            "tinker_lockout_override",
            f"Override file accepted. Config hash changed from {clean_hash} to {current_hash}",
        )
        logger.warning(
            "Tinker Lockout OVERRIDDEN via %s — config change allowed during drawdown",
            _OVERRIDE_FILENAME,
        )
        save_clean_config(config)
        _log_lockout_transition(False, f"Override accepted — {current_hash} adopted")
        return TinkerLockoutResult(
            is_locked=False,
            override_active=True,
            reason="Override file accepted",
        )

    # Lockout active — log and return.
    #
    # Wording matters here. Both messages used to claim the changed config was
    # ignored and the clean snapshot substituted ("Using clean config").
    # Nothing substitutes anything: CH-023 shipped this defense as ADVISORY,
    # `core/pipeline.py` only calls alert_tinker_lockout(), and
    # TinkerLockoutResult.using_clean_config is set but never read by any
    # caller. The running config was in force the whole time.
    #
    # That mattered: 65 rows asserting a config swap accumulated in
    # system_events across the entire CH-022 observation window, in the same
    # DB the CH-031 evidence pack was assembled from, and a reviewer reading
    # them concluded the measurement was invalid. An audit trail that lies is
    # worse than no audit trail.
    _log_lockout_transition(
        True,
        f"ADVISORY: config hash changed from {clean_hash} to {current_hash} "
        f"during drawdown. The changed config REMAINS IN FORCE — this defense "
        f"warns, it does not substitute (CH-023). Logged on transition only "
        f"(CH-034); the condition persists until a new HWM re-blesses it.",
    )
    logger.warning(
        "Tinker Lockout ACTIVE (advisory) — config changed during drawdown "
        "(equity=$%.2f, HWM=$%.2f). The changed config is still in force; "
        "this is a warning, not an enforcement.",
        equity, hwm,
    )

    return TinkerLockoutResult(
        is_locked=True,
        reason=f"Config changed during drawdown (equity=${equity:,.2f}, HWM=${hwm:,.2f})",
        using_clean_config=True,
    )


def get_clean_config_data() -> dict | None:
    """Retrieve the stored clean config JSON. Returns None if not stored."""
    raw = get_system_state("clean_config_json")
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.error("Failed to parse clean config JSON from system_state")
        return None
