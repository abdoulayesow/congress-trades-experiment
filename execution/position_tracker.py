"""Position tracking — sync, reconcile, and stop detection.

Maintains accurate position records by syncing with Alpaca API
and detecting when trailing stops trigger.
"""

import logging
import math
import os
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

from alpaca.trading.client import TradingClient
from alpaca.trading.enums import OrderSide, OrderStatus, OrderType, QueryOrderStatus
from alpaca.trading.requests import GetOrdersRequest

from core.models import PositionSnapshot, TradeRecord, TradeStatus
from data.database import (
    get_open_trades,
    get_trade_by_id,
    update_trade_close,
    update_trade_status,
)

if TYPE_CHECKING:
    from core.config import ExecutionConfig

logger = logging.getLogger("captrader")

# CH-019: orphan-stop detection thresholds. Module-level constants (not config)
# to keep config surface minimal — see CH-019 "Files deliberately NOT modified".
ORPHAN_AGE_THRESHOLD_MINUTES = 30
CANCEL_ORPHANS_ENV = "CAPTRADER_RECONCILER_CANCEL_ORPHANS"

# CH-050: S6.4 says "check status of all open trailing stop orders via Alpaca
# API"; the exit path below checked exactly one of OrderStatus's eighteen
# members. A GTC order expires at Alpaca at about day 90, and on 2026-10-20 one
# did.
#
# What this does and does not fix, stated precisely because the first version
# of this comment overstated it. The naked position WAS detected and announced:
# `detect_unprotected_positions` compares broker positions against broker
# orders, so the stale row did not blind it, and it logged the condition on all
# six cycles and pushed twice. What was missing is everything before that
# moment — this loop held the dead order in its hand every cycle and never
# looked at its status or its `expires_at`, so nothing warned the operator
# while the stop was still alive, and nothing named which order had died.
#
# This is an ALLOWLIST of what is actually holding protection. A denylist of
# what is dead reports every status it has not thought of as healthy, which
# fails open (Critical Rule 5) — and `replaced`, `suspended`, `stopped` and
# `done_for_day` are exactly the four it would have missed.
_PROTECTING_ORDER_STATUSES = (
    OrderStatus.NEW,
    OrderStatus.ACCEPTED,
    OrderStatus.ACCEPTED_FOR_BIDDING,
    OrderStatus.CALCULATED,
    OrderStatus.HELD,
    OrderStatus.PARTIALLY_FILLED,
    OrderStatus.PENDING_NEW,
    OrderStatus.PENDING_REVIEW,
)
# Deliberately NOT in the allowlist: PENDING_CANCEL and PENDING_REPLACE. Both
# are transitional *towards gone*. Counting them as protection is the one
# fail-open direction left in an otherwise fail-closed list, and a stop that is
# mid-cancellation is not a stop the operator should believe in.

# Expiry lands at a session close (16:00 ET) while cycles run 09:35 and 13:00
# ET, so a cycle N days before expiry always sees N.27 or N.13 days left and an
# N-day window never matches it exactly. Measured against the real
# `core/scheduler.is_market_day` and `_NYSE_HOLIDAYS` for a Friday expiry with
# a holiday inside the window: a 7-day constant delivers 4 notices starting
# 3.27 days out; 10 days delivers 7 starting 9.27 days out, which is a week of
# market days to act in.
STOP_EXPIRY_WARNING_DAYS = 10


def _get_trading_client(paper: bool = True) -> TradingClient:
    """Get client from broker module (avoids duplicate singleton)."""
    from execution.broker import _get_trading_client as get_client
    return get_client(paper)


def extract_fill(order) -> tuple[float | None, int | None, str]:
    """Re-exported from broker so this module has one fill reader."""
    from execution.broker import extract_fill as _extract
    return _extract(order)


# What counts as a protective stop, defined once. Both detectors of the
# stop-coverage invariant consume this: detect_orphan_stops (a stop with no
# position) and detect_unprotected_positions (a position with no stop). They
# were briefly written independently and disagreed on whether a plain STOP
# counted, which would let the same order read as protection to one and as an
# orphan to the other.
_PROTECTIVE_ORDER_TYPES = (OrderType.TRAILING_STOP, OrderType.STOP)

# Orders the bot itself places. detect_orphan_stops CANCELS these under an
# opt-in env var, so it must stay narrower than _PROTECTIVE_ORDER_TYPES: a
# plain STOP counts as protection but is not something the bot created, and
# auto-cancelling an operator's manually-placed stop would be the opposite of
# this module's purpose.
_BOT_PLACED_STOP_TYPES = (OrderType.TRAILING_STOP,)

# Alpaca statuses that end an order's life. Terminal + filled_qty > 0 is a
# partial fill, which is a FILL — never a failure.
_TERMINAL_ORDER_STATUSES = (
    OrderStatus.FILLED,
    OrderStatus.CANCELED,
    OrderStatus.EXPIRED,
    OrderStatus.REJECTED,
)


def fetch_open_stop_orders(
    client: TradingClient,
    order_types: tuple = _PROTECTIVE_ORDER_TYPES,
) -> list:
    """Open SELL stop orders. Raises on broker error.

    `order_types` deliberately differs by caller: coverage detection asks what
    PROTECTS a position (trailing or plain stop), while orphan detection asks
    what the BOT PLACED, because it can cancel what it finds.

    Callers also differ on failure: detect_orphan_stops warns and moves on (a
    missed orphan is harmless), detect_unprotected_positions lets it propagate
    so the pipeline fails closed (a missed naked position is not).
    """
    open_orders = client.get_orders(filter=GetOrdersRequest(status=QueryOrderStatus.OPEN))
    return [
        order
        for order in open_orders
        if getattr(order, "side", None) == OrderSide.SELL
        and getattr(order, "order_type", None) in order_types
    ]


# ---------------------------------------------------------------------------
# S6.3 — Position sync and reconciliation
# ---------------------------------------------------------------------------


def sync_positions_from_alpaca(paper: bool = True) -> list[PositionSnapshot]:
    """Fetch all open positions from Alpaca API.

    Returns a list of PositionSnapshot models.
    Returns empty list if API call fails.
    """
    client = _get_trading_client(paper)

    try:
        positions = client.get_all_positions()
    except Exception as e:
        logger.error("Failed to fetch positions from Alpaca: %s", e)
        return []

    snapshots = []
    for pos in positions:
        snapshots.append(PositionSnapshot(
            ticker=pos.symbol,
            qty=int(pos.qty),
            market_value=float(pos.market_value),
            entry_price=float(pos.avg_entry_price),
            current_price=float(pos.current_price),
            unrealized_pnl=float(pos.unrealized_pl),
        ))

    logger.info("Synced %d position(s) from Alpaca", len(snapshots))
    return snapshots


def reconcile_positions(
    paper: bool = True,
    positions: list[PositionSnapshot] | None = None,
) -> list[str]:
    """Compare Alpaca positions with SQLite open trades.

    Args:
        paper: Whether to use paper trading API.
        positions: Pre-fetched positions to avoid a duplicate API call.

    Returns list of discrepancy descriptions. Empty list = all consistent.
    """
    alpaca_positions = positions if positions is not None else sync_positions_from_alpaca(paper)
    db_trades = get_open_trades()

    alpaca_tickers = {p.ticker for p in alpaca_positions}
    db_tickers = {t["ticker"] for t in db_trades}

    discrepancies = []

    # In DB but not in Alpaca (position may have closed outside the bot)
    for ticker in db_tickers - alpaca_tickers:
        msg = f"Trade in DB but not in Alpaca: {ticker}"
        logger.warning(msg)
        discrepancies.append(msg)

    # In Alpaca but not in DB (position opened outside the bot)
    for ticker in alpaca_tickers - db_tickers:
        msg = f"Position in Alpaca but not in DB: {ticker}"
        logger.warning(msg)
        discrepancies.append(msg)

    # Both exist — compare aggregated DB quantity per ticker against Alpaca.
    # CH-019: aggregate first; per-row iteration falsely reported "Alpaca=146,
    # DB=73" on MRVL's 2-leg position because each row was compared independently.
    alpaca_by_ticker = {p.ticker: p for p in alpaca_positions}
    db_qty_by_ticker: dict[str, int] = {}
    for trade in db_trades:
        db_qty_by_ticker[trade["ticker"]] = (
            db_qty_by_ticker.get(trade["ticker"], 0) + trade["quantity"]
        )
    for ticker in alpaca_tickers & db_tickers:
        alpaca_qty = alpaca_by_ticker[ticker].qty
        db_qty = db_qty_by_ticker[ticker]
        if alpaca_qty != db_qty:
            msg = f"Quantity mismatch for {ticker}: Alpaca={alpaca_qty}, DB={db_qty}"
            logger.warning(msg)
            discrepancies.append(msg)

    if not discrepancies:
        logger.info("Position reconciliation: all consistent")
    else:
        logger.warning("Position reconciliation: %d discrepancy(ies)", len(discrepancies))

    return discrepancies


# ---------------------------------------------------------------------------
# CH-019 — Orphan-stop detection
# ---------------------------------------------------------------------------


def detect_orphan_stops(paper: bool = True) -> list[dict]:
    """Detect open Alpaca trailing-stop SELL orders not linked to any open DB trade.

    Classification requires BOTH (a) order age > 30 minutes (avoids false alarms
    on stops the buy-side just placed but hasn't written back to DB yet) AND
    (b) ticker has zero matching open position in `trades`. If the ticker has an
    open position, the order is logged as "missing DB linkage" — likely a stale
    `alpaca_stop_order_id` rather than a stranded artifact — and NOT cancelled.

    Default behavior is WARN-only. Set `CAPTRADER_RECONCILER_CANCEL_ORPHANS=1`
    to enable actual cancellation. Per [[feedback_destructive_defaults_forbidden]]
    — destructive defaults forbidden; opt-in required.

    Returns the list of orphan order dicts (whether cancelled or not). Returns
    empty list on API failure (fail-safe).
    """
    client = _get_trading_client(paper)

    try:
        # Only bot-placed trailing stops are cancellable orphans.
        open_orders = fetch_open_stop_orders(client, _BOT_PLACED_STOP_TYPES)
    except Exception as e:
        logger.error("Failed to fetch open orders for orphan-stop detection: %s", e)
        return []

    db_trades = get_open_trades()
    linked_stop_ids = {
        t["alpaca_stop_order_id"]
        for t in db_trades
        if t.get("alpaca_stop_order_id")
    }
    db_tickers = {t["ticker"] for t in db_trades}

    now = datetime.now(timezone.utc)
    age_threshold = timedelta(minutes=ORPHAN_AGE_THRESHOLD_MINUTES)
    cancel_enabled = os.environ.get(CANCEL_ORPHANS_ENV) == "1"
    orphans: list[dict] = []

    for order in open_orders:
        order_id = str(getattr(order, "id", ""))
        symbol = getattr(order, "symbol", "?")
        qty = getattr(order, "qty", "?")
        submitted_at = getattr(order, "submitted_at", None)

        if submitted_at is not None:
            try:
                if now - submitted_at < age_threshold:
                    continue
            except TypeError:
                pass

        if order_id in linked_stop_ids:
            continue

        if symbol in db_tickers:
            logger.warning(
                "Stop %s for %s qty=%s not in DB linkage but ticker has open position; "
                "likely missing DB linkage, not a stranded stop. Not classified as orphan.",
                order_id, symbol, qty,
            )
            continue

        orphan = {
            "order_id": order_id,
            "symbol": symbol,
            "qty": str(qty),
            "submitted_at": submitted_at.isoformat() if submitted_at else None,
            "cancelled": False,
        }
        orphans.append(orphan)

        if not cancel_enabled:
            logger.warning(
                "ORPHAN trailing stop detected: %s for %s qty=%s submitted=%s. "
                "Not cancelling (set %s=1 to enable).",
                order_id, symbol, qty, orphan["submitted_at"], CANCEL_ORPHANS_ENV,
            )
            continue

        try:
            client.cancel_order_by_id(order_id)
            orphan["cancelled"] = True
            logger.warning(
                "CANCELLED orphan trailing stop %s for %s qty=%s (%s=1)",
                order_id, symbol, qty, CANCEL_ORPHANS_ENV,
            )
        except Exception as e:
            logger.error(
                "Failed to cancel orphan stop %s for %s: %s",
                order_id, symbol, e,
            )

    if orphans:
        logger.warning("Orphan-stop detection: %d orphan(s) found", len(orphans))
    else:
        logger.info("Orphan-stop detection: none")

    return orphans


# ---------------------------------------------------------------------------
# Stop-coverage invariant (Critical Rule 5, strategy review 2026-08-01)
# ---------------------------------------------------------------------------


def detect_unprotected_positions(paper: bool = True) -> list[dict]:
    """Find broker positions not fully covered by a live protective stop.

    The inverse of detect_orphan_stops, and the direction that actually loses
    money: CH-019 shipped the orphan detector (a stop with no position) and
    deferred this one as "nice-to-have". Six weeks later IBP sat unprotected
    for 18 days with nothing able to see it.

    Compares Alpaca positions against Alpaca open orders — never against our
    own DB — so a trade row that wrongly says 'failed' cannot conceal a live
    naked position. Coverage is compared as a quantity, not a boolean, so a
    stop covering only part of a position is reported too.

    Returns one dict per uncovered position; empty list means the invariant
    holds. Raises on broker error so the caller can fail closed.
    """
    client = _get_trading_client(paper)

    positions = client.get_all_positions()
    if not positions:
        return []

    covered_qty: dict[str, int] = {}
    for order in fetch_open_stop_orders(client):
        qty = int(float(order.qty)) if order.qty else 0
        covered_qty[order.symbol] = covered_qty.get(order.symbol, 0) + qty

    unprotected = []
    for position in positions:
        position_qty = abs(int(float(position.qty)))
        covered = covered_qty.get(position.symbol, 0)
        if covered >= position_qty:
            continue
        unprotected.append({
            "ticker": position.symbol,
            "position_qty": position_qty,
            "covered_qty": covered,
            "uncovered_qty": position_qty - covered,
            "market_value": float(position.market_value or 0.0),
        })
        logger.error(
            "UNPROTECTED POSITION: %s — %d of %d shares have no stop order",
            position.symbol, position_qty - covered, position_qty,
        )

    return unprotected


# ---------------------------------------------------------------------------
# Unconfirmed-order reconciliation (Critical Rule 5, strategy review 2026-08-01)
# ---------------------------------------------------------------------------


def reconcile_unconfirmed_orders(
    paper: bool = True,
    config: "ExecutionConfig | None" = None,
) -> list[dict]:
    """Resolve trades whose fill outcome is unknown, against broker truth.

    A fill poll that times out leaves the order live and the outcome unknown.
    This asks Alpaca what actually happened and closes the gap:

    - FILLED   -> record the fill and place the missing trailing stop, which is
                  the step the original timeout path skipped entirely;
    - CANCELED / EXPIRED / REJECTED -> mark the trade FAILED, now truthfully;
    - still open -> leave UNCONFIRMED and report it, so a stuck order surfaces
                  instead of ageing silently.

    Returns one dict per trade resolved or still pending, for the caller to
    alert on. Never raises into the trading cycle.
    """
    from data.database import get_unconfirmed_trades, update_trade_fill

    trades = get_unconfirmed_trades()
    if not trades:
        return []

    client = _get_trading_client(paper)
    outcomes = []

    for trade in trades:
        order_id = trade["alpaca_order_id"]
        ticker = trade["ticker"]
        # One uniform shape for every branch, so callers never need a
        # defensive .get() to find out what happened.
        outcome = {
            "trade_id": trade["id"], "ticker": ticker,
            "resolution": "", "detail": "", "stop_placed": None,
        }
        outcomes.append(outcome)

        # The whole per-trade body is guarded, not just the broker call: a
        # locked DB on trade #1 must not abandon trades #2..N nor discard the
        # outcomes already recorded for them.
        try:
            _resolve_one_unconfirmed(
                client, trade, order_id, ticker, outcome, config, paper,
            )
        except Exception as e:
            logger.error(
                "Unconfirmed %s (trade_id=%d): resolution failed: %s",
                ticker, trade["id"], e,
            )
            outcome.update(resolution="unreachable", detail=str(e))

    return outcomes


def _resolve_one_unconfirmed(
    client, trade: dict, order_id: str, ticker: str,
    outcome: dict, config: "ExecutionConfig | None", paper: bool,
) -> None:
    """Resolve a single unconfirmed trade, mutating `outcome` in place."""
    from data.database import update_trade_fill

    order = client.get_order_by_id(order_id)
    fill_price, filled_qty, opened_at = extract_fill(order)
    is_terminal = order.status in _TERMINAL_ORDER_STATUSES

    # A terminal status carrying shares is a fill, not a failure — see
    # broker._wait_for_fill. Marking it failed would leave real shares held
    # with no stop, which is the incident this whole path exists to prevent.
    if is_terminal and filled_qty:
        fill_price = fill_price if fill_price is not None else trade["entry_price"]

        update_trade_fill(trade["id"], fill_price, order_id, opened_at)
        logger.error(
            "RECOVERED: unconfirmed buy for %s DID fill (trade_id=%d, %d sh @ $%.2f) "
            "— placing the trailing stop the timeout path skipped",
            ticker, trade["id"], filled_qty, fill_price,
        )
        outcome.update(
            resolution="filled",
            detail=f"{filled_qty} sh @ ${fill_price:.2f}",
            stop_placed=_place_recovery_stop(trade, filled_qty, config, paper),
        )

    elif is_terminal:
        update_trade_status(trade["id"], TradeStatus.FAILED.value)
        logger.info(
            "Unconfirmed %s (trade_id=%d) resolved: %s — marked failed",
            ticker, trade["id"], order.status.value,
        )
        outcome.update(resolution="failed", detail=order.status.value)

    else:
        logger.warning(
            "Unconfirmed %s (trade_id=%d) still %s at broker — leaving unresolved",
            ticker, trade["id"], order.status,
        )
        outcome.update(resolution="still_open", detail=str(order.status))


def retry_missing_stops(
    paper: bool = True,
    config: "ExecutionConfig | None" = None,
) -> list[dict]:
    """Re-attempt stop placement for open trades that have no stop recorded.

    Closes the gap where a buy filled but its stop failed: the trade row went
    to 'filled' with a NULL stop id and nothing ever revisited it, so repair
    was manual. Placing a protective stop on a position the broker already
    holds is restorative, not destructive, so it is not gated behind an opt-in
    env var the way orphan *cancellation* is.
    """
    from data.database import get_trades_missing_stops

    outcomes = []
    for trade in get_trades_missing_stops():
        logger.error(
            "UNPROTECTED: %s (trade_id=%d) has no stop order — retrying placement",
            trade["ticker"], trade["id"],
        )
        try:
            placed = _place_recovery_stop(
                trade, trade["quantity"], config, paper,
            )
        except Exception as e:
            logger.error(
                "Stop retry for %s (trade_id=%d) raised: %s",
                trade["ticker"], trade["id"], e,
            )
            placed = False
        outcomes.append({
            "trade_id": trade["id"], "ticker": trade["ticker"], "stop_placed": placed,
        })
    return outcomes


def _place_recovery_stop(
    trade: dict,
    qty: int,
    config: "ExecutionConfig | None",
    paper: bool,
) -> bool:
    """Place the trailing stop for a recovered fill. Returns True on success.

    Protecting a position the broker already holds is restorative, not
    destructive, so it is not gated behind an opt-in env var the way orphan
    *cancellation* is — leaving it unprotected is the harm being prevented.
    """
    from core.config import ExecutionConfig
    from data.database import update_trade_stop
    from execution.broker import place_trailing_stop

    result = place_trailing_stop(
        ticker=trade["ticker"],
        qty=qty,
        trail_percent=trade["trailing_stop_pct"],
        config=config or ExecutionConfig(),
        paper=paper,
    )
    if result.success:
        update_trade_stop(trade["id"], result.order_id or "")
        logger.info(
            "Recovery stop placed for %s (trade_id=%d, order_id=%s)",
            trade["ticker"], trade["id"], result.order_id,
        )
        return True

    logger.error(
        "CRITICAL: recovered fill for %s (trade_id=%d) but stop placement FAILED: %s. "
        "Position is UNPROTECTED.",
        trade["ticker"], trade["id"], result.error,
    )
    return False


# ---------------------------------------------------------------------------
# S6.4 — Trailing stop detection
# ---------------------------------------------------------------------------


def _safe_float(value: object) -> float | None:
    """Parse a broker decoration without ever raising. Unknown is None.

    A malformed price must not be able to change an outcome: the classifier
    decides on `order.status` before any of this is read.
    """
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        logger.warning("Unparseable broker numeric %r — reporting it as unknown", value)
        return None
    if not math.isfinite(parsed):
        # "nan" and "1e400" both parse. Neither is a price, and $nan in a push
        # is worse than an honest absence.
        logger.warning("Non-finite broker numeric %r — reporting it as unknown", value)
        return None
    return parsed


def _as_utc(value: object) -> datetime | None:
    """Coerce a broker timestamp to an aware UTC datetime, or None.

    alpaca-py returns a *naive* datetime for a timestamp carrying no offset
    (verified: `TypeAdapter(datetime).validate_python("2027-01-22T21:00:00")`),
    and subtracting a naive datetime from an aware `now` raises TypeError.
    """
    if value is None:
        return None
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError:
            logger.warning("Unparseable broker timestamp %r", value)
            return None
    if not isinstance(value, datetime):
        # A broker type change would otherwise degrade every stop to
        # "lifetime unknown" without a word in the log.
        logger.warning("Broker timestamp of unexpected type %r", type(value).__name__)
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _classify_stop_health(order: object, trade: dict) -> dict | None:
    """Say what the broker holds for a recorded stop. Facts only, no advice.

    Returns None when the order is genuinely protecting and not near expiry,
    and None for a fill — `check_stop_orders` owns the exit path.

    Writes nothing. It reads an order object the caller already fetched and
    returns a dict; it holds no client and calls nothing. Four designs of
    CH-050 tried to repair from here and eighteen lenses rejected all four
    (CH-050 §2, §3), so the capability is deliberately absent rather than
    guarded.
    """
    status = order.status
    if status == OrderStatus.FILLED:
        return None

    facts = {
        "ticker": trade["ticker"],
        "trade_id": trade["id"],
        "stop_order_id": trade.get("alpaca_stop_order_id"),
        "broker_status": getattr(status, "value", str(status)),
        "stop_price": _safe_float(getattr(order, "stop_price", None)),
        "hwm": _safe_float(getattr(order, "hwm", None)),
        "expires_at": None,
        "days_left": None,
    }

    if status not in _PROTECTING_ORDER_STATUSES:
        # Terminal, superseded, suspended or done for the day. Whatever the
        # row claims, this order is not protecting the position now.
        return {**facts, "outcome": "not_protecting"}

    expires_at = _as_utc(getattr(order, "expires_at", None))
    if expires_at is None:
        # A working order whose lifetime the broker does not state. Expiry is
        # the one failure mode this check exists for, so an unknown lifetime
        # is reported rather than assumed healthy (Critical Rule 5).
        return {**facts, "outcome": "expiry_unknown"}

    facts["expires_at"] = expires_at
    facts["days_left"] = (
        expires_at - datetime.now(timezone.utc)
    ).total_seconds() / 86400.0
    if facts["days_left"] < 0:
        # Still in a working status but past the lifetime the broker stated.
        # "Expiring" with a negative countdown is the wrong headline for this.
        return {**facts, "outcome": "expiry_overdue"}
    if facts["days_left"] <= STOP_EXPIRY_WARNING_DAYS:
        return {**facts, "outcome": "expiring"}

    return None


def check_stop_orders(
    paper: bool = True,
    health_out: list[dict] | None = None,
) -> list[dict]:
    """Check status of all open trailing stop orders.

    Returns a list of dicts for stops that have filled. Each dict includes
    the full trade row to avoid a re-query in process_closed_positions:
        [{"trade_id": int, "close_price": float, "filled_at": str, "trade_row": dict}, ...]

    If `health_out` is given, any recorded stop that is **not** a fill and not
    healthily protecting is appended to it as a facts dict (CH-050). It is an
    out-parameter rather than a second return value so the fill contract this
    function's caller depends on is unchanged, and so delivery stays with the
    caller: `execution` reads the broker, `monitoring` pushes.
    """
    client = _get_trading_client(paper)
    open_trades = get_open_trades()

    filled_stops = []
    for trade in open_trades:
        stop_order_id = trade.get("alpaca_stop_order_id")
        if not stop_order_id:
            # An open trade with no stop id is an unprotected position, not a
            # row to skip. This used to `continue` silently, so a buy that
            # filled while stop placement failed became permanently invisible
            # to the exit path with no further mention (Critical Rule 5).
            logger.error(
                "UNPROTECTED: %s (trade_id=%d, status=%s) has no stop order id. "
                "Position has no exit protection.",
                trade["ticker"], trade["id"], trade.get("status"),
            )
            continue

        try:
            order = client.get_order_by_id(stop_order_id)
            order_status = order.status
        except Exception as e:
            # `order.status` is read inside this guard deliberately: on master
            # it sat outside, so an Order missing the attribute raised
            # AttributeError, aborted the loop and dropped fill detection for
            # every later trade — the CH-032 condition 3/4 risk the health
            # check below is carefully guarded against.
            logger.warning(
                "Error checking stop order %s for %s: %s",
                stop_order_id, trade["ticker"], e,
            )
            continue

        if order_status == OrderStatus.FILLED:
            close_price, _, filled_at = extract_fill(order)
            close_price = close_price or 0.0
            filled_stops.append({
                "trade_id": trade["id"],
                "close_price": close_price,
                "filled_at": filled_at,
                "trade_row": trade,
            })
            logger.info(
                "Trailing stop filled: %s at $%.2f (trade_id=%d)",
                trade["ticker"], close_price, trade["id"],
            )
            continue

        # S6.4's other half: this order is not a fill, so say what it *is*.
        # Guarded on its own — a defect in the health check must never be able
        # to suppress fill detection, which CH-032 conditions 3 and 4 depend on.
        try:
            health = _classify_stop_health(order, trade)
        except Exception as e:
            logger.error(
                "Stop health check failed for %s (trade_id=%d): %s",
                trade["ticker"], trade["id"], e,
            )
            continue

        if health is None:
            continue

        log = logger.warning if health["outcome"] == "expiring" else logger.error
        log(
            "Stop record %s for %s (trade_id=%d): %s — broker status %s",
            health["stop_order_id"], health["ticker"], health["trade_id"],
            health["outcome"], health["broker_status"],
        )
        if health_out is not None:
            health_out.append(health)

    return filled_stops


def process_closed_positions(filled_stops: list[dict]) -> list[TradeRecord]:
    """Update DB records for filled stops and return TradeRecords for reflection.

    Calculates realized P&L and marks trades as closed.
    """
    closed_trades = []

    for stop in filled_stops:
        trade_id = stop["trade_id"]
        close_price = stop["close_price"]
        filled_at = stop["filled_at"]

        # Use pre-fetched trade row if available, otherwise query DB
        trade_row = stop.get("trade_row") or get_trade_by_id(trade_id)
        if not trade_row:
            logger.error("Trade %d not found in DB during close processing", trade_id)
            continue

        fill_price = trade_row["fill_price"] or trade_row["entry_price"]
        quantity = trade_row["quantity"]
        realized_pnl = (close_price - fill_price) * quantity

        update_trade_close(trade_id, close_price, realized_pnl, filled_at)

        closed_trades.append(TradeRecord(
            trade_id=trade_id,
            signal_id=trade_row["signal_id"],
            claude_log_id=trade_row["claude_log_id"],
            ticker=trade_row["ticker"],
            quantity=quantity,
            entry_price=trade_row["entry_price"],
            fill_price=fill_price,
            trailing_stop_pct=trade_row["trailing_stop_pct"],
            stop_price=trade_row["stop_price"],
            status=TradeStatus.CLOSED,
            alpaca_order_id=trade_row["alpaca_order_id"],
            alpaca_stop_order_id=trade_row["alpaca_stop_order_id"],
            close_price=close_price,
            realized_pnl=realized_pnl,
            opened_at=trade_row["opened_at"],
            closed_at=filled_at,
        ))

        logger.info(
            "Trade closed: %s x%d, entry=$%.2f, exit=$%.2f, P&L=$%.2f",
            trade_row["ticker"], quantity, fill_price, close_price, realized_pnl,
        )

    return closed_trades
