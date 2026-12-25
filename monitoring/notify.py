"""Out-of-band operator alerts via Telegram.

The dashboard is pull-only, which is exactly why the IBP incident went
unnoticed: 65 shares sat without a stop for 18 days and nothing reached the
operator unless they went looking. This is the push channel.

Deliberately narrow. Alerts are for conditions that need a human today —
unprotected positions, a buy that filled with no stop, an unresolved order, a
drawdown escalation. Routine cycle output stays in the log. A channel that
cries wolf is a channel the operator mutes, and a muted channel is worth
exactly as much as the one we had before.

No new dependencies: `requests` is already used by data/congress.py and
data/market.py, and TELEGRAM_BOT_API_TOKEN already lives in .env.
"""

import logging
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests

logger = logging.getLogger("captrader")

TOKEN_ENV = "TELEGRAM_BOT_API_TOKEN"
CHAT_ID_ENV = "TELEGRAM_CHAT_ID"

_TIMEOUT_SECONDS = 5.0
_DEFAULT_THROTTLE_HOURS = 24.0
_THROTTLE_KEY_PREFIX = "alert_last_sent:"

# The operator reads a stop expiry against market hours, not UTC. stdlib
# zoneinfo, no new dependency.
_MARKET_TZ = ZoneInfo("America/New_York")
_NOT_STATED = "not stated by the broker"

# CH-050: 12 hours, not the 24h default. Measured on the October incident:
# a 24h window timed from the last *send* drifts later each day
# (`now - sent_at < 24h`) until it swallows a cycle — 2 pushes across 6
# naked cycles, and none on the final day.
_STOP_HEALTH_THROTTLE_HOURS = 12.0


def send_alert(
    text: str,
    key: str,
    throttle_hours: float = _DEFAULT_THROTTLE_HOURS,
) -> bool:
    """Push an alert to the operator. Returns True if actually sent.

    `key` identifies the condition (e.g. "unprotected:IBP") and is throttled
    independently: a condition that persists across cycles alerts once per
    `throttle_hours` rather than on every scan.

    Never raises. A notification failure must not take down a trading cycle —
    but it is logged at WARNING so a silently broken alert channel is itself
    visible in the log.
    """
    token = os.getenv(TOKEN_ENV)
    chat_id = os.getenv(CHAT_ID_ENV)
    if not token or not chat_id:
        logger.warning(
            "Alert not sent (%s): %s or %s not set", key, TOKEN_ENV, CHAT_ID_ENV,
        )
        return False

    if _is_throttled(key, throttle_hours):
        logger.info("Alert throttled (%s) — already sent within %.0fh", key, throttle_hours)
        return False

    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except Exception as e:
        logger.warning("Alert delivery failed (%s): %s", key, e)
        return False

    _record_sent(key)
    logger.info("Alert sent (%s)", key)
    return True


def _is_throttled(key: str, throttle_hours: float) -> bool:
    """True if this condition already alerted inside the throttle window."""
    from data.database import get_system_state

    try:
        last_sent = get_system_state(_THROTTLE_KEY_PREFIX + key)
    except Exception as e:
        # Prefer a duplicate alert over a swallowed one.
        logger.warning("Throttle lookup failed (%s): %s", key, e)
        return False

    if not last_sent:
        return False

    try:
        sent_at = datetime.fromisoformat(last_sent)
    except ValueError:
        logger.warning("Unparseable alert timestamp for %s: %r", key, last_sent)
        return False

    return datetime.now(timezone.utc) - sent_at < timedelta(hours=throttle_hours)


def _record_sent(key: str) -> None:
    from data.database import set_system_state

    try:
        set_system_state(
            _THROTTLE_KEY_PREFIX + key, datetime.now(timezone.utc).isoformat(),
        )
    except Exception as e:
        logger.warning("Could not record alert timestamp (%s): %s", key, e)


def alert_unprotected(unprotected: list[dict]) -> None:
    """Push the loudest condition the system has: a position with no stop."""
    for item in unprotected:
        send_alert(
            text=(
                f"⚠️ UNPROTECTED POSITION\n\n"
                f"{item['ticker']}: {item['uncovered_qty']} of "
                f"{item['position_qty']} shares have no stop order\n"
                f"Position value: ${item['market_value']:,.2f}\n\n"
                f"New entries are halted until this is resolved."
            ),
            key=f"unprotected:{item['ticker']}",
            # CH-050: not the 24h default. Measured on the October incident —
            # a window timed from the last *send* drifts later each day until
            # it swallows a cycle: 2 pushes across 6 naked cycles, and none on
            # the final day. This is the loudest condition the system has.
            throttle_hours=12.0,
        )


def alert_unconfirmed_unresolved(outcome: dict) -> None:
    """Push when an order's outcome is still unknown after reconciliation."""
    send_alert(
        text=(
            f"❓ UNRESOLVED ORDER\n\n"
            f"{outcome['ticker']} (trade_id={outcome['trade_id']})\n"
            f"Status: {outcome['resolution']} — {outcome['detail']}\n\n"
            f"The order is live at the broker with no confirmed fill."
        ),
        key=f"unconfirmed:{outcome['trade_id']}",
    )


# Every headline is a claim about the RECORDED ORDER, never about the
# position. Whether the position is covered is a different question, answered
# in the same cycle by `detect_unprotected_positions`, which compares broker
# positions against broker orders and owns the halt. An earlier design was
# blocked in review for telling the operator they were unprotected while they
# were protected; a headline is the loudest place that mistake can be made.
_STOP_HEALTH_HEADLINES = {
    "not_protecting": "🚨 RECORDED STOP IS NO LONGER WORKING",
    "expiring": "⏳ RECORDED STOP EXPIRES SOON",
    "expiry_overdue": "🚨 RECORDED STOP IS PAST ITS STATED EXPIRY",
    "expiry_unknown": "❓ RECORDED STOP HAS NO STATED LIFETIME",
}

# send_alert returns False for "throttled" and for "did not go out" alike, and
# with two cycles a market day against a 12h throttle that would make half of
# all durable rows say the operator was not reached when they had been.
SENT = "sent"
THROTTLED = "throttled"
UNDELIVERED = "undelivered"


def _market_time(value: object) -> str:
    """Render a broker timestamp in market time, or say it is absent."""
    if value is None:
        return _NOT_STATED
    try:
        return value.astimezone(_MARKET_TZ).strftime("%Y-%m-%d %H:%M ET")
    except (AttributeError, ValueError, OSError, TypeError):
        return str(value)


def _broker_money(value: float | None) -> str:
    """A price the broker stated, or an honest absence. Never a guess."""
    return _NOT_STATED if value is None else f"${value:,.2f}"


def alert_stop_unhealthy(record: dict) -> str:
    """Push what the broker says about a recorded stop. Facts only.

    No computed replacement level, no share count, no instructions. Five
    review rounds and eighteen lenses put *every* blocking finding in exactly
    those three things (CH-050 §3 and §4): a price level derived from a stale
    high-water mark, a share count the trade row could not support, and a
    two-step instruction whose first step the broker rejects while the old
    stop still reserves the shares. Facts do not have those defects.

    This is a notice to a human, not a control. What it buys over
    `alert_unprotected` is that it fires *before* the position is naked, and
    names which order, what the broker calls it, and when it dies. It does not
    replace that alert and says nothing about coverage: `alert_unprotected`
    reads broker truth and is the one that halts.

    Returns `SENT`, `THROTTLED` or `UNDELIVERED` — three different things that
    a bool cannot tell apart, and the caller writes the answer to
    `system_events`.
    """
    headline = _STOP_HEALTH_HEADLINES.get(
        record.get("outcome"), "🚨 RECORDED STOP PROBLEM"
    )
    lines = [
        headline,
        "",
        f"{record.get('ticker')} (trade_id={record.get('trade_id')})",
        f"Recorded stop: {record.get('stop_order_id')}",
        f"Broker status: {record.get('broker_status')}",
    ]

    if record.get("outcome") == "expiring":
        days_left = record.get("days_left")
        countdown = (
            f" ({days_left:.1f} days)" if isinstance(days_left, (int, float)) else ""
        )
        lines.append(f"Expires: {_market_time(record.get('expires_at'))}{countdown}")
    elif record.get("outcome") == "expiry_overdue":
        lines.append(
            f"Stated expiry: {_market_time(record.get('expires_at'))} — already past"
        )
    elif record.get("outcome") == "expiry_unknown":
        lines.append("Expires: the broker did not state a lifetime for this order")

    lines += [
        f"Stop price: {_broker_money(record.get('stop_price'))}",
        f"High-water mark: {_broker_money(record.get('hwm'))}",
        "",
        "This is what the trade record points at, not a statement about the "
        "position — coverage is checked separately each cycle against the "
        "broker's own positions and orders.",
        "",
        "Nothing was changed, and nothing is repaired automatically. While "
        "the record keeps naming this order, this notice will keep repeating.",
    ]

    key = (
        f"stop_health:{record.get('trade_id')}:"
        f"{record.get('stop_order_id')}:{record.get('outcome')}"
    )
    if _is_throttled(key, _STOP_HEALTH_THROTTLE_HOURS):
        logger.info("Stop health alert throttled (%s)", key)
        return THROTTLED
    return SENT if send_alert(
        text="\n".join(lines),
        key=key,
        throttle_hours=_STOP_HEALTH_THROTTLE_HOURS,
    ) else UNDELIVERED


def alert_stop_placement_failed(ticker: str, trade_id: int) -> None:
    """Push when a buy filled but its protective stop did not go on."""
    send_alert(
        text=(
            f"🚨 STOP PLACEMENT FAILED\n\n"
            f"{ticker} (trade_id={trade_id}) filled but has NO trailing stop.\n"
            f"The position is unprotected right now."
        ),
        key=f"stop_failed:{trade_id}",
        throttle_hours=1.0,
    )
