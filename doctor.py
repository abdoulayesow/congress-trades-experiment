"""CapTrader health check.

Verifies Python version, dependencies, configuration,
database, prompts, and API connectivity.
"""

import importlib
import os
import sqlite3
import sys
from pathlib import Path

# doctor.py must work even if rich isn't installed yet
try:
    from rich.console import Console

    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    console = None


def ok(msg: str) -> None:
    if HAS_RICH:
        console.print(f"  [green]PASS[/green]  {msg}")
    else:
        print(f"  PASS  {msg}")


def fail(msg: str) -> None:
    if HAS_RICH:
        console.print(f"  [red]FAIL[/red]  {msg}")
    else:
        print(f"  FAIL  {msg}")


def warn(msg: str) -> None:
    if HAS_RICH:
        console.print(f"  [yellow]WARN[/yellow]  {msg}")
    else:
        print(f"  WARN  {msg}")


def header(msg: str) -> None:
    if HAS_RICH:
        console.print(f"\n[bold]{msg}[/bold]")
    else:
        print(f"\n{msg}")


def main() -> int:
    errors = 0

    if HAS_RICH:
        console.print("[bold cyan]CapTrader Doctor[/bold cyan]\n")
    else:
        print("CapTrader Doctor\n")

    # Load .env early so all subsequent checks see env vars
    from dotenv import load_dotenv

    load_dotenv()

    # --- Python version ---
    header("Python")
    v = sys.version_info
    if v.major >= 3 and v.minor >= 12:
        ok(f"Python {v.major}.{v.minor}.{v.micro}")
    else:
        fail(f"Python {v.major}.{v.minor}.{v.micro} — need 3.12+")
        errors += 1

    # --- Dependencies ---
    header("Dependencies")
    packages = [
        ("alpaca.trading.client", "alpaca-py"),
        ("anthropic", "anthropic"),
        ("pandas", "pandas"),
        ("pandas_ta", "pandas-ta"),
        ("pydantic", "pydantic"),
        ("pydantic_settings", "pydantic-settings"),
        ("apscheduler", "APScheduler"),
        ("rich", "rich"),
        ("dotenv", "python-dotenv"),
        ("yaml", "PyYAML"),
        ("requests", "requests"),
        ("pytest", "pytest"),
    ]
    for import_name, pip_name in packages:
        try:
            mod = importlib.import_module(import_name)
            version = getattr(mod, "__version__", "?")
            ok(f"{pip_name} ({version})")
        except ImportError:
            fail(f"{pip_name} — not installed (pip install {pip_name})")
            errors += 1

    # --- Config ---
    header("Configuration")
    try:
        from core.config import load_config

        config = load_config()
        ok("config.yaml loads and validates")
    except SystemExit:
        fail("config.yaml has validation errors (see above)")
        errors += 1
        config = None

    # --- Prompts ---
    header("Prompt Templates")
    if config:
        from core.prompt_loader import REQUIRED_PROMPTS, PROMPTS_DIR

        for prompt_name, config_attr in REQUIRED_PROMPTS.items():
            version = getattr(config.claude, config_attr)
            path = PROMPTS_DIR / f"{prompt_name}.{version}.md"
            if path.exists():
                ok(f"{path.name}")
            else:
                fail(f"{path.name} — missing")
                errors += 1
    else:
        warn("Skipped — config not loaded")

    # --- Database ---
    header("Database")
    from data.database import DB_PATH, DB_PATH_ENV, _DEFAULT_DB_PATH

    # Printed, not assumed. doctor imports this module lazily — after
    # load_dotenv() — while main.py imports it at module level, before. If the
    # two ever disagree about which database is live, this line is where it
    # shows, instead of doctor passing against a database the service never
    # opens.
    if DB_PATH == _DEFAULT_DB_PATH:
        ok(f"Path: {DB_PATH}")
    else:
        warn(f"Path: {DB_PATH} — NOT the default ({DB_PATH_ENV} is set)")

    if DB_PATH.exists():
        try:
            conn = sqlite3.connect(str(DB_PATH))
            tables = [
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            ]
            expected = [
                "signals",
                "filter_results",
                "claude_logs",
                "trades",
                "reflections",
                "politicians",
                "system_events",
            ]
            missing_tables = [t for t in expected if t not in tables]
            if not missing_tables:
                ok(f"captrader.db — all {len(expected)} tables present")
            else:
                fail(f"captrader.db — missing tables: {', '.join(missing_tables)}")
                errors += 1

            # Writable check — use same connection
            cursor = conn.execute(
                "INSERT INTO system_events (event_type, details) VALUES (?, ?)",
                ("doctor_check", None),
            )
            row_id = cursor.lastrowid
            conn.commit()
            conn.execute("DELETE FROM system_events WHERE id = ?", (row_id,))
            conn.commit()
            ok("captrader.db — writable")

            conn.close()
        except sqlite3.Error as e:
            fail(f"captrader.db — {e}")
            errors += 1
    else:
        fail(f"{DB_PATH} — not found (run setup.sh)")
        errors += 1

    # --- Environment ---
    header("Environment (.env)")
    from core.config import (
        GATED_ENV_VARS,
        REQUIRED_ENV_VARS,
        is_paper_mode,
        is_unconfigured,
    )

    env_ok = True
    for var, desc in REQUIRED_ENV_VARS.items():
        if not is_unconfigured(var):
            ok(f"{var} — set")
        else:
            warn(f"{var} — not configured ({desc})")
            env_ok = False

    # CH-049 review. These left REQUIRED_ENV_VARS so a cancelled subscription
    # cannot stop the service, and the first version of that change made the
    # doctor stop mentioning them at all — startup tolerating a fault must not
    # make it invisible to the diagnostic whose whole job is finding it. They
    # are reported here but deliberately do NOT set `env_ok`: they are not
    # needed to come up, and skipping the connectivity probes over a key
    # nothing calls would hide the broker check behind an expected warning.
    for var, desc in GATED_ENV_VARS.items():
        if not is_unconfigured(var):
            ok(f"{var} — set")
        else:
            warn(f"{var} — not configured ({desc}); not needed while entries are off")

    # CH-051: ALPACA_PAPER is one of live mode's two opt-ins, not the mode.
    if is_paper_mode():
        ok("ALPACA_PAPER=true (paper mode)")
    else:
        warn(
            "ALPACA_PAPER=false — the service refuses to start without --live, "
            "and with --live it trades real money"
        )

    # --- API Connectivity ---
    header("API Connectivity")
    if not env_ok:
        warn("Skipped — configure API keys in .env first")
    else:
        from core.config import STARTUP_FATAL_APIS, check_api_connectivity_tagged

        # CH-049 review: classified the same way startup classifies them, from
        # the same constant. Counting a tolerated failure as an error would
        # make `make doctor` permanently red in the steady state this project
        # now runs in, and a diagnostic that is always red stops being read —
        # which is how the Finnhub 401 went unnoticed in the first place.
        for service, msg in check_api_connectivity_tagged(console):
            if service in STARTUP_FATAL_APIS:
                fail(msg)
                errors += 1
            else:
                warn(f"{msg} — tolerated at startup (CH-049), entries are off")

    # --- Summary ---
    print("")
    if errors == 0:
        if HAS_RICH:
            console.print("[green bold]All checks passed.[/green bold]")
        else:
            print("All checks passed.")
        return 0
    else:
        if HAS_RICH:
            console.print(f"[red bold]{errors} check(s) failed.[/red bold]")
        else:
            print(f"{errors} check(s) failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
