"""Pydantic configuration model for CapTrader.

Validates config.yaml on startup. Invalid values produce
clear error messages, not stack traces.
"""

import hashlib
import json
import os
import re
import logging
import sys
from enum import StrEnum
from pathlib import Path
from typing import List, NamedTuple

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from rich.console import Console


class _StrictModel(BaseModel):
    """Config models reject keys they do not declare.

    Pydantic defaults to extra="ignore", so a typo or a stale key silently
    does nothing and the field quietly takes its default. That is tolerable
    until a field is renamed — at which point the old key in config.yaml is
    dropped without a word and the new one defaults, changing strategy
    behaviour with no error and no diff in the config hash. V3 renames
    earnings_blackout_days, so this guard lands first, on purpose.
    """

    model_config = ConfigDict(extra="forbid")


class ScheduleConfig(_StrictModel):
    scan_times: List[str] = Field(default=["09:35", "13:00"])
    timezone: str = Field(default="US/Eastern")
    market_days_only: bool = Field(default=True)

    @field_validator("scan_times")
    @classmethod
    def validate_time_format(cls, v: List[str]) -> List[str]:
        for t in v:
            if not re.match(r"^\d{2}:\d{2}$", t):
                raise ValueError(f"Invalid time format '{t}', expected HH:MM")
            hours, minutes = int(t[:2]), int(t[3:])
            if hours > 23 or minutes > 59:
                raise ValueError(f"Invalid time '{t}', hours 0-23 and minutes 0-59")
        return v


class CongressConfig(_StrictModel):
    min_amount: int = Field(default=1000, ge=1000)
    max_disclosure_age_days: int = Field(default=14, ge=1, le=45)
    transaction_types: List[str] = Field(default=["Purchase"])
    convergence_threshold: int = Field(default=2, ge=1)
    enforce_convergence: bool = Field(default=True)
    politician_min_win_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    politician_min_sample_purchases: int = Field(default=5, ge=1, le=100)


class TechnicalConfig(_StrictModel):
    ma_trend_period: int = Field(default=50, ge=10, le=200)
    ma_momentum_fast: int = Field(default=10, ge=5, le=50)
    ma_momentum_slow: int = Field(default=30, ge=10, le=100)
    rsi_period: int = Field(default=14, ge=5, le=30)
    rsi_lower: float = Field(default=35.0, ge=0, le=100)
    rsi_upper: float = Field(default=65.0, ge=0, le=100)
    volume_ratio_min: float = Field(default=0.7, ge=0.1)
    atr_period: int = Field(default=14, ge=5, le=30)
    earnings_blackout_days: int = Field(default=5, ge=1, le=30)

    @model_validator(mode="after")
    def validate_rsi_range(self) -> "TechnicalConfig":
        if self.rsi_lower >= self.rsi_upper:
            raise ValueError(
                f"rsi_lower ({self.rsi_lower}) must be less than rsi_upper ({self.rsi_upper})"
            )
        return self

    @model_validator(mode="after")
    def validate_ma_periods(self) -> "TechnicalConfig":
        if self.ma_momentum_fast >= self.ma_momentum_slow:
            raise ValueError(
                f"ma_momentum_fast ({self.ma_momentum_fast}) must be less than "
                f"ma_momentum_slow ({self.ma_momentum_slow})"
            )
        return self


class RiskConfig(_StrictModel):
    max_risk_per_trade_pct: float = Field(default=2.0, ge=0.1, le=10.0)
    max_open_positions: int = Field(default=5, ge=1, le=20)
    max_portfolio_heat_pct: float = Field(default=10.0, ge=1.0, le=50.0)
    max_position_size_pct: float = Field(default=20.0, ge=5.0, le=50.0)
    max_trades_per_week: int = Field(default=3, ge=1, le=10)
    drawdown_warning_pct: float = Field(default=10.0, ge=1.0, le=50.0)
    drawdown_critical_pct: float = Field(default=15.0, ge=1.0, le=50.0)
    drawdown_halt_pct: float = Field(default=20.0, ge=1.0, le=50.0)
    trailing_stop_pct: float = Field(default=15.0, ge=5.0, le=30.0)
    use_atr_stops: bool = Field(default=False)
    atr_stop_multiplier: float = Field(default=2.0, ge=1.0, le=5.0)

    @model_validator(mode="after")
    def validate_trailing_stop_in_envelope(self) -> "RiskConfig":
        """Keep trailing_stop_pct inside the clamp the risk engine enforces.

        risk_manager clamps every stop to MIN/MAX_TRAILING_STOP_PCT, so a
        config value outside that band would be silently overridden for real
        stops while still driving the heat fallback — two numbers that look
        like one dial. Asserting the relationship keeps them from drifting.
        Imported locally: risk_manager imports this module.
        """
        from strategy.risk_manager import (
            MAX_TRAILING_STOP_PCT,
            MIN_TRAILING_STOP_PCT,
        )

        if not MIN_TRAILING_STOP_PCT <= self.trailing_stop_pct <= MAX_TRAILING_STOP_PCT:
            raise ValueError(
                f"trailing_stop_pct ({self.trailing_stop_pct}%) is outside the "
                f"enforced stop envelope {MIN_TRAILING_STOP_PCT}-"
                f"{MAX_TRAILING_STOP_PCT}%. Stops are clamped to that range, so "
                f"this value would never take effect."
            )
        return self

    @model_validator(mode="after")
    def validate_drawdown_order(self) -> "RiskConfig":
        if not (
            self.drawdown_warning_pct
            < self.drawdown_critical_pct
            < self.drawdown_halt_pct
        ):
            raise ValueError(
                "Drawdown thresholds must be in order: "
                f"warning ({self.drawdown_warning_pct}%) < "
                f"critical ({self.drawdown_critical_pct}%) < "
                f"halt ({self.drawdown_halt_pct}%)"
            )
        return self


class ClaudeConfig(_StrictModel):
    model: str = Field(default="claude-opus-4-7")
    decision_prompt_version: str = Field(default="v2")
    reflection_prompt_version: str = Field(default="v2")
    confidence_threshold: float = Field(default=0.6, ge=0.0, le=1.0)
    api_timeout_seconds: int = Field(default=30, ge=5, le=120)
    max_retries: int = Field(default=3, ge=1, le=10)


class ExecutionConfig(_StrictModel):
    # Global kill-switch for opening NEW positions. When false, the pipeline
    # still scans, screens, evaluates and logs — only Step 5 (risk check +
    # order placement) is skipped. Stop monitoring and reflections keep
    # running so existing positions stay protected.
    #
    # This is deliberately ONE global gate evaluated once per cycle. It must
    # never become per-signal or per-ticker: a selective execution flag would
    # be a D3 VIP-bypass wearing the opposite costume.
    enabled: bool = Field(default=True)

    default_time_in_force: str = Field(default="day")
    stop_time_in_force: str = Field(default="gtc")

    @field_validator("default_time_in_force")
    @classmethod
    def validate_tif(cls, v: str) -> str:
        allowed = {"day", "gtc", "opg", "ioc", "fok"}
        if v.lower() not in allowed:
            raise ValueError(f"Invalid time_in_force '{v}', must be one of {allowed}")
        return v.lower()

    @field_validator("stop_time_in_force")
    @classmethod
    def validate_stop_tif(cls, v: str) -> str:
        allowed = {"day", "gtc"}
        if v.lower() not in allowed:
            raise ValueError(
                f"Invalid stop_time_in_force '{v}', must be one of {allowed}"
            )
        return v.lower()


class CapTraderConfig(_StrictModel):
    schedule: ScheduleConfig = Field(default_factory=ScheduleConfig)
    congress: CongressConfig = Field(default_factory=CongressConfig)
    technical: TechnicalConfig = Field(default_factory=TechnicalConfig)
    risk: RiskConfig = Field(default_factory=RiskConfig)
    claude: ClaudeConfig = Field(default_factory=ClaudeConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)

    def strategy_config_json(self) -> str:
        """Canonical JSON of strategy-relevant config sections.

        Covers technical + risk + congress + claude. Used by both
        strategy_config_hash() and save_clean_config() so the dict
        assembly is defined in exactly one place.
        """
        strategy_data = {
            "technical": self.technical.model_dump(),
            "risk": self.risk.model_dump(),
            "congress": self.congress.model_dump(),
            "claude": self.claude.model_dump(),
        }
        return json.dumps(strategy_data, sort_keys=True, default=str)

    def strategy_config_hash(self) -> str:
        """Deterministic 16-char hex hash of strategy-relevant config."""
        return hashlib.sha256(self.strategy_config_json().encode()).hexdigest()[:16]


def load_config(path: str = "config.yaml") -> CapTraderConfig:
    """Load and validate config from YAML. Exits with clear error on failure."""
    console = Console(stderr=True)

    config_path = Path(path)
    if not config_path.exists():
        console.print(f"[red]ERROR:[/red] Config file not found: {path}")
        console.print("  Run setup.sh to generate a default config.yaml")
        sys.exit(1)

    try:
        with open(config_path, encoding="utf-8") as f:
            raw = yaml.safe_load(f)
        return CapTraderConfig(**(raw or {}))
    except yaml.YAMLError as e:
        console.print(f"[red]ERROR:[/red] Invalid YAML in {path}:")
        console.print(f"  {e}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[red]ERROR:[/red] Invalid configuration in {path}:")
        # Pydantic ValidationError has structured errors
        if hasattr(e, "errors"):
            for err in e.errors():
                loc = " -> ".join(str(x) for x in err["loc"])
                console.print(f"  [yellow]{loc}:[/yellow] {err['msg']}")
        else:
            console.print(f"  {e}")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Environment validation (S1.2)
# ---------------------------------------------------------------------------

class ApiService(StrEnum):
    """The external services startup probes.

    CH-049. A service tag decides whether a failure aborts startup, so it is a
    symbol rather than a string literal shared case-sensitively between the
    producer and the classifier. A mistagged probe used to be invisible: the
    classifier's default is non-fatal, so a typo in a producer silently moved
    a service into the tolerated set with the whole suite still green.
    """

    ALPACA = "Alpaca"
    ANTHROPIC = "Anthropic"
    QUIVER = "Quiver"
    FINNHUB = "Finnhub"


class ApiError(NamedTuple):
    """One probe failure, carrying which service produced it."""

    service: ApiService
    message: str


# CH-049. Only a connectivity failure here can abort startup, and only for the
# broker. The service's remaining job is keeping NVDA's server-side trailing
# stop reconciled (CH-032 conditions 3 and 4), so a dead Alpaca key must still
# fail loudly: it is the one dependency still doing work. The others sit behind
# the execution gate, and the unit carries `Restart=on-failure` with
# `StartLimitBurst=5` / `StartLimitIntervalSec=300` — so making an unused key
# fatal does not merely loop, it exhausts the start limit in ~2 minutes and
# leaves the service `failed` and DOWN until a human intervenes.
#
# This governs connectivity only. A malformed `config.yaml` and a missing
# Alpaca key both still exit before any probe runs.
REQUIRED_ENV_VARS = {
    "ALPACA_API_KEY": "Alpaca broker API key",
    "ALPACA_SECRET_KEY": "Alpaca broker secret key",
}

# Warn-only since CH-049: needed only on paths `execution.enabled: false` does
# not reach. Nothing here can fail open. With no Quiver key
# `fetch_congress_signals` logs and returns `[]` (`data/congress.py:28-29`), so
# screening yields zero candidates. With no Anthropic key the SDK does NOT
# raise at construction — it defers to request time, where a missing key raises
# `TypeError` from header validation and an invalid one returns 401. Neither is
# in `call_claude`'s `except` tuple for the TypeError case, so it propagates to
# Step 4's `except Exception`; the 401 case is caught and `evaluate_signal`
# returns `None`. Either way `buy_decisions` stays empty and no order is placed,
# so Critical Rule 5 holds — but by two different routes, and the mechanism is
# recorded here because CH-049 first recorded it wrongly.
GATED_ENV_VARS = {
    "ANTHROPIC_API_KEY": "Anthropic (Claude) API key — Step 4 and Layer 3 only",
    "QUIVER_API_KEY": "Quiver Quantitative API key — Step 1 only",
}

# Which probe failures may abort startup. Built from the enum so a new service
# cannot join the tolerated set by being spelled differently.
STARTUP_FATAL_APIS: frozenset[ApiService] = frozenset({ApiService.ALPACA})

# Warn-only on missing — trading must continue when the dashboard is unconfigured.
OPTIONAL_ENV_VARS = {
    "DASHBOARD_PUSH_URL": "Dashboard mirror /api/state URL (CH-020)",
    "DASHBOARD_PUSH_SECRET": "Dashboard mirror HMAC secret (CH-020)",
    "TELEGRAM_BOT_API_TOKEN": "Telegram bot token for operator alerts",
    "TELEGRAM_CHAT_ID": "Telegram chat id to receive operator alerts",
}


# A value is "unconfigured" if absent, blank, or still the .env.example
# placeholder. One predicate, because this was written four different ways and
# two of them disagreed about leading whitespace.
_PLACEHOLDER_PREFIX = "your_"


def is_unconfigured(var: str) -> bool:
    """Return True if `var` is absent, blank, or an unfilled placeholder."""
    value = os.getenv(var, "").strip()
    return not value or value.startswith(_PLACEHOLDER_PREFIX)


def is_paper_mode() -> bool:
    """Return True unless ALPACA_PAPER is explicitly set to 'false'.

    This reads one of live mode's two opt-ins, not the mode. A process that
    can trade takes its mode from `resolve_paper_mode`.

    Only the literal "false" (any case) opts in. Anything else — "0", "no",
    blank — reads as paper, which is the safe direction: without --live it
    runs paper, and with --live it is refused.
    """
    return os.getenv("ALPACA_PAPER", "true").lower() != "false"


class TradingModeConflict(Exception):
    """ALPACA_PAPER and --live disagree, so the process must not start."""


def resolve_paper_mode(live_flag: bool) -> bool:
    """Return True for paper, False for live — decided once, at startup.

    CH-051. Critical Rule 4 requires BOTH opt-ins for live: ALPACA_PAPER=false
    in .env and the --live flag. Only `--live` alone used to be refused;
    ALPACA_PAPER=false alone passed no gate, reached the live endpoint, and
    logged "Paper trading mode". Either opt-in alone is now a refusal. It is
    not resolved to paper either: with live keys in .env that would fail on
    the broker's auth instead of on the operator's mistake.

    Raises:
        TradingModeConflict: exactly one of the two opt-ins is present.
    """
    env_says_live = not is_paper_mode()
    if live_flag and not env_says_live:
        raise TradingModeConflict(
            "--live requires ALPACA_PAPER=false in .env. "
            "You must explicitly set ALPACA_PAPER=false to enable live trading."
        )
    if env_says_live and not live_flag:
        raise TradingModeConflict(
            "ALPACA_PAPER=false is set but --live was not given, so neither "
            "mode is authorized. For paper, set ALPACA_PAPER=true in .env. "
            "For live, start with --live as well."
        )
    return not live_flag


def _report_tolerated(
    console: Console,
    message: str,
    entries_enabled: bool | None,
) -> None:
    """Report a failure startup tolerates — durably, and without overclaiming.

    CH-049 review. Two defects this exists to fix:

    1. The first version printed "behind the closed execution gate" without
       checking the gate. If entries are ever reauthorized with a dead gated
       dependency, that line asserts something the code never verified, and
       the service comes up green while screening nothing. The gate state is
       passed in, and when entries ARE enabled this escalates to ERROR instead
       of reassuring. It still does not exit: re-arming the abort would restore
       the start-limit failure this CH removed.
    2. The notice went only to a `rich` Console on stderr, so the condition's
       sole evidence was one line in a rotating journal. Before CH-049 the
       condition could not persist — the process exited. Now it is a supported
       steady state, so it needs a durable record: `logs/captrader.log` and a
       `system_events` row. `setup_logging` and `init_db` both run before this
       in `main.py`, so both are available.
    """
    logger = logging.getLogger("captrader")

    # The logger's formatter redacts, and `log_system_event` now redacts at the
    # sink, but `console.print` goes straight to stderr and the journal with no
    # filter in between — and these messages can carry a `requests` exception
    # whose text includes the probed URL and its query string.
    from monitoring.logger import redact_secrets

    message = redact_secrets(message)

    if entries_enabled:
        console.print(
            f"  [red]DEGRADED:[/red] {message} "
            "(entries ARE enabled and this dependency is down)"
        )
        logger.error(
            "Startup tolerated a failed dependency while entries are ENABLED: %s. "
            "Screening or evaluation will skip silently. Startup was not aborted "
            "deliberately (CH-049) — but this needs an operator decision.",
            message,
        )
        event, detail = "startup_dependency_degraded", f"entries_enabled=true: {message}"
    else:
        gate = (
            "entries are disabled, so nothing calls it"
            if entries_enabled is False
            else "not required at startup"
        )
        console.print(f"  [yellow]Non-fatal:[/yellow] {message} ({gate})")
        logger.warning("Startup tolerated a failed dependency: %s (%s)", message, gate)
        event, detail = "startup_dependency_tolerated", f"{message} ({gate})"

    try:
        from data.database import log_system_event

        log_system_event(event, detail)
    except Exception as e:  # pragma: no cover - never let bookkeeping stop startup
        logger.warning("Could not record %s in system_events: %s", event, e)


def validate_environment(
    test_connectivity: bool = True,
    entries_enabled: bool | None = None,
    *,
    paper: bool,
) -> None:
    """Validate all required environment variables are set.

    Args:
        test_connectivity: If True, also test API connectivity.
        entries_enabled: `config.execution.enabled`, when the caller knows it.
            CH-049 tolerates a dead gated dependency because entries are off;
            that justification is conditional, so the condition is passed in
            rather than assumed. `None` means the caller did not say, and no
            claim about the gate is made either way.
        paper: the mode `resolve_paper_mode` decided. Required: the broker
            probe and the mode line must describe the mode the process will
            trade in, not re-read one opt-in of the two (CH-051).

    Exits only on a missing broker key or a broker connectivity failure.
    """
    console = Console(stderr=True)
    missing: list[str] = []

    for var, description in REQUIRED_ENV_VARS.items():
        if is_unconfigured(var):
            missing.append(f"  {var} — {description}")

    if missing:
        console.print("[red]ERROR:[/red] Missing or unconfigured environment variables:")
        for m in missing:
            console.print(m)
        console.print("\nCopy .env.example to .env and fill in your API keys.")
        sys.exit(1)

    optional_missing = [
        var for var in OPTIONAL_ENV_VARS
        if not os.getenv(var, "").strip()
    ]
    if optional_missing:
        console.print(
            f"  [yellow]Optional env not set:[/yellow] {', '.join(optional_missing)} "
            "(dashboard mirror disabled — trading unaffected)"
        )

    gated_missing = [var for var in GATED_ENV_VARS if is_unconfigured(var)]
    for var in gated_missing:
        _report_tolerated(
            console, f"{var} not set — {GATED_ENV_VARS[var]}", entries_enabled
        )

    if test_connectivity:
        api_errors = check_api_connectivity_tagged(console, paper=paper)
        fatal: list[str] = []
        for service, msg in api_errors:
            if service in STARTUP_FATAL_APIS:
                fatal.append(msg)
            else:
                _report_tolerated(console, msg, entries_enabled)
        if fatal:
            console.print("\n[red]ERROR:[/red] API connectivity issues:")
            for msg in fatal:
                console.print(f"  [red]✗[/red] {msg}")
            sys.exit(1)

    console.print(
        f"  Trading mode: [{'green' if paper else 'red bold'}]"
        f"{'PAPER' if paper else 'LIVE'}[/]"
    )


def check_api_connectivity(console: Console | None = None) -> list[str]:
    """Test connectivity to all external APIs.

    Args:
        console: Optional Console for live output. If None, runs silently.

    Returns:
        List of error messages. Empty list means all checks passed.
    """
    if console is None:
        console = Console(stderr=True)
    errors = check_api_connectivity_tagged(console)
    if errors:
        console.print("\n[red]ERROR:[/red] API connectivity issues:")
        for _service, err in errors:
            console.print(f"  [red]✗[/red] {err}")
    return [msg for _service, msg in errors]


def check_api_connectivity_tagged(
    console: Console | None = None,
    paper: bool | None = None,
) -> list[ApiError]:
    """As `check_api_connectivity`, but each error carries its service name.

    CH-049. Startup needs to tell a dead broker key from a cancelled data
    subscription, and classifying a human-readable message by its prefix is
    not a control. The service name is returned as data instead.

    `paper` selects the broker endpoint probed. `None` reads ALPACA_PAPER —
    for `doctor.py`, which cannot trade and has no --live flag to resolve.
    """
    import requests

    if console is None:
        console = Console(stderr=True)

    errors: list[ApiError] = []

    # Alpaca
    if paper is None:
        paper = is_paper_mode()
    try:
        base_url = (
            "https://paper-api.alpaca.markets"
            if paper
            else "https://api.alpaca.markets"
        )
        resp = requests.get(
            f"{base_url}/v2/account",
            headers={
                "APCA-API-KEY-ID": os.getenv("ALPACA_API_KEY", ""),
                "APCA-API-SECRET-KEY": os.getenv("ALPACA_SECRET_KEY", ""),
            },
            timeout=10,
        )
        if resp.status_code == 200:
            console.print("  [green]✓[/green] Alpaca API connected")
        else:
            errors.append(ApiError(ApiService.ALPACA, f"Alpaca API returned status {resp.status_code}: {resp.text[:200]}"))
    except requests.RequestException as e:
        errors.append(ApiError(ApiService.ALPACA, f"Alpaca API unreachable: {e}"))

    # Claude / Anthropic
    try:
        resp = requests.get(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": os.getenv("ANTHROPIC_API_KEY", ""),
                "anthropic-version": "2023-06-01",
            },
            timeout=10,
        )
        # GET /messages returns 405 if key is valid, 401 if invalid
        if resp.status_code in (405, 200):
            console.print("  [green]✓[/green] Anthropic API connected")
        elif resp.status_code == 401:
            errors.append(ApiError(ApiService.ANTHROPIC, "Anthropic API key is invalid (401 Unauthorized)"))
        else:
            console.print(f"  [yellow]?[/yellow] Anthropic API returned {resp.status_code}")
    except requests.RequestException as e:
        errors.append(ApiError(ApiService.ANTHROPIC, f"Anthropic API unreachable: {e}"))

    # Quiver
    try:
        resp = requests.get(
            "https://api.quiverquant.com/beta/historical/congresstrading/AAPL",
            headers={"Authorization": f"Bearer {os.getenv('QUIVER_API_KEY', '')}"},
            timeout=10,
        )
        if resp.status_code == 200:
            console.print("  [green]✓[/green] Quiver API connected")
        elif resp.status_code in (401, 403):
            if resp.status_code == 401:
                errors.append(ApiError(ApiService.QUIVER, "Quiver API key is invalid (401 Unauthorized)"))
            else:
                console.print("  [yellow]?[/yellow] Quiver API responded (check plan/endpoint)")
        else:
            console.print(f"  [yellow]?[/yellow] Quiver API returned {resp.status_code}")
    except requests.RequestException as e:
        errors.append(ApiError(ApiService.QUIVER, f"Quiver API unreachable: {e}"))

    # Finnhub — earnings calendar. Optional: missing key only warns.
    finnhub_key = os.getenv("FINNHUB_API_KEY", "").strip()
    if is_unconfigured("FINNHUB_API_KEY"):
        console.print(
            "  [yellow]?[/yellow] Finnhub API key not set — earnings filter will fail-close"
        )
    else:
        try:
            resp = requests.get(
                "https://finnhub.io/api/v1/calendar/earnings",
                params={"symbol": "AAPL", "token": finnhub_key},
                timeout=10,
            )
            if resp.status_code == 200:
                console.print("  [green]✓[/green] Finnhub API connected")
            elif resp.status_code == 401:
                errors.append(ApiError(ApiService.FINNHUB, "Finnhub API key is invalid (401 Unauthorized)"))
            else:
                console.print(f"  [yellow]?[/yellow] Finnhub API returned {resp.status_code}")
        except requests.RequestException as e:
            errors.append(ApiError(ApiService.FINNHUB, f"Finnhub API unreachable: {e}"))

    return errors
