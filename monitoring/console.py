"""Rich console output — trade alerts and daily summaries.

Provides color-coded banners for trade events and a formatted
daily summary table. Also writes daily summary to log file.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.models import DailySummary, DrawdownLevel, DrawdownStatus

if TYPE_CHECKING:
    from core.config import CapTraderConfig

logger = logging.getLogger("captrader")

_console = Console()
_DAILY_LOG_PATH = Path("logs") / "daily_summary.log"


# ---------------------------------------------------------------------------
# S8.3 — Trade alerts
# ---------------------------------------------------------------------------


def alert_buy(
    ticker: str,
    shares: int,
    price: float,
    stop_level: float,
    confidence: float,
    reasoning: str,
) -> None:
    """Green banner for a successful buy execution."""
    content = (
        f"[bold]{ticker}[/bold] x{shares} @ ${price:.2f}\n"
        f"Stop: ${stop_level:.2f}  |  Confidence: {confidence:.0%}\n"
        f"{reasoning[:120]}"
    )
    _console.print(Panel(content, title="BUY EXECUTED", border_style="green", expand=False))


def alert_stop_triggered(
    ticker: str,
    entry_price: float,
    exit_price: float,
    pnl: float,
    time_held: str,
) -> None:
    """Yellow banner when a trailing stop fires."""
    pnl_color = "green" if pnl >= 0 else "red"
    content = (
        f"[bold]{ticker}[/bold]\n"
        f"Entry: ${entry_price:.2f}  ->  Exit: ${exit_price:.2f}\n"
        f"P&L: [{pnl_color}]${pnl:+,.2f}[/{pnl_color}]  |  Held: {time_held}"
    )
    _console.print(Panel(content, title="STOP TRIGGERED", border_style="yellow", expand=False))


def alert_error(context: str, error_message: str) -> None:
    """Red banner for errors requiring operator attention."""
    content = f"[bold]{context}[/bold]\n{error_message}"
    _console.print(Panel(content, title="ERROR", border_style="red", expand=False))


# ---------------------------------------------------------------------------
# S9.1 — Drawdown alerts
# ---------------------------------------------------------------------------


_DRAWDOWN_STYLES = {
    DrawdownLevel.WARNING: ("yellow bold", "DRAWDOWN WARNING", "yellow"),
    DrawdownLevel.CRITICAL: ("red bold", "DRAWDOWN CRITICAL", "red"),
    DrawdownLevel.HALT: ("red bold", "TRADING HALTED", "red bold"),
}


_DRAWDOWN_COLOR = {
    DrawdownLevel.OK: "green",
    DrawdownLevel.WARNING: "yellow",
    DrawdownLevel.CRITICAL: "red",
    DrawdownLevel.HALT: "red bold",
}


def _drawdown_color(level: DrawdownLevel) -> str:
    """Rich color tag for a drawdown level. Falls back to white on unknown."""
    return _DRAWDOWN_COLOR.get(level, "white")


def _alert_drawdown(
    equity: float,
    hwm: float,
    drawdown_pct: float,
    level: DrawdownLevel,
) -> None:
    """Unified drawdown alert banner. Style varies by severity level."""
    color, title, border = _DRAWDOWN_STYLES[level]
    content = (
        f"Equity: [bold]${equity:,.2f}[/bold]  |  "
        f"High-water mark: ${hwm:,.2f}\n"
        f"Drawdown: [{color}]{drawdown_pct:.1f}%[/{color}]"
    )
    if level == DrawdownLevel.HALT:
        content += "\n\n[red bold]NO NEW TRADES — halt persists until manually cleared[/red bold]"
    _console.print(Panel(content, title=title, border_style=border, expand=False))


def alert_drawdown_warning(equity: float, hwm: float, drawdown_pct: float) -> None:
    """Yellow banner for drawdown warning threshold."""
    _alert_drawdown(equity, hwm, drawdown_pct, DrawdownLevel.WARNING)


def alert_drawdown_critical(equity: float, hwm: float, drawdown_pct: float) -> None:
    """Red banner for drawdown critical threshold."""
    _alert_drawdown(equity, hwm, drawdown_pct, DrawdownLevel.CRITICAL)


def alert_drawdown_halt(equity: float, hwm: float, drawdown_pct: float) -> None:
    """Red bold banner when auto-halt triggers."""
    _alert_drawdown(equity, hwm, drawdown_pct, DrawdownLevel.HALT)


# ---------------------------------------------------------------------------
# S9.2 — Lockout alerts
# ---------------------------------------------------------------------------


def alert_tinker_lockout(reason: str, override_active: bool = False) -> None:
    """Yellow banner when tinker lockout freezes config changes."""
    if override_active:
        content = (
            f"[bold]Tinker Lockout OVERRIDDEN[/bold]\n"
            f"Override file accepted. Config changes allowed.\n"
            f"{reason}"
        )
        _console.print(Panel(content, title="LOCKOUT OVERRIDE", border_style="yellow", expand=False))
    else:
        content = (
            f"[bold]Strategy config changes FROZEN[/bold]\n"
            f"Using last clean config from before drawdown.\n"
            f"{reason}"
        )
        _console.print(Panel(content, title="TINKER LOCKOUT", border_style="yellow", expand=False))


def alert_unprotected_positions(unprotected: list[dict]) -> None:
    """Red banner when a held position has no protective stop.

    The loudest thing the console can say. A position without a stop is
    unbounded downside, and the IBP incident (2026-07-14, 18 days naked) went
    unnoticed precisely because nothing announced it.
    """
    lines = [
        f"{u['ticker']}: {u['uncovered_qty']} of {u['position_qty']} shares "
        f"UNCOVERED (${u['market_value']:,.2f} position)"
        for u in unprotected
    ]
    content = (
        "[bold]POSITION(S) WITHOUT A STOP ORDER[/bold]\n"
        + "\n".join(lines)
        + "\n\nNew entries halted for this cycle."
    )
    _console.print(
        Panel(content, title="UNPROTECTED", border_style="red", expand=False)
    )


def alert_silence_period(days_remaining: int) -> None:
    """Blue informational banner during the 14-day silence period."""
    content = (
        f"[bold]{days_remaining} trading day(s) remaining[/bold]\n"
        f"No strategy changes allowed during the silence period."
    )
    _console.print(Panel(content, title="SILENCE PERIOD", border_style="blue", expand=False))


def _format_rejection_counts(rejection_counts: dict[str, int]) -> str:
    """Format rejection counts into a summary string."""
    total = sum(rejection_counts.values())
    parts = [f"{count} {reason}" for reason, count in rejection_counts.items()]
    return f"{total} trade(s) ({', '.join(parts)})"


# ---------------------------------------------------------------------------
# Startup banner
# ---------------------------------------------------------------------------


def render_startup_banner(
    *,
    paper: bool,
    config: "CapTraderConfig",
    log_level: str,
    open_position_count: int,
    last_scan_at: str | None,
    drawdown: DrawdownStatus | None,
    silence_days_remaining: int | None,
    version: str,
) -> None:
    """Render the multi-field startup banner as a Panel-wrapped Table.

    Pure output. All inputs are pre-collected by the caller; nothing here
    performs I/O. Drawdown and silence-period rows are omitted (not rendered
    as "N/A") when their respective inputs are None.
    """
    mode_text = "[red bold]LIVE[/red bold]" if not paper else "[green]Paper[/green]"
    if not config.execution.enabled:
        mode_text += "  [yellow bold]ENTRIES PAUSED[/yellow bold]"

    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column(style="bold cyan", no_wrap=True)
    table.add_column()

    table.add_row("Mode", mode_text)
    table.add_row("Decision prompt", config.claude.decision_prompt_version)
    table.add_row("Reflection prompt", config.claude.reflection_prompt_version)
    table.add_row("Log level", log_level)
    table.add_row(
        "Scan times",
        f"{', '.join(config.schedule.scan_times)} {config.schedule.timezone}",
    )
    table.add_row("Open positions", str(open_position_count))
    table.add_row("Last scan", last_scan_at or "—")

    if drawdown is not None:
        color = _drawdown_color(drawdown.level)
        drawdown_cell = (
            f"[{color}]{drawdown.drawdown_pct:.1f}%[/{color}] "
            f"(HWM: ${drawdown.high_water_mark:,.2f})"
        )
        if drawdown.is_halted:
            drawdown_cell += "  [red bold]HALTED[/red bold]"
        table.add_row("Drawdown", drawdown_cell)

    if silence_days_remaining is not None:
        table.add_row(
            "Silence period",
            f"{silence_days_remaining} trading day(s) remaining",
        )

    _console.print()
    _console.print(
        Panel(
            table,
            title=f"CapTrader v{version}",
            border_style="green",
            expand=False,
        )
    )
    _console.print("  Press Ctrl+C to stop.\n")


# ---------------------------------------------------------------------------
# Daily summary
# ---------------------------------------------------------------------------


def print_daily_summary(summary: DailySummary) -> None:
    """Print a formatted daily summary to console and log file."""
    pnl_color = "green" if summary.daily_pnl >= 0 else "red"

    # Header
    _console.print()
    _console.print(
        Panel(
            f"Portfolio: [bold]${summary.portfolio_value:,.2f}[/bold]  |  "
            f"Daily P&L: [{pnl_color}]${summary.daily_pnl:+,.2f}[/{pnl_color}]",
            title="DAILY SUMMARY",
            border_style="blue",
        )
    )

    # Open positions table
    if summary.open_positions:
        table = Table(title="Open Positions", show_lines=False)
        table.add_column("Ticker", style="bold")
        table.add_column("Shares", justify="right")
        table.add_column("Entry", justify="right")
        table.add_column("Current", justify="right")
        table.add_column("Unrealized P&L", justify="right")

        for pos in summary.open_positions:
            pos_pnl_style = "green" if pos.unrealized_pnl >= 0 else "red"
            table.add_row(
                pos.ticker,
                str(pos.qty),
                f"${pos.entry_price:.2f}",
                f"${pos.current_price:.2f}",
                f"[{pos_pnl_style}]${pos.unrealized_pnl:+,.2f}[/{pos_pnl_style}]",
            )
        _console.print(table)
    else:
        _console.print("  No open positions.")

    # Stats
    _console.print(f"\n  Signals processed: {summary.signals_processed}")
    _console.print(f"  Trades executed:   {summary.trades_executed}")

    # Rejections
    if summary.signals_rejected:
        _console.print(f"  Signals rejected:  {len(summary.signals_rejected)}")
        for reason in summary.signals_rejected[:5]:
            _console.print(f"    - {reason}")
        if len(summary.signals_rejected) > 5:
            _console.print(f"    ... and {len(summary.signals_rejected) - 5} more")

    if summary.rejection_counts:
        _console.print(f"  Risk blocked:      {_format_rejection_counts(summary.rejection_counts)}")

    _console.print(f"  Risk engine:       {summary.risk_engine_status}")

    if summary.drawdown_status:
        ds = summary.drawdown_status
        color = _drawdown_color(ds.level)
        _console.print(
            f"  Drawdown:          [{color}]{ds.drawdown_pct:.1f}%[/{color}] "
            f"(HWM: ${ds.high_water_mark:,.2f})"
        )
        if ds.is_halted:
            _console.print(f"  [red bold]TRADING HALTED — no new trades until manually cleared[/red bold]")

    if summary.lockout_active:
        _console.print(f"  [yellow]Tinker Lockout ACTIVE — config changes frozen[/yellow]")

    if summary.silence_days_remaining is not None:
        _console.print(
            f"  Silence period:    {summary.silence_days_remaining} trading day(s) remaining"
        )

    _console.print()

    # Write to log file
    _write_daily_log(summary)


def _write_daily_log(summary: DailySummary) -> None:
    """Append a plaintext version of the daily summary to the log file."""
    _DAILY_LOG_PATH.parent.mkdir(exist_ok=True)

    lines = [
        "=" * 60,
        "DAILY SUMMARY",
        f"Portfolio: ${summary.portfolio_value:,.2f}",
        f"Daily P&L: ${summary.daily_pnl:+,.2f}",
        f"Open positions: {len(summary.open_positions)}",
    ]

    for pos in summary.open_positions:
        lines.append(
            f"  {pos.ticker}: {pos.qty} shares, "
            f"entry=${pos.entry_price:.2f}, "
            f"current=${pos.current_price:.2f}, "
            f"P&L=${pos.unrealized_pnl:+,.2f}"
        )

    lines.append(f"Signals processed: {summary.signals_processed}")
    lines.append(f"Trades executed: {summary.trades_executed}")
    lines.append(f"Signals rejected: {len(summary.signals_rejected)}")
    if summary.rejection_counts:
        lines.append(f"Risk blocked: {_format_rejection_counts(summary.rejection_counts)}")
    if summary.drawdown_status:
        ds = summary.drawdown_status
        lines.append(f"Drawdown: {ds.drawdown_pct:.1f}% (HWM: ${ds.high_water_mark:,.2f})")
        if ds.is_halted:
            lines.append("STATUS: TRADING HALTED")
    lines.append(f"Risk engine: {summary.risk_engine_status}")
    lines.extend(["=" * 60, ""])

    with open(_DAILY_LOG_PATH, "a", encoding="utf-8") as f:
        f.write("\n".join(lines))


def is_last_scan_of_day(
    scan_times: list[str],
    current_time_str: str,
) -> bool:
    """Return True if current_time_str matches the last scan time of the day.

    Args:
        scan_times: List of "HH:MM" strings from config.
        current_time_str: Current time as "HH:MM".
    """
    if not scan_times:
        return False
    sorted_times = sorted(scan_times)
    return current_time_str == sorted_times[-1]
