"""CapTrader entry point.

Validates config, env, prompts, database, then starts the scheduler.
Paper trading is the default. Live trading requires ALPACA_PAPER=false
in .env AND the --live flag AND a one-time operator confirmation. Either
opt-in alone refuses to start (CH-051).
"""

import argparse
import os
import signal
import sys
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console

from core import __version__
from core.config import (
    TradingModeConflict,
    load_config,
    resolve_paper_mode,
    validate_environment,
)
from core.prompt_loader import validate_prompts
from data import database
from data.database import (
    get_last_scan_at,
    get_system_state,
    init_db,
    log_system_event,
    set_system_state,
)
from monitoring.console import render_startup_banner
from monitoring.logger import setup_logging

_LIVE_CONFIRMATION_FILE = Path(".live_confirmed")


def _check_live_confirmation() -> bool:
    """Return True if the operator has previously confirmed live mode."""
    return _LIVE_CONFIRMATION_FILE.exists()


def _save_live_confirmation() -> None:
    """Write the live mode confirmation marker file."""
    _LIVE_CONFIRMATION_FILE.write_text(
        "Live trading confirmed by operator.\n"
        "Delete this file to require re-confirmation.\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="CapTrader — congress-following trading bot")
    parser.add_argument(
        "--live",
        action="store_true",
        help=(
            "Enable live trading. Requires ALPACA_PAPER=false in .env; "
            "either one without the other refuses to start."
        ),
    )
    args = parser.parse_args()

    # Load environment variables
    load_dotenv()

    console = Console(stderr=True)

    # CH-051 — paper or live is decided once, here, before logging, the
    # database or any API call. Everything below that can trade reads
    # `paper`. The dashboard mirror (scripts/push_state.py) still reads
    # ALPACA_PAPER itself; it only reads the broker, and once this has run
    # the two cannot disagree.
    try:
        paper = resolve_paper_mode(args.live)
    except TradingModeConflict as conflict:
        console.print(f"[red]ERROR:[/red] {conflict}")
        sys.exit(1)

    # Setup logging
    log_level = os.getenv("LOG_LEVEL", "INFO")
    logger = setup_logging(level=log_level)

    # Load and validate config
    config = load_config()
    logger.info("Configuration loaded and validated")

    # Validate prompt templates exist
    validate_prompts(config)
    logger.info("Prompt templates validated")

    # Logged *before* init_db, and at WARNING when it is not the default: a run
    # against the wrong database otherwise looks exactly like a run against an
    # empty one, and the failures init_db itself raises (unwritable directory,
    # a file that is not a SQLite database) do not name the path. WARNING also
    # means the console handler and the journal show it, which is what the
    # smoke test reads.
    if database.DB_PATH == database._DEFAULT_DB_PATH:
        logger.info("Database: %s", database.DB_PATH)
    else:
        logger.warning(
            "Database is NOT the default: %s (%s is set)",
            database.DB_PATH, database.DB_PATH_ENV,
        )
    init_db()
    logger.info("Database initialized")

    # Validate API keys and connectivity
    # CH-049 review: the gate state is passed in, not assumed. Startup
    # tolerates a dead gated dependency *because* entries are off; if they are
    # ever on, the same failure is reported as DEGRADED rather than reassuring.
    validate_environment(
        test_connectivity=True,
        entries_enabled=config.execution.enabled,
        paper=paper,
    )
    logger.info("API connectivity verified")

    # S12.1 — Log config version/hash on every startup
    from data.database import get_latest_config_change, log_config_change
    current_hash = config.strategy_config_hash()
    last_change = get_latest_config_change()
    if last_change is None or last_change["config_hash"] != current_hash:
        log_config_change(
            prompt_version=config.claude.decision_prompt_version,
            config_hash=current_hash,
        )
        if last_change:
            logger.warning(
                "Config changed since last startup (hash %s → %s). "
                "Ensure CHANGE_HYPOTHESIS.md is updated if this is a strategy change.",
                last_change["config_hash"], current_hash,
            )
        else:
            logger.info("Initial config hash recorded: %s", current_hash)
    else:
        logger.info("Config unchanged (hash=%s)", current_hash)

    # S6.5 — Live mode one-time confirmation
    if not paper:
        # S11.1 — Validate live prerequisites before allowing live mode
        from strategy.phase_gate import validate_live_prerequisites
        missing = validate_live_prerequisites(config)
        if missing:
            console.print("[red]ERROR:[/red] Cannot enter live mode — missing prerequisites:")
            for m in missing:
                console.print(f"  [red]•[/red] {m}")
            sys.exit(1)

        if not _check_live_confirmation():
            console.print(
                "\n[red bold]WARNING: LIVE TRADING MODE[/red bold]\n"
                "  This will execute real trades with real money.\n"
                "  Type 'I UNDERSTAND' to confirm:"
            )
            response = input("  > ").strip()
            if response != "I UNDERSTAND":
                console.print("[yellow]Live mode not confirmed. Exiting.[/yellow]")
                sys.exit(1)
            _save_live_confirmation()
            logger.warning("Live trading confirmed by operator")

        # S11.2 — Record first live trade timestamp for silence period
        from strategy.phase_gate import record_first_live_trade
        record_first_live_trade()

        log_system_event("startup", "mode=live, confirmed=true")
        logger.warning("LIVE TRADING MODE ENABLED")
    else:
        log_system_event("startup", "mode=paper")
        logger.info("Paper trading mode (default)")

    # CH-033 — surface the entry gate at startup, not only at the first scan.
    #
    # A gate whose state is only discoverable by reading scan logs hours later
    # is a gate the operator finds out about after it mattered. Deliberately
    # does NOT exit on any branch: CH-032 condition 4 requires the service to
    # stay up until the open positions close so position_tracker records their
    # fills, and a startup abort on misconfiguration would strand them.
    from strategy.phase_gate import authorizing_change_id, validate_execution_authorization

    if not config.execution.enabled:
        logger.info("Entries DISABLED (execution.enabled=false) — monitoring continues")
    else:
        unauthorized = validate_execution_authorization()
        if unauthorized:
            for reason in unauthorized:
                logger.error("Entries BLOCKED — %s", reason)
            log_system_event("execution_unauthorized", "; ".join(unauthorized))
            console.print(
                "[red bold]Entries BLOCKED[/red bold] — execution.enabled=true but "
                "not authorized.\n  Monitoring and logging continue; no new positions "
                "will be opened."
            )
        else:
            change_id = authorizing_change_id()
            logger.warning("Entries ENABLED and authorized by %s", change_id)
            log_system_event("execution_authorized", f"authorized_by={change_id}")

    # Sync positions on startup (S6.3) + orphan-stop detection (CH-019)
    from execution.position_tracker import (
        detect_orphan_stops,
        reconcile_positions,
        sync_positions_from_alpaca,
    )
    positions = sync_positions_from_alpaca(paper)
    logger.info("Startup position sync: %d open position(s)", len(positions))
    discrepancies = reconcile_positions(paper, positions=positions)
    if discrepancies:
        logger.warning("Position discrepancies found on startup: %s", discrepancies)
    detect_orphan_stops(paper)

    # Create and start scheduler (S7.1)
    from core.scheduler import create_scheduler

    scheduler = create_scheduler(config, paper)
    scheduler.start()

    # CH-020 — record service identity for the dashboard mirror.
    prior_starts = int(get_system_state("bot_starts") or "0")
    set_system_state("bot_starts", str(prior_starts + 1))
    set_system_state("bot_started_at", datetime.now(timezone.utc).isoformat())
    set_system_state("bot_pid", str(os.getpid()))

    from execution.broker import get_account_equity
    from strategy.drawdown import check_drawdown_level
    from strategy.phase_gate import silence_period_days_remaining

    try:
        equity = get_account_equity(paper)
        drawdown = check_drawdown_level(equity, config.risk)
    except Exception as exc:
        logger.warning("Could not fetch equity for startup banner: %s", exc)
        drawdown = None

    render_startup_banner(
        paper=paper,
        config=config,
        log_level=log_level,
        open_position_count=len(positions),
        last_scan_at=get_last_scan_at(),
        drawdown=drawdown,
        silence_days_remaining=silence_period_days_remaining(),
        version=__version__,
    )

    # CH-020 — dashboard mirror push (non-blocking; swallows all errors).
    from scripts.push_state import push_state_safe
    push_state_safe(config, reason="startup")

    # Block until interrupted
    def _shutdown(signum, frame):
        logger.info("Shutting down scheduler...")
        scheduler.shutdown(wait=False)
        log_system_event("shutdown", "signal=interrupt")
        push_state_safe(config, reason="shutting-down")
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    try:
        # Keep main thread alive while scheduler runs in background
        signal.pause()
    except AttributeError:
        # signal.pause() not available on Windows — use a blocking loop
        import time
        while True:
            time.sleep(1)


if __name__ == "__main__":
    main()
