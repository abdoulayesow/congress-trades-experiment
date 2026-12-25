"""Technical indicator calculations and filter checks.

Implements S3.2 (trend), S3.3 (RSI), S3.4 (volume), S3.5 (ATR),
S3.6 (earnings wrapper), and S3.7 (filter summary orchestration).
"""

import logging

import pandas as pd
import pandas_ta as ta

from core.config import TechnicalConfig
from core.models import (
    CongressSignal,
    EarningsOutcome,
    FilterResult,
    PoliticianRecord,
    SignalFilterSummary,
    TechnicalSnapshot,
)
from data.database import get_db
from data.market import check_earnings_proximity

logger = logging.getLogger("captrader")


def calculate_indicators(
    df: pd.DataFrame,
    ticker: str,
    config: TechnicalConfig,
) -> TechnicalSnapshot:
    """Calculate all technical indicators from a price DataFrame.

    Uses pandas_ta for SMA, RSI, ATR calculations.
    Returns a TechnicalSnapshot with all indicator values populated.
    """
    close = df["close"]
    current_price = float(close.iloc[-1])

    # SMAs
    sma_50 = ta.sma(close, length=config.ma_trend_period)
    sma_10 = ta.sma(close, length=config.ma_momentum_fast)
    sma_30 = ta.sma(close, length=config.ma_momentum_slow)

    # RSI
    rsi = ta.rsi(close, length=config.rsi_period)

    # Volume
    volume = df["volume"]
    volume_current = float(volume.iloc[-1]) if len(volume) > 0 else None
    volume_avg_20 = float(volume.tail(20).mean()) if len(volume) >= 20 else None
    volume_ratio = None
    if volume_current is not None and volume_avg_20 and volume_avg_20 > 0:
        volume_ratio = volume_current / volume_avg_20

    # ATR
    atr = ta.atr(df["high"], df["low"], close, length=config.atr_period)

    return TechnicalSnapshot(
        ticker=ticker,
        current_price=current_price,
        sma_50=float(sma_50.iloc[-1]) if sma_50 is not None and not sma_50.empty and pd.notna(sma_50.iloc[-1]) else None,
        sma_10=float(sma_10.iloc[-1]) if sma_10 is not None and not sma_10.empty and pd.notna(sma_10.iloc[-1]) else None,
        sma_30=float(sma_30.iloc[-1]) if sma_30 is not None and not sma_30.empty and pd.notna(sma_30.iloc[-1]) else None,
        rsi_14=float(rsi.iloc[-1]) if rsi is not None and not rsi.empty and pd.notna(rsi.iloc[-1]) else None,
        volume_current=volume_current,
        volume_avg_20=volume_avg_20,
        volume_ratio=volume_ratio,
        atr_14=float(atr.iloc[-1]) if atr is not None and not atr.empty and pd.notna(atr.iloc[-1]) else None,
    )


def check_trend(
    snapshot: TechnicalSnapshot,
    signal_id: int,
    config: TechnicalConfig,
) -> FilterResult:
    """Check price > SMA-50 and SMA-10 > SMA-30 (S3.2).

    Both conditions must pass. Returns FilterResult with filter_name='trend'.
    """
    if snapshot.sma_50 is None or snapshot.sma_10 is None or snapshot.sma_30 is None:
        return FilterResult(
            signal_id=signal_id,
            filter_name="trend",
            passed=False,
            value="insufficient data",
            threshold=f"price > SMA-{config.ma_trend_period}, SMA-{config.ma_momentum_fast} > SMA-{config.ma_momentum_slow}",
        )

    above_trend = snapshot.current_price > snapshot.sma_50
    momentum_ok = snapshot.sma_10 > snapshot.sma_30
    passed = above_trend and momentum_ok

    return FilterResult(
        signal_id=signal_id,
        filter_name="trend",
        passed=passed,
        value=f"price={snapshot.current_price:.2f}, SMA50={snapshot.sma_50:.2f}, SMA10={snapshot.sma_10:.2f}, SMA30={snapshot.sma_30:.2f}",
        threshold=f"price > SMA-{config.ma_trend_period}, SMA-{config.ma_momentum_fast} > SMA-{config.ma_momentum_slow}",
    )


def check_rsi(
    snapshot: TechnicalSnapshot,
    signal_id: int,
    config: TechnicalConfig,
) -> FilterResult:
    """Check RSI is within configured bounds (S3.3)."""
    if snapshot.rsi_14 is None:
        return FilterResult(
            signal_id=signal_id,
            filter_name="rsi",
            passed=False,
            value="insufficient data",
            threshold=f"{config.rsi_lower}-{config.rsi_upper}",
        )

    passed = config.rsi_lower <= snapshot.rsi_14 <= config.rsi_upper

    return FilterResult(
        signal_id=signal_id,
        filter_name="rsi",
        passed=passed,
        value=f"RSI={snapshot.rsi_14:.1f}",
        threshold=f"{config.rsi_lower}-{config.rsi_upper}",
    )


def check_volume(
    snapshot: TechnicalSnapshot,
    signal_id: int,
    config: TechnicalConfig,
) -> FilterResult:
    """Check volume ratio >= minimum (S3.4)."""
    if snapshot.volume_ratio is None:
        return FilterResult(
            signal_id=signal_id,
            filter_name="volume",
            passed=False,
            value="insufficient data",
            threshold=f">= {config.volume_ratio_min}x",
        )

    passed = snapshot.volume_ratio >= config.volume_ratio_min

    return FilterResult(
        signal_id=signal_id,
        filter_name="volume",
        passed=passed,
        value=f"ratio={snapshot.volume_ratio:.2f}x",
        threshold=f">= {config.volume_ratio_min}x",
    )


def check_atr(
    snapshot: TechnicalSnapshot,
    signal_id: int,
) -> FilterResult:
    """ATR calculation — always passes, value used downstream for sizing (S3.5)."""
    return FilterResult(
        signal_id=signal_id,
        filter_name="atr",
        passed=True,
        value=f"ATR={snapshot.atr_14:.2f}" if snapshot.atr_14 is not None else "insufficient data",
    )


def check_earnings(
    ticker: str,
    signal_id: int,
    config: TechnicalConfig,
) -> FilterResult:
    """Wrap earnings proximity check as a filter result (S3.6).

    Fails closed on anything but a confirmed out-of-window date (CH-009,
    CLAUDE.md rule 5). V1 preserves that behaviour exactly and only makes the
    reason legible: "unavailable" previously covered both a Finnhub failure
    and a clean "no print scheduled", so the cost of failing closed could not
    be attributed. The threshold string now says calendar days, which is what
    data/market.py has always computed.
    """
    outcome, earnings_date = check_earnings_proximity(
        ticker, blackout_days=config.earnings_blackout_days
    )
    threshold = f"{config.earnings_blackout_days} calendar days"

    # Default deny. Only a confirmed out-of-window date passes; anything else
    # — including an outcome this function has never heard of — fails. Written
    # as allow-list rather than deny-list on purpose: a deny-list lets a new
    # or unexpected enum member fall through to "pass", which is the exact
    # fail-open shape Critical Rule 5 exists to prevent.
    if outcome is EarningsOutcome.OUTSIDE:
        return FilterResult(
            signal_id=signal_id,
            filter_name="earnings",
            passed=True,
            value=f"next earnings {earnings_date}",
            threshold=threshold,
        )

    fail_values = {
        EarningsOutcome.WITHIN: f"earnings on {earnings_date}",
        EarningsOutcome.NONE_SCHEDULED: "none_scheduled",
        EarningsOutcome.UNKNOWN: "unavailable",
    }
    return FilterResult(
        signal_id=signal_id,
        filter_name="earnings",
        passed=False,
        value=fail_values.get(outcome, "unavailable"),
        threshold=threshold,
    )


def store_filter_results(results: list[FilterResult]) -> None:
    """Append filter results — every evaluation is kept (CH-024).

    Deliberately NOT idempotent per (signal_id, filter_name). A signal
    re-evaluated on a later scan produces a new row rather than overwriting
    the old one, because "this signal failed the volume filter on Monday and
    passed on Thursday" is exactly the funnel history the review needed and
    could not recover. Readers take the latest row per filter.
    """
    with get_db() as conn:
        conn.executemany(
            """INSERT INTO filter_results
               (signal_id, filter_name, passed, value, threshold)
               VALUES (?, ?, ?, ?, ?)""",
            [
                (r.signal_id, r.filter_name, 1 if r.passed else 0, r.value, r.threshold)
                for r in results
            ],
        )


def run_all_filters(
    signal: CongressSignal,
    df: pd.DataFrame,
    config: TechnicalConfig,
    politician: PoliticianRecord | None = None,
) -> SignalFilterSummary:
    """Run all technical filters and produce a structured summary (S3.7).

    1. Calculate indicators from df
    2. Run each filter check
    3. Store every FilterResult to the filter_results table
    4. Return SignalFilterSummary with all_passed reflecting AND of all filters
    """
    signal_id = signal.signal_id
    if signal_id is None:
        raise ValueError("Signal must be stored (signal_id set) before running filters")

    # Calculate all indicators
    snapshot = calculate_indicators(df, signal.ticker, config)

    # Run all filter checks
    filters = [
        check_trend(snapshot, signal_id, config),
        check_rsi(snapshot, signal_id, config),
        check_volume(snapshot, signal_id, config),
        check_atr(snapshot, signal_id),
        check_earnings(signal.ticker, signal_id, config),
    ]

    # Determine overall pass (ATR always passes, so exclude from gate logic)
    gate_filters = [f for f in filters if f.filter_name != "atr"]
    all_passed = all(f.passed for f in gate_filters)

    # Store all results to DB
    store_filter_results(filters)

    # Log summary
    passed_names = [f.filter_name for f in filters if f.passed]
    failed_names = [f.filter_name for f in filters if not f.passed]
    logger.info(
        "Filter summary for %s (signal_id=%d): %s | passed=%s, failed=%s",
        signal.ticker,
        signal_id,
        "PASSED" if all_passed else "REJECTED",
        passed_names,
        failed_names,
    )

    return SignalFilterSummary(
        signal=signal,
        technical=snapshot,
        filters=filters,
        all_passed=all_passed,
        politician=politician,
    )
