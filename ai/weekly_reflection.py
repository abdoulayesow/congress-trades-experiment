"""Reflection Layer 3 — weekly meta-reflection from Claude.

Runs once per week (Sunday evening or last trading day). Gathers
5 trading days of data, sends to Claude with a structured prompt,
and stores the result. Cost-capped at $2/week.

S10.1 acceptance criteria:
- 3 patterns detected, 3 strengths, 1 attention area
- Written to reflections table with type "weekly"
- Displayed in Monday's daily summary
- Aborts if cost exceeds $2/week
"""

import json
import logging
import time

import anthropic
from pydantic import ValidationError

from ai.claude_engine import _get_client, strip_json_fences
from core.config import ClaudeConfig
from core.models import WeeklyReflection
from core.prompt_loader import load_prompt
from data.database import create_reflection, get_system_state, set_system_state

logger = logging.getLogger("captrader")

# Cost per million tokens (Opus 4.7 pricing — verify against current Anthropic pricing)
_INPUT_COST_PER_MTOK = 15.0
_OUTPUT_COST_PER_MTOK = 75.0
_DEFAULT_COST_CAP_USD = 2.0


def _estimate_cost(tokens_in: int, tokens_out: int) -> float:
    """Estimate cost in USD from token counts."""
    return (tokens_in / 1_000_000) * _INPUT_COST_PER_MTOK + \
           (tokens_out / 1_000_000) * _OUTPUT_COST_PER_MTOK


def _check_weekly_cost_cap(estimated_tokens_in: int) -> bool:
    """Check if making this call would exceed the weekly cost cap.

    Uses stored weekly cost plus estimated cost of this call.
    Returns True if within cap, False if would exceed.
    """
    current_cost = float(get_system_state("weekly_reflection_cost_usd") or "0")
    estimated = _estimate_cost(estimated_tokens_in, 500)  # ~500 output tokens typical
    return (current_cost + estimated) <= _DEFAULT_COST_CAP_USD


def _update_weekly_cost(tokens_in: int, tokens_out: int) -> float:
    """Add this call's cost to the weekly running total. Returns new total."""
    cost = _estimate_cost(tokens_in, tokens_out)
    current = float(get_system_state("weekly_reflection_cost_usd") or "0")
    new_total = current + cost
    set_system_state("weekly_reflection_cost_usd", f"{new_total:.6f}")
    return new_total


def reset_weekly_cost() -> None:
    """Reset the weekly cost counter. Called at the start of each week."""
    set_system_state("weekly_reflection_cost_usd", "0")


# ---------------------------------------------------------------------------
# Data gathering
# ---------------------------------------------------------------------------


def gather_weekly_data() -> dict:
    """Gather the last 5 trading days of data for the weekly prompt.

    Returns a dict with keys matching prompt template placeholders.
    """
    from datetime import datetime, timedelta, timezone
    from data.database import (
        get_open_position_count,
        get_weekly_funnel_counts,
        get_weekly_signal_count,
        get_weekly_trades,
    )

    # Query window: last 7 calendar days (covers 5 trading days)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%d")

    signal_count = get_weekly_signal_count(cutoff)
    trades = get_weekly_trades(cutoff)
    closed = [t for t in trades if t["status"] == "closed"]
    week_pnl = sum(t["realized_pnl"] or 0 for t in closed)
    open_count = get_open_position_count()
    funnel = get_weekly_funnel_counts(cutoff)
    funnel_summary = (
        f"Signals: {funnel['signals']} -> "
        f"Screening passed: {funnel['screening_passed']} -> "
        f"Technical passed: {funnel['technical_passed']} -> "
        f"Claude BUY: {funnel['claude_buy']} -> "
        f"Trades placed: {len(trades)}"
    )

    # Format for prompt
    signals_summary = f"{signal_count} signals processed this week"

    if trades:
        trade_lines = []
        for t in trades:
            pnl_str = f"P&L: ${t['realized_pnl']:+.2f}" if t["realized_pnl"] else f"status: {t['status']}"
            trade_lines.append(
                f"- {t['ticker']}: {t['quantity']} shares at ${t['fill_price'] or 0:.2f} ({pnl_str})"
            )
        trades_summary = "\n".join(trade_lines)
    else:
        trades_summary = "No trades executed this week"

    if closed:
        closed_lines = []
        for c in closed:
            closed_lines.append(
                f"- {c['ticker']}: P&L ${c['realized_pnl'] or 0:+.2f} "
                f"(opened {c['opened_at'] or 'N/A'}, closed {c['closed_at'] or 'N/A'})"
            )
        closed_summary = "\n".join(closed_lines)
    else:
        closed_summary = "No positions closed this week"

    return {
        "signals_summary": signals_summary,
        "funnel_summary": funnel_summary,
        "trades_summary": trades_summary,
        "closed_positions_summary": closed_summary,
        "week_pnl": f"${week_pnl:+,.2f}",
        "open_positions_count": str(open_count),
        "portfolio_heat_pct": "N/A",  # computed at runtime, not stored
        "drawdown_pct": "N/A",
    }


# ---------------------------------------------------------------------------
# Prompt building + Claude call
# ---------------------------------------------------------------------------


def build_weekly_prompt(data: dict, config: ClaudeConfig) -> str:
    """Populate the weekly reflection prompt template with data."""
    template = load_prompt("claude_weekly_reflection", config.reflection_prompt_version)

    prompt = template
    for key, value in data.items():
        prompt = prompt.replace(f"{{{key}}}", str(value))

    return prompt


def _parse_weekly_response(raw: str) -> WeeklyReflection | None:
    """Parse Claude's JSON response into a WeeklyReflection model."""
    cleaned = strip_json_fences(raw)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("Weekly reflection response is not valid JSON: %s", raw[:200])
        return None

    try:
        return WeeklyReflection(**data)
    except ValidationError as e:
        logger.warning("Weekly reflection response failed validation: %s", e)
        return None


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------


def generate_weekly_reflection(config: ClaudeConfig) -> WeeklyReflection | None:
    """Generate and store a weekly meta-reflection.

    Gathers data, checks cost cap, calls Claude, parses response,
    and stores to the reflections table.
    """
    logger.info("Starting weekly meta-reflection (Layer 3)")

    # Gather data
    data = gather_weekly_data()

    # Build prompt
    prompt = build_weekly_prompt(data, config)

    # Estimate tokens and check cost cap
    estimated_tokens = len(prompt) // 4  # rough estimate
    if not _check_weekly_cost_cap(estimated_tokens):
        logger.warning("Weekly reflection aborted — cost cap ($%.2f) would be exceeded",
                        _DEFAULT_COST_CAP_USD)
        return None

    # Call Claude (reuse cached client from claude_engine)
    client = _get_client()
    try:
        start = time.monotonic()
        response = client.messages.create(
            model=config.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            timeout=config.api_timeout_seconds,
        )
        elapsed_ms = int((time.monotonic() - start) * 1000)

        raw_text = response.content[0].text
        tokens_in = response.usage.input_tokens
        tokens_out = response.usage.output_tokens

        # Update cost tracking
        total_cost = _update_weekly_cost(tokens_in, tokens_out)
        logger.info(
            "Weekly reflection Claude call: %d in / %d out tokens, $%.4f (weekly total: $%.4f), latency=%dms",
            tokens_in, tokens_out, _estimate_cost(tokens_in, tokens_out), total_cost, elapsed_ms,
        )

    except (anthropic.APITimeoutError, anthropic.APIConnectionError, anthropic.APIStatusError) as e:
        logger.error("Weekly reflection Claude call failed: %s", e)
        return None

    # Parse response
    reflection = _parse_weekly_response(raw_text)
    if reflection is None:
        logger.warning("Failed to parse weekly reflection response")
        return None

    # Add cost info
    reflection.cost_usd = _estimate_cost(tokens_in, tokens_out)
    from datetime import datetime, timezone
    reflection.week_ending = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Store to DB
    content = _format_weekly_reflection(reflection)
    create_reflection(
        trade_id=None,
        reflection_type="weekly",
        content=content,
        prompt_version=config.reflection_prompt_version,
    )

    logger.info("Weekly reflection stored (patterns=%d, cost=$%.4f)",
                len(reflection.patterns_detected), reflection.cost_usd)

    return reflection


def _format_weekly_reflection(reflection: WeeklyReflection) -> str:
    """Format the weekly reflection as readable text for DB storage."""
    patterns = "\n".join(f"- {p}" for p in reflection.patterns_detected) or "None detected"
    strengths = "\n".join(f"- {s}" for s in reflection.strengths_observed) or "None observed"
    concerns = "\n".join(f"- {c}" for c in reflection.concerns) or "None"

    return (
        f"## Weekly Reflection — {reflection.week_ending}\n\n"
        f"**Patterns Detected:**\n{patterns}\n\n"
        f"**Strengths Observed:**\n{strengths}\n\n"
        f"**Concerns:**\n{concerns}\n\n"
        f"**Attention Area:** {reflection.attention_area}\n\n"
        f"**Summary:** {reflection.summary}\n\n"
        f"_Cost: ${reflection.cost_usd:.4f}_"
    )


def get_latest_weekly_reflection() -> str | None:
    """Fetch the most recent weekly reflection content for display in daily summary."""
    from data.database import get_latest_reflection_by_type
    return get_latest_reflection_by_type("weekly")
