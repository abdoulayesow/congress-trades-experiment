"""Claude decision engine — prompt building, API call, response parsing.

Handles the full flow: build prompt, call Claude with retry,
parse the structured response, log everything to SQLite.
"""

import json
import logging
import re
import time

import anthropic
from pydantic import ValidationError

from ai.reflection import fetch_historical_context
from core.config import ClaudeConfig
from core.models import (
    ClaudeDecision,
    ClaudeEvaluation,
    PastTradeContext,
    PoliticianRecord,
    SignalFilterSummary,
    TradeAction,
)
from core.prompt_loader import load_prompt
from data.database import log_claude_call

logger = logging.getLogger("captrader")

# Reuse a single client instance across calls (connection pooling)
_client: anthropic.Anthropic | None = None

# Below this trade count a politician's win_rate is statistical noise. The
# v2 prompt template renders the neutral-prior framing for these so Claude
# does not conflate "no data" with "0% performance" (CH-007, 2026-05-12).
MIN_TRACKED_TRADES_FOR_HISTORY = 5


def _get_client() -> anthropic.Anthropic:
    """Return a cached Anthropic client instance."""
    global _client
    if _client is None:
        _client = anthropic.Anthropic()
    return _client


def build_prompt(
    summary: SignalFilterSummary,
    history: list[PastTradeContext],
    config: ClaudeConfig,
) -> str:
    """Build the full Claude decision prompt from signal data and history.

    Loads the versioned template and populates all placeholders.
    Deterministic: same inputs always produce the same prompt.
    """
    template = load_prompt("claude_decision", config.decision_prompt_version)

    signal = summary.signal
    tech = summary.technical
    politician = summary.politician

    # Compute derived booleans for template
    above_ma50 = (
        tech.current_price > tech.sma_50
        if tech and tech.sma_50 is not None
        else False
    )
    ma10_above_ma30 = (
        tech.sma_10 > tech.sma_30
        if tech and tech.sma_10 is not None and tech.sma_30 is not None
        else False
    )

    replacements = {
        "politician_name": signal.politician_name,
        "party": signal.party or "Unknown",
        "state": signal.state or "Unknown",
        "ticker": signal.ticker,
        "transaction_type": signal.transaction_type,
        "amount_range": signal.amount_range or "Unknown",
        "disclosure_date": signal.disclosure_date or "Unknown",
        "transaction_date": signal.transaction_date or "Unknown",
        "convergence_count": str(signal.convergence_count),
        # v1 keys retained — D1 versioning contract requires v1 template stays loadable.
        # politician.win_rate is a fraction in [0, 1]; scale to percent for human display.
        "win_rate": f"{politician.win_rate * 100:.0f}" if politician else "N/A",
        "total_trades": str(politician.total_trades_tracked) if politician else "0",
        "politician_track_record": _format_politician_track_record(politician),
        "current_price": f"{tech.current_price:.2f}" if tech else "N/A",
        "ma_50": f"{tech.sma_50:.2f}" if tech and tech.sma_50 else "N/A",
        "ma50_trend_label": "above" if above_ma50 else "below",
        "ma_crossover_label": "bullish (10 > 30)" if ma10_above_ma30 else "bearish (10 < 30)",
        "rsi": f"{tech.rsi_14:.1f}" if tech and tech.rsi_14 else "N/A",
        "volume_ratio": f"{tech.volume_ratio:.2f}" if tech and tech.volume_ratio else "N/A",
        "atr": f"{tech.atr_14:.2f}" if tech and tech.atr_14 else "N/A",
        "historical_context": _format_historical_context(history),
    }

    prompt = template
    for key, value in replacements.items():
        prompt = prompt.replace(f"{{{key}}}", str(value))

    return prompt


def _format_politician_track_record(politician: PoliticianRecord | None) -> str:
    """Format a politician's track record for the v2 decision prompt.

    Renders neutral-prior framing when the politician is not in the table or
    has fewer than MIN_TRACKED_TRADES_FOR_HISTORY tracked trades. Prevents
    Claude from conflating "no data" with "0% performance" (CH-007).
    """
    if politician is None or politician.total_trades_tracked < MIN_TRACKED_TRADES_FOR_HISTORY:
        return (
            "not yet tracked in our system "
            "(neutral prior — no implied positive or negative signal)"
        )
    return (
        f"{politician.win_rate * 100:.0f}% win rate "
        f"over {politician.total_trades_tracked} tracked trades"
    )


def _format_historical_context(history: list[PastTradeContext]) -> str:
    """Format past trade results for the Historical Context section.

    Returns 'No prior trade history for this signal.' if empty.
    """
    if not history:
        return "No prior trade history for this signal."

    lines = []
    for i, ctx in enumerate(history, 1):
        pnl_str = f"${ctx.realized_pnl:+.2f}" if ctx.realized_pnl is not None else "open"
        entry_str = f"${ctx.entry_price:.2f}" if ctx.entry_price is not None else "N/A"
        lines.append(
            f"{i}. **{ctx.ticker}** ({ctx.politician_name}) — "
            f"{ctx.action} at confidence {ctx.confidence:.2f}, "
            f"entry {entry_str}, "
            f"result: {pnl_str}"
            + (f" — {ctx.reasoning}" if ctx.reasoning else "")
        )
    return "\n".join(lines)


def strip_json_fences(raw: str) -> str:
    """Strip markdown code fences from a JSON response.

    Shared by all Claude response parsers (decision engine, weekly reflection).
    """
    cleaned = raw.strip()
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", cleaned, re.DOTALL)
    return fence_match.group(1).strip() if fence_match else cleaned


def _parse_claude_response(raw_response: str) -> ClaudeDecision | None:
    """Parse Claude's JSON response into a ClaudeDecision.

    Handles JSON wrapped in markdown code fences.
    Returns None if parsing fails.
    """
    cleaned = strip_json_fences(raw_response)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        logger.warning("Claude response is not valid JSON: %s", raw_response[:200])
        return None

    try:
        return ClaudeDecision(**data)
    except ValidationError as e:
        logger.warning("Claude response failed validation: %s", e)
        logger.debug("Raw response: %s", raw_response)
        return None


def call_claude(
    prompt: str,
    config: ClaudeConfig,
) -> tuple[ClaudeDecision | None, dict]:
    """Call Claude API with retry and timeout.

    Returns:
        (decision, metadata) where metadata contains response_raw, model,
        tokens_in, tokens_out, latency_ms.
        decision is None if all retries fail or response is unparseable.
    """
    client = _get_client()
    metadata = {
        "response_raw": None,
        "model": config.model,
        "tokens_in": 0,
        "tokens_out": 0,
        "latency_ms": 0,
    }

    last_error = None
    for attempt in range(config.max_retries):
        if attempt > 0:
            wait = 2**attempt  # 2s, 4s
            logger.info("Retrying Claude API call (attempt %d/%d) in %ds",
                        attempt + 1, config.max_retries, wait)
            time.sleep(wait)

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
            metadata.update({
                "response_raw": raw_text,
                "tokens_in": response.usage.input_tokens,
                "tokens_out": response.usage.output_tokens,
                "latency_ms": elapsed_ms,
            })

            decision = _parse_claude_response(raw_text)
            return decision, metadata

        except (
            anthropic.APITimeoutError,
            anthropic.APIConnectionError,
            anthropic.APIStatusError,
        ) as e:
            last_error = e
            logger.warning(
                "Claude API error (attempt %d/%d): %s",
                attempt + 1, config.max_retries, e,
            )

    logger.error("All %d Claude API retries failed. Last error: %s",
                 config.max_retries, last_error)
    return None, metadata


def evaluate_signal(
    summary: SignalFilterSummary,
    config: ClaudeConfig,
) -> ClaudeEvaluation | None:
    """Top-level: build prompt, call Claude, log to DB, return the evaluation.

    Returns None if:
    - Claude is unreachable
    - Response is unparseable
    - Action is not BUY
    - Confidence is below threshold

    Logs the full prompt and response to claude_logs table, and carries that
    row's id back on the ClaudeEvaluation so the caller can persist the
    decision→trade link (Critical Rule 3).
    """
    signal = summary.signal
    if signal.signal_id is None:
        logger.error("Cannot evaluate signal without signal_id")
        return None

    # Reflection Layer 1: fetch historical context
    history = fetch_historical_context(signal.ticker, signal.politician_name)

    # Build deterministic prompt
    prompt = build_prompt(summary, history, config)

    # Call Claude
    decision, metadata = call_claude(prompt, config)

    # Log to DB (always, even on failure)
    claude_log_id = log_claude_call(
        signal_id=signal.signal_id,
        prompt_version=config.decision_prompt_version,
        prompt_text=prompt,
        response_raw=metadata["response_raw"],
        decision=decision,
        model=metadata["model"],
        tokens_in=metadata["tokens_in"],
        tokens_out=metadata["tokens_out"],
        latency_ms=metadata["latency_ms"],
    )

    if decision is None:
        logger.warning("No valid decision for %s — skipping signal", signal.ticker)
        return None

    # Action gate
    if decision.action != TradeAction.BUY:
        logger.info(
            "Claude decision for %s: %s — not proceeding",
            signal.ticker, decision.action,
        )
        return None

    # Confidence gate
    if decision.confidence < config.confidence_threshold:
        logger.info(
            "Claude BUY for %s below threshold (%.2f < %.2f) — not proceeding",
            signal.ticker, decision.confidence, config.confidence_threshold,
        )
        return None

    logger.info(
        "Claude recommends BUY %s (confidence=%.2f, stop=%.1f%%, claude_log_id=%s)",
        signal.ticker, decision.confidence, decision.suggested_stop_pct,
        claude_log_id,
    )
    return ClaudeEvaluation(decision=decision, claude_log_id=claude_log_id)
