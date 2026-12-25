"""Reflection Layer 2 — post-trade reflection on closed positions.

Generates a template-based reflection when a position closes.
MVP uses deterministic templates; can be upgraded to Claude call later.
"""

import logging
from datetime import datetime

from core.config import ClaudeConfig
from core.models import PostTradeReflection, TradeRecord
from data.database import create_reflection, get_trade_with_context

logger = logging.getLogger("captrader")


def generate_post_trade_reflection(
    trade: TradeRecord,
    config: ClaudeConfig,
) -> PostTradeReflection | None:
    """Generate and store a post-trade reflection for a closed position.

    Uses template-based generation for MVP. Fetches the full decision
    chain from DB to build the reflection context.

    Returns the PostTradeReflection model, or None if context is unavailable.
    """
    if trade.trade_id is None:
        logger.error("Cannot generate reflection without trade_id")
        return None

    # Fetch full context (signal + Claude decision)
    context = get_trade_with_context(trade.trade_id)
    if not context:
        logger.warning(
            "No context found for trade %d — skipping reflection", trade.trade_id,
        )
        return None

    # Build reflection components
    thesis = _build_thesis(context)
    price_action = _build_price_action(trade)
    time_held = _calculate_time_held(trade.opened_at, trade.closed_at)
    pnl = trade.realized_pnl or 0.0
    post_mortem = _build_post_mortem(trade, context, time_held)

    reflection = PostTradeReflection(
        trade_id=trade.trade_id,
        ticker=trade.ticker,
        thesis=thesis,
        price_action_summary=price_action,
        pnl=pnl,
        time_held_days=time_held,
        post_mortem=post_mortem,
    )

    # Store to DB
    reflection_text = _format_reflection_text(reflection)
    create_reflection(
        trade_id=trade.trade_id,
        reflection_type="post_trade",
        content=reflection_text,
        prompt_version=config.reflection_prompt_version,
    )

    logger.info(
        "Reflection generated for %s (trade_id=%d, P&L=$%.2f)",
        trade.ticker, trade.trade_id, pnl,
    )
    return reflection


def _build_thesis(context: dict) -> str:
    """Extract the original thesis from Claude's reasoning.

    A missing decision chain is logged as an ERROR rather than silently
    rendered as prose. Between 2026-04-14 and 2026-08-01 this degraded
    quietly, so 3 of the system's 4 completed cycles produced reflections
    reading "Claude recommended None" and nobody noticed the learning loop
    was running on empty inputs (Critical Rule 3).
    """
    reasoning = context.get("claude_reasoning")
    if not reasoning:
        logger.error(
            "TRACEABILITY: no Claude reasoning for this trade — "
            "trades.claude_log_id is NULL or unresolvable. "
            "Reflection is being generated on empty inputs.",
        )
        reasoning = "No Claude reasoning recorded"

    politician = context.get("politician_name", "Unknown")
    action = context.get("claude_action", "Unknown")
    confidence = context.get("claude_confidence")

    confidence_str = f" at {confidence:.0%} confidence" if confidence else ""
    return (
        f"Claude recommended {action}{confidence_str} based on "
        f"{politician}'s congress trade. Reasoning: {reasoning}"
    )


def _build_price_action(trade: TradeRecord) -> str:
    """Summarize the price action from entry to exit."""
    entry = trade.fill_price or trade.entry_price
    exit_price = trade.close_price

    if exit_price is None:
        return f"Entered at ${entry:.2f}. Exit price not recorded."

    change_pct = ((exit_price - entry) / entry) * 100
    direction = "rose" if change_pct > 0 else "fell"

    return (
        f"Entered at ${entry:.2f}, exited at ${exit_price:.2f}. "
        f"Price {direction} {abs(change_pct):.1f}%."
    )


def _calculate_time_held(opened_at: str | None, closed_at: str | None) -> int:
    """Calculate days held from opened_at to closed_at."""
    if not opened_at or not closed_at:
        return 0

    try:
        opened = datetime.fromisoformat(opened_at)
        closed = datetime.fromisoformat(closed_at)
        return max((closed - opened).days, 0)
    except (ValueError, TypeError):
        return 0


def _build_post_mortem(trade: TradeRecord, context: dict, time_held: int) -> str:
    """Generate a template-based post-mortem analysis."""
    pnl = trade.realized_pnl or 0.0
    entry = trade.fill_price or trade.entry_price
    exit_price = trade.close_price or 0.0

    if pnl > 0:
        outcome = "profitable"
        assessment = (
            f"The trailing stop allowed the position to capture a "
            f"${pnl:.2f} gain over {time_held} day(s)."
        )
    elif pnl == 0:
        outcome = "breakeven"
        assessment = f"The position was closed at breakeven after {time_held} day(s)."
    else:
        outcome = "stopped out at a loss"
        assessment = (
            f"The trailing stop triggered at ${exit_price:.2f}, "
            f"resulting in a ${abs(pnl):.2f} loss after {time_held} day(s)."
        )

    risk_notes = context.get("claude_risk_notes", "")
    risk_line = f" Risk notes at entry: {risk_notes}" if risk_notes else ""

    return f"Trade was {outcome}. {assessment}{risk_line}"


def _format_reflection_text(reflection: PostTradeReflection) -> str:
    """Format the reflection as readable text for DB storage."""
    return (
        f"## Post-Trade Reflection: {reflection.ticker}\n\n"
        f"**Thesis:** {reflection.thesis}\n\n"
        f"**Price Action:** {reflection.price_action_summary}\n\n"
        f"**P&L:** ${reflection.pnl:+,.2f}\n"
        f"**Time Held:** {reflection.time_held_days} day(s)\n\n"
        f"**Post-Mortem:** {reflection.post_mortem}"
    )
