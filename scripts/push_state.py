"""Push CapTrader state to the dashboard mirror (CH-020).

Builds a JSON snapshot of bot state, HMAC-signs it, and POSTs to the Vercel
``/api/state`` endpoint. All failures are logged at WARNING and swallowed —
this sidecar must never block a trading cycle.

Canonical JSON shape (Python ↔ TypeScript contract):
    ``json.dumps(state, separators=(",", ":"), sort_keys=True).encode("utf-8")``
"""

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal

import requests

from core.config import CapTraderConfig, is_paper_mode
from core.timeutil import ET, et_today_iso, utc_now_iso
from data.database import (
    count_completed_cycles,
    get_equity_history,
    get_system_state,
    get_trades_since,
)
from execution.broker import _get_trading_client
from execution.position_tracker import sync_positions_from_alpaca
from monitoring.logger import setup_logging
from strategy.phase_gate import validate_live_prerequisites

logger = setup_logging("INFO")

PushReason = Literal["startup", "cycle_end", "shutting-down"]

SCHEMA_VERSION = 1
SIGNATURE_HEADER = "X-Captrader-Signature"
PUSHED_BY = "captrader-omen"

DEFAULT_TIMEOUT_SECONDS = 5.0
RECENT_FILLS_DAYS = 90
EQUITY_HISTORY_DAYS = 90
GATE_B_REQUIRED = 1

# Shown only when no complete run has ever been recorded into `system_state`,
# and a zero total is the signal for exactly that: `StatusDetail.tsx` renders a
# dash rather than a number when `total` is 0. The 426/426 that used to sit here
# could not say "unrecorded" — it read as a real suite, and was served for
# months after the suite passed 900, because nothing ever wrote those keys.
# `make test` writes them now (`scripts/record_test_counts.py`).
DEFAULT_TESTS_PASSED = 0
DEFAULT_TESTS_TOTAL = 0

CH_DOC_PATH = Path(__file__).parent.parent / "docs" / "CHANGE_HYPOTHESIS.md"
_CH_HEADER_RE = re.compile(r"^###\s+(CH-\d+)\s*[:\-]?\s*(.+)$")
_CH_METADATA_LOOKAHEAD = 30

# Cached parse keyed on the CH doc's mtime: the doc changes < 1×/day while the
# push fires up to 10×/day, and it only grows. Avoids re-reading + re-walking
# the whole file on every push.
_ch_cache: tuple[float, list[dict]] | None = None


# ---------------------------------------------------------------------------
# Payload builders
# ---------------------------------------------------------------------------


def _build_account(paper: bool, equity_override: float | None = None) -> dict:
    """Equity, cash, buying_power, last_equity — direct from Alpaca.

    If `equity_override` is provided, it replaces the live `equity` field so
    callers (e.g. the pipeline cycle tail) can reuse an already-fetched value
    instead of triggering another Alpaca round-trip.
    """
    account = _get_trading_client(paper).get_account()
    equity = equity_override if equity_override is not None else float(account.equity)
    return {
        "equity": equity,
        "last_equity": float(account.last_equity),
        "cash": float(account.cash),
        "buying_power": float(account.buying_power),
        "currency": getattr(account, "currency", "USD"),
    }


def _build_positions(paper: bool) -> list[dict]:
    """Open positions normalized via existing PositionSnapshot model."""
    snapshots = sync_positions_from_alpaca(paper)
    return [s.model_dump() for s in snapshots]


def _build_open_orders(paper: bool) -> list[dict]:
    """Currently open Alpaca orders (defaults to status='open')."""
    orders = _get_trading_client(paper).get_orders()
    return [
        {
            "id": str(o.id),
            "ticker": o.symbol,
            "side": str(o.side).rsplit(".", 1)[-1].lower(),
            "type": str(o.order_type).rsplit(".", 1)[-1].lower(),
            "qty": int(float(o.qty)) if o.qty is not None else None,
            "submitted_at": o.submitted_at.isoformat() if o.submitted_at else None,
        }
        for o in orders
    ]


def _build_recent_fills(days: int = RECENT_FILLS_DAYS) -> list[dict]:
    """Trade rows whose created_at falls in the last `days` days."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).strftime(
        "%Y-%m-%d %H:%M:%S",
    )
    rows = get_trades_since(cutoff)
    for row in rows:
        row["created_at"] = _normalize_naive_utc(row.get("created_at"))
    return rows


def _normalize_naive_utc(value: str | None) -> str | None:
    """Coerce legacy naive ``'%Y-%m-%d %H:%M:%S'`` (UTC) to tz-aware ISO.

    Tz-aware inputs are returned byte-for-byte unchanged; unparseable values
    pass through so a single bad row can't fail the whole push.
    """
    if not value:
        return value
    try:
        dt = datetime.fromisoformat(value)
    except ValueError:
        try:
            dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            return value
    if dt.tzinfo is not None:
        return value
    return dt.replace(tzinfo=timezone.utc).isoformat()


def _build_gate_a(config: CapTraderConfig) -> dict:
    """Live-mode prerequisites check (empty list = pass)."""
    missing = validate_live_prerequisites(config)
    return {"passed": not missing, "missing": missing}


def _build_gate_b() -> dict:
    completed = count_completed_cycles()
    return {
        "passed": completed >= GATE_B_REQUIRED,
        "completed": completed,
        "required": GATE_B_REQUIRED,
    }


def _build_service() -> dict:
    """Service snapshot from system_state (written by main.py at startup)."""
    started_at = get_system_state("bot_started_at")
    pid_raw = get_system_state("bot_pid")
    starts_raw = get_system_state("bot_starts")

    uptime_seconds: int | None = None
    if started_at:
        try:
            elapsed = datetime.now(timezone.utc) - datetime.fromisoformat(started_at)
            uptime_seconds = int(elapsed.total_seconds())
        except ValueError:
            uptime_seconds = None

    starts = int(starts_raw) if starts_raw else 0
    return {
        "status": "active",
        "pid": int(pid_raw) if pid_raw else None,
        "restarts": max(0, starts - 1),
        "started_at": started_at,
        "uptime_seconds": uptime_seconds,
    }


def _build_tests() -> dict:
    """Test counts as `scripts/record_test_counts.py` last recorded them.

    The fallback below is not a count — it means no complete run has ever been
    recorded into this database.
    """
    passed = get_system_state("tests_passed")
    total = get_system_state("tests_total")
    return {
        "passed": int(passed) if passed else DEFAULT_TESTS_PASSED,
        "total": int(total) if total else DEFAULT_TESTS_TOTAL,
    }


def _build_scans(config: CapTraderConfig) -> dict:
    """Scheduled scan times + next-run ETA in UTC."""
    times = list(config.schedule.scan_times)
    return {"times": times, "next_run": _next_scan_iso(times)}


def _next_scan_iso(scan_times_et: list[str]) -> str | None:
    """Earliest ET scan time strictly after now, returned in UTC ISO. None if none parseable."""
    now_et = datetime.now(ET)
    candidates: list[datetime] = []
    for t in scan_times_et:
        try:
            hour, minute = (int(x) for x in t.split(":"))
        except (ValueError, AttributeError):
            continue
        scheduled = now_et.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if scheduled <= now_et:
            scheduled = scheduled + timedelta(days=1)
        candidates.append(scheduled)
    if not candidates:
        return None
    return min(candidates).astimezone(timezone.utc).isoformat()


def _build_ch() -> list[dict]:
    """Parse docs/CHANGE_HYPOTHESIS.md into [{id, title, status, date}] entries.

    Cached by file mtime. Malformed CH blocks are skipped rather than failing
    the whole push.
    """
    global _ch_cache
    try:
        mtime = CH_DOC_PATH.stat().st_mtime
    except OSError:
        return []
    if _ch_cache is not None and _ch_cache[0] == mtime:
        return _ch_cache[1]
    try:
        text = CH_DOC_PATH.read_text(encoding="utf-8")
    except OSError as e:
        logger.warning("CH parse: failed to read %s: %s", CH_DOC_PATH, e)
        return []

    lines = text.splitlines()
    entries: list[dict] = []
    for idx, line in enumerate(lines):
        match = _CH_HEADER_RE.match(line)
        if not match:
            continue
        metadata = _extract_ch_metadata(lines, idx + 1)
        entries.append(
            {
                "id": match.group(1).upper(),
                "title": match.group(2).strip(),
                "status": metadata.get("status", "unknown"),
                "date": metadata.get("date"),
            },
        )
    _ch_cache = (mtime, entries)
    return entries


_CH_FIELD_RE = re.compile(
    r"^\s*(?:[-*]\s+)?\*\*\s*(status|date)\s*:?\s*\*\*\s*:?\s*(.+?)\s*$",
    re.IGNORECASE,
)


def _extract_ch_metadata(lines: list[str], start_idx: int) -> dict[str, str]:
    """Scan up to _CH_METADATA_LOOKAHEAD lines for Status: and Date: fields."""
    end = min(start_idx + _CH_METADATA_LOOKAHEAD, len(lines))
    found: dict[str, str] = {}
    for line in lines[start_idx:end]:
        if line.startswith("### "):
            break  # next CH header — stop
        match = _CH_FIELD_RE.match(line)
        if not match:
            continue
        key = match.group(1).lower()
        if key in found:
            continue
        value = match.group(2).strip()
        found[key] = value.lower() if key == "status" else value
    return found


def _phase_label(gate_a: dict, gate_b: dict, paper: bool) -> str:
    """Short human-readable phase string for the dashboard header."""
    if not paper:
        return "Phase 2 · live"
    if gate_a["passed"] and gate_b["passed"]:
        return "Phase 1-extended · Gate B cleared"
    if gate_a["passed"]:
        return "Phase 1-extended · Gate A cleared"
    return "Phase 1-extended"


# ---------------------------------------------------------------------------
# State composition
# ---------------------------------------------------------------------------


def build_state(
    config: CapTraderConfig,
    reason: PushReason,
    *,
    equity_override: float | None = None,
) -> dict:
    """Assemble the full KV payload. Pure read of broker + SQLite — no writes."""
    paper = is_paper_mode()
    gate_a = _build_gate_a(config)
    gate_b = _build_gate_b()
    return {
        "schema_version": SCHEMA_VERSION,
        "pushed_at": utc_now_iso(),
        "pushed_by": PUSHED_BY,
        "reason": reason,
        "mode": "paper" if paper else "live",
        "phase": _phase_label(gate_a, gate_b, paper),
        "config_hash": config.strategy_config_hash(),
        "tests": _build_tests(),
        "service": _build_service(),
        "account": _build_account(paper, equity_override),
        "positions": _build_positions(paper),
        "open_orders": _build_open_orders(paper),
        "recent_fills": _build_recent_fills(),
        "gate_a": gate_a,
        "gate_b": gate_b,
        "scans": _build_scans(config),
        "ch": _build_ch(),
        "equity_history": [
            {"date": d, "equity": e}
            for d, e in get_equity_history(EQUITY_HISTORY_DAYS)
        ],
    }


# ---------------------------------------------------------------------------
# Signing + sending
# ---------------------------------------------------------------------------


def canonicalize(state: dict) -> bytes:
    """Stable byte representation for HMAC. Both sides must agree exactly."""
    return json.dumps(state, separators=(",", ":"), sort_keys=True).encode("utf-8")


def sign_payload(body: bytes, secret: str) -> str:
    """HMAC-SHA256 over `body` keyed by `secret`. Hex digest."""
    return hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()


def push_state(
    state: dict,
    url: str,
    secret: str,
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
) -> int:
    """POST signed state to the dashboard. One retry on ConnectionError. Returns HTTP status."""
    body = canonicalize(state)
    headers = {
        SIGNATURE_HEADER: sign_payload(body, secret),
        "Content-Type": "application/json",
    }
    try:
        response = requests.post(url, data=body, headers=headers, timeout=timeout)
    except requests.ConnectionError:
        # One retry, immediate, no backoff (CH-020: bounded so cycle isn't delayed).
        response = requests.post(url, data=body, headers=headers, timeout=timeout)
    return response.status_code


def push_state_safe(
    config: CapTraderConfig,
    reason: PushReason,
    *,
    equity_override: float | None = None,
) -> None:
    """Build + sign + send state to the dashboard. Never raises.

    Failures (missing env, network, non-2xx) are logged WARN and swallowed so
    the trading pipeline cannot be affected. Pass `equity_override` to reuse an
    already-fetched account.equity and avoid a second Alpaca round-trip.
    """
    url = os.getenv("DASHBOARD_PUSH_URL", "").strip()
    secret = os.getenv("DASHBOARD_PUSH_SECRET", "").strip()
    if not url or not secret:
        logger.warning(
            "dashboard push skipped (reason=%s): "
            "DASHBOARD_PUSH_URL or DASHBOARD_PUSH_SECRET not set",
            reason,
        )
        return
    try:
        state = build_state(config, reason, equity_override=equity_override)
        status_code = push_state(state, url, secret)
    except Exception as e:  # noqa: BLE001 — sidecar must swallow everything
        logger.warning(
            "dashboard push failed (reason=%s): %s", reason, e, exc_info=True,
        )
        return
    if 200 <= status_code < 300:
        logger.info("dashboard push ok (reason=%s, status=%d)", reason, status_code)
    else:
        logger.warning(
            "dashboard push non-2xx (reason=%s, status=%d)", reason, status_code,
        )
