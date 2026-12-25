"""Alpaca broker integration — market buy and trailing stop orders.

Uses alpaca-py. Paper trading is the default. All order results are
returned as OrderResult models — the caller handles DB updates and alerts.
"""

import logging
import os
import time
from collections.abc import Callable

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, OrderStatus, TimeInForce
from alpaca.trading.requests import MarketOrderRequest, TrailingStopOrderRequest

from core.config import ExecutionConfig
from core.models import OrderResult
from core.timeutil import utc_now_iso

logger = logging.getLogger("captrader")

# Reuse a single client instance (same pattern as ai/claude_engine.py)
_trading_client: TradingClient | None = None
_trading_client_paper: bool | None = None


def _get_trading_client(paper: bool = True) -> TradingClient:
    """Return a cached TradingClient instance. Re-creates if paper mode changes."""
    global _trading_client, _trading_client_paper
    if _trading_client is None or _trading_client_paper != paper:
        _trading_client = TradingClient(
            api_key=os.getenv("ALPACA_API_KEY", ""),
            secret_key=os.getenv("ALPACA_SECRET_KEY", ""),
            paper=paper,
        )
        _trading_client_paper = paper
    return _trading_client


def reset_client() -> None:
    """Reset the cached client (for testing or mode switch)."""
    global _trading_client, _trading_client_paper
    _trading_client = None
    _trading_client_paper = None


def get_account_equity(paper: bool = True) -> float:
    """Fetch current account equity from Alpaca.

    Raises on API failure. Callers must wrap in try/except — the previous
    no-throw + 0.0-sentinel design caused silent self-halt via
    `check_drawdown_level(0.0, hwm)` computing 100% drawdown.
    """
    client = _get_trading_client(paper)
    account = client.get_account()
    return float(account.equity)


# ---------------------------------------------------------------------------
# S6.1 — Market buy order
# ---------------------------------------------------------------------------

_FILL_POLL_INTERVAL = 1.0  # seconds between fill checks
_FILL_POLL_TIMEOUT = 60.0  # max seconds to wait for fill


def place_market_buy(
    ticker: str,
    qty: int,
    config: ExecutionConfig,
    paper: bool = True,
    on_submitted: Callable[[str], None] | None = None,
) -> OrderResult:
    """Place a market buy order and wait for fill confirmation.

    Returns OrderResult with fill_price on success, error message on failure.
    Does NOT retry on failure — caller decides how to handle.

    `on_submitted` is invoked with the broker order id the moment the order is
    accepted, BEFORE the fill poll begins. This exists so the id is durable
    even if the poll times out or the process dies mid-wait: without it, a
    still-live order becomes unrecoverable because nothing on our side knows
    its id (the IBP incident, 2026-07-14).
    """
    client = _get_trading_client(paper)

    try:
        request = MarketOrderRequest(
            symbol=ticker,
            qty=qty,
            side=OrderSide.BUY,
            time_in_force=TimeInForce(config.default_time_in_force),
        )
        order = client.submit_order(request)
        logger.info("Market buy submitted: %s x%d (order_id=%s)", ticker, qty, order.id)
    except Exception as e:
        logger.error("Failed to submit market buy for %s: %s", ticker, e)
        return OrderResult(success=False, error=str(e))

    if on_submitted is not None:
        try:
            on_submitted(str(order.id))
        except Exception as e:
            # Never let bookkeeping failure abandon a live order — but say so
            # loudly, because we have just lost the durable link to it.
            logger.error(
                "CRITICAL: failed to persist order_id %s for %s before fill poll: %s",
                order.id, ticker, e,
            )

    # Poll for fill
    return _wait_for_fill(client, str(order.id), ticker)


def extract_fill(order) -> tuple[float | None, int | None, str]:
    """Read (fill_price, filled_qty, filled_at) off an Alpaca order.

    Returns None for price/qty when the broker did not report them so each
    caller can apply its own fallback — they differ deliberately: the buy path
    treats a missing price as failure, the reconciler falls back to the trade
    row, the stop-detection path to 0.0. `filled_at` defaults to now, because
    an unreported fill time is a clock detail, not a data gap.
    """
    fill_price = float(order.filled_avg_price) if order.filled_avg_price else None
    filled_qty = int(float(order.filled_qty)) if order.filled_qty else None
    filled_at = order.filled_at.isoformat() if order.filled_at else utc_now_iso()
    return fill_price, filled_qty, filled_at


def _wait_for_fill(client: TradingClient, order_id: str, ticker: str) -> OrderResult:
    """Poll order status until filled or timeout."""
    deadline = time.monotonic() + _FILL_POLL_TIMEOUT

    while time.monotonic() < deadline:
        try:
            order = client.get_order_by_id(order_id)
        except Exception as e:
            logger.warning("Error polling order %s: %s", order_id, e)
            time.sleep(_FILL_POLL_INTERVAL)
            continue

        if order.status == OrderStatus.FILLED:
            fill_price, filled_qty, _ = extract_fill(order)
            logger.info(
                "Order filled: %s x%s at $%s (order_id=%s)",
                ticker, filled_qty, fill_price, order_id,
            )
            return OrderResult(
                success=True,
                order_id=order_id,
                fill_price=fill_price,
                filled_qty=filled_qty,
            )

        if order.status in (
            OrderStatus.CANCELED,
            OrderStatus.EXPIRED,
            OrderStatus.REJECTED,
        ):
            # A terminal status with shares filled is a FILL, not a failure.
            # A `day` market order can partially fill and then cancel at the
            # close, reporting canceled with filled_qty > 0. Treating that as
            # failure would leave real shares held with no stop — the exact
            # IBP shape this path exists to prevent.
            fill_price, filled_qty, _ = extract_fill(order)
            if filled_qty:
                logger.error(
                    "PARTIAL FILL: %s %s with %d share(s) filled at $%s "
                    "(order_id=%s) — treating as a fill so a stop is placed",
                    ticker, order.status.value, filled_qty, fill_price, order_id,
                )
                return OrderResult(
                    success=True,
                    order_id=order_id,
                    fill_price=fill_price,
                    filled_qty=filled_qty,
                )

            msg = f"Order {order.status.value} for {ticker} (order_id={order_id})"
            logger.error(msg)
            return OrderResult(success=False, order_id=order_id, error=msg)

        time.sleep(_FILL_POLL_INTERVAL)

    # The order is still live at the broker. We do not know the outcome, and
    # saying "failed" here would be a claim we cannot support — it is what let
    # IBP fill unnoticed and sit without a stop for 18 days. Flag it as
    # indeterminate and let the reconciler resolve it against broker truth.
    msg = f"Fill timeout after {_FILL_POLL_TIMEOUT}s for {ticker} (order_id={order_id})"
    logger.error("%s — order still live, marking UNCONFIRMED for reconciliation", msg)
    return OrderResult(success=False, order_id=order_id, error=msg, timed_out=True)


# ---------------------------------------------------------------------------
# S6.2 — Trailing stop sell order
# ---------------------------------------------------------------------------


def place_trailing_stop(
    ticker: str,
    qty: int,
    trail_percent: float,
    config: ExecutionConfig,
    paper: bool = True,
) -> OrderResult:
    """Place a trailing stop sell order (GTC).

    Returns OrderResult with order_id on success.
    On failure, caller must alert prominently — this is a critical failure.
    """
    client = _get_trading_client(paper)

    try:
        request = TrailingStopOrderRequest(
            symbol=ticker,
            qty=qty,
            side=OrderSide.SELL,
            time_in_force=TimeInForce(config.stop_time_in_force),
            trail_percent=trail_percent,
        )
        order = client.submit_order(request)
        logger.info(
            "Trailing stop placed: %s x%d, trail=%.1f%% (order_id=%s)",
            ticker, qty, trail_percent, order.id,
        )
        return OrderResult(success=True, order_id=str(order.id))
    except Exception as e:
        logger.error("CRITICAL: Failed to place trailing stop for %s: %s", ticker, e)
        return OrderResult(success=False, error=str(e))


# ---------------------------------------------------------------------------
# S6.1 + S6.2 combined — Execute a full trade
# ---------------------------------------------------------------------------


def execute_trade(
    ticker: str,
    qty: int,
    trail_pct: float,
    config: ExecutionConfig,
    paper: bool = True,
    on_submitted: Callable[[str], None] | None = None,
) -> tuple[OrderResult, OrderResult | None]:
    """Place a market buy, then immediately place a trailing stop on fill.

    Returns (buy_result, stop_result). stop_result is None if buy failed.
    `on_submitted` is forwarded to place_market_buy so the caller can persist
    the order id before the fill poll starts.
    """
    buy_result = place_market_buy(ticker, qty, config, paper, on_submitted)

    if not buy_result.success:
        logger.warning("Buy failed for %s — no trailing stop placed", ticker)
        return buy_result, None

    stop_result = place_trailing_stop(
        ticker,
        buy_result.filled_qty or qty,
        trail_pct,
        config,
        paper,
    )

    if not stop_result.success:
        logger.error(
            "CRITICAL: Buy filled but trailing stop FAILED for %s. "
            "Operator must set stop manually!", ticker,
        )

    return buy_result, stop_result
