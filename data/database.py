"""SQLite database access layer.

Every module in `core`, `strategy`, `ai`, `execution` and `monitoring` goes
through the functions defined here, and should.

This used to claim to be the *only* code that opens the database, which was
never true and is worth naming rather than restating: `doctor.py` and several
scripts under `research/` and `scripts/research/` call `sqlite3.connect` on the
repo path themselves, two of them read-write. Those bypass `DB_PATH` entirely,
so `CAPTRADER_DB_PATH` does not redirect them — see `_resolve_db_path`.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.models import (
    CONFIRMED_OPEN_STATUSES,
    POSSIBLY_OPEN_STATUSES,
    TradeStatus,
)

DB_PATH_ENV = "CAPTRADER_DB_PATH"
DB_PATH_CREATE_ENV = "CAPTRADER_DB_PATH_CREATE"
_IN_MEMORY = ":memory:"
_DEFAULT_DB_PATH = Path(__file__).parent.parent / "captrader.db"


def _resolve_db_path() -> Path:
    """The database this process will use: `$CAPTRADER_DB_PATH`, else the repo copy.

    The default is the live database, and it used to be the *only* possibility:
    any script or agent that imported this module from the repo wrote to the
    operator's real records whether it meant to or not. The suite was never
    exposed — `tests/conftest.py` repoints this for every test — so the hazard
    was entirely outside pytest, which is also where it was least visible.

    **Read from the process environment only, never from `.env`.** `main.py`
    imports this module at line 21 and calls `load_dotenv()` at line 58, so by
    the time `.env` is parsed the path is already resolved; `doctor.py` imports
    lazily *after* `load_dotenv()` and would see a different answer. Rather than
    reorder imports and leave a trap for the next editor, the contract is that
    this is a systemd `Environment=` / command-line variable. `.env.example`
    says so, and `doctor.py` prints the path it resolved so a divergence is
    visible rather than inferred.

    Every rejection below exists because a silent redirect is worse than no
    override. SQLite will happily create an empty database at a mistyped path,
    and then every read returns nothing: no fills recorded, no `closed_at`, and
    `detect_orphan_stops` sees an empty `get_open_trades()` and classifies the
    real position's live trailing stop as an orphan. That is the fail-open shape
    Critical Rule 5 exists to prevent, so **an override that does not already
    exist is refused** unless creation is asked for explicitly — the same
    opt-in-to-destruction pattern as `CAPTRADER_RECONCILER_CANCEL_ORPHANS`.
    """
    override = os.environ.get(DB_PATH_ENV)
    if override is None:
        return _DEFAULT_DB_PATH

    override = override.strip()
    if not override:
        raise ValueError(
            f"{DB_PATH_ENV} is set but empty. Unset it to use the default "
            f"database ({_DEFAULT_DB_PATH}), or give it a path."
        )
    if override == _IN_MEMORY:
        raise ValueError(
            f"{DB_PATH_ENV}={_IN_MEMORY} cannot work: every connection would "
            "get its own empty database, so the schema would vanish between "
            "calls. Point it at a file instead."
        )

    path = Path(override).expanduser()
    if not path.is_absolute():
        raise ValueError(
            f"{DB_PATH_ENV}={override} is a relative path, which resolves "
            "against the current directory. Under the service's "
            "WorkingDirectory that makes it the live database — the opposite of "
            "what an override is for. Give an absolute path."
        )
    if path.is_dir():
        raise ValueError(f"{DB_PATH_ENV}={override} is a directory, not a file.")

    if path.exists():
        return path

    if os.environ.get(DB_PATH_CREATE_ENV) != "1":
        raise ValueError(
            f"{DB_PATH_ENV}={path} does not exist. Refusing to create it: a "
            "one-character slip in the filename would otherwise produce a fresh "
            "empty database that reports success and returns nothing for every "
            f"query. Set {DB_PATH_CREATE_ENV}=1 if a new database is what you "
            "want."
        )
    if not path.parent.is_dir():
        raise ValueError(
            f"{DB_PATH_ENV}={path} names a file in {path.parent}, which is not "
            "an existing directory."
        )
    return path


DB_PATH = _resolve_db_path()


def _status_placeholders(statuses: tuple[TradeStatus, ...]) -> str:
    """SQL placeholder list matching a TradeStatus set."""
    return ", ".join("?" for _ in statuses)


def _status_values(statuses: tuple[TradeStatus, ...]) -> tuple[str, ...]:
    """The stored string values for a TradeStatus set."""
    return tuple(status.value for status in statuses)

SCHEMA = """
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker TEXT NOT NULL,
    politician_name TEXT NOT NULL,
    party TEXT,
    state TEXT,
    transaction_type TEXT NOT NULL,
    amount_range TEXT,
    transaction_date TEXT,
    disclosure_date TEXT,
    convergence_count INTEGER DEFAULT 1,
    source TEXT DEFAULT 'quiver',
    raw_data TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS filter_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER NOT NULL REFERENCES signals(id),
    filter_name TEXT NOT NULL,
    passed INTEGER NOT NULL,
    value TEXT,
    threshold TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS claude_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER REFERENCES signals(id),
    prompt_version TEXT NOT NULL,
    prompt_text TEXT NOT NULL,
    response_raw TEXT,
    action TEXT,
    confidence REAL,
    reasoning TEXT,
    risk_notes TEXT,
    suggested_stop_pct REAL,
    model TEXT,
    tokens_in INTEGER,
    tokens_out INTEGER,
    latency_ms INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER REFERENCES signals(id),
    claude_log_id INTEGER REFERENCES claude_logs(id),
    ticker TEXT NOT NULL,
    side TEXT NOT NULL DEFAULT 'buy',
    quantity INTEGER NOT NULL,
    entry_price REAL,
    fill_price REAL,
    trailing_stop_pct REAL,
    stop_price REAL,
    status TEXT NOT NULL DEFAULT 'pending',
    alpaca_order_id TEXT,
    alpaca_stop_order_id TEXT,
    prompt_version TEXT,
    opened_at TEXT,
    closed_at TEXT,
    close_price REAL,
    realized_pnl REAL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS reflections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    trade_id INTEGER REFERENCES trades(id),
    reflection_type TEXT NOT NULL,
    content TEXT NOT NULL,
    prompt_version TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS politicians (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    party TEXT,
    state TEXT,
    total_trades_tracked INTEGER DEFAULT 0,
    profitable_trades INTEGER DEFAULT 0,
    win_rate REAL DEFAULT 0.0,
    seeded_from TEXT DEFAULT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS system_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS system_state (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS equity_snapshots (
    date TEXT PRIMARY KEY,
    equity REAL NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS risk_rejections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER REFERENCES signals(id),
    ticker TEXT NOT NULL,
    rejection_reason TEXT NOT NULL,
    rule_violated TEXT NOT NULL,
    current_value TEXT,
    limit_value TEXT,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS config_changes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt_version TEXT,
    config_hash TEXT NOT NULL,
    hypothesis_entry TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS earnings_cache (
    ticker TEXT PRIMARY KEY,
    next_earnings_date TEXT,
    fetched_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_signals_dedup
    ON signals(ticker, politician_name, transaction_date);
CREATE INDEX IF NOT EXISTS idx_signals_ticker ON signals(ticker);
CREATE INDEX IF NOT EXISTS idx_signals_created ON signals(created_at);
CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status);
CREATE INDEX IF NOT EXISTS idx_trades_ticker ON trades(ticker);
CREATE INDEX IF NOT EXISTS idx_claude_logs_signal ON claude_logs(signal_id);
CREATE INDEX IF NOT EXISTS idx_claude_logs_action ON claude_logs(action);
CREATE INDEX IF NOT EXISTS idx_claude_logs_created ON claude_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_reflections_trade ON reflections(trade_id);
CREATE INDEX IF NOT EXISTS idx_risk_rejections_date ON risk_rejections(created_at);
CREATE INDEX IF NOT EXISTS idx_filter_results_created ON filter_results(created_at);
CREATE INDEX IF NOT EXISTS idx_filter_results_signal ON filter_results(signal_id);
-- filter_results is APPEND-ONLY (CH-024, strategy review 2026-08-01).
-- A UNIQUE(signal_id, filter_name) index used to make every re-evaluation
-- overwrite its predecessor, so only the last evaluation of each signal
-- survived. That silently erased evaluation history — it is why the weekly
-- reflection reported a recurring phantom "technical bypass" every Sunday,
-- and why the funnel counts in the 2026-08-01 review carried a "magnitude
-- approximate" caveat. Readers must select the latest row per
-- (signal_id, filter_name) explicitly; see get_weekly_funnel_counts.
DROP INDEX IF EXISTS idx_filter_results_dedup;
CREATE INDEX IF NOT EXISTS idx_filter_results_latest
    ON filter_results(signal_id, filter_name, created_at);
CREATE INDEX IF NOT EXISTS idx_system_events_event_type ON system_events(event_type);
"""


def get_connection() -> sqlite3.Connection:
    """Create a new database connection with standard pragmas."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db():
    """Context manager for database transactions.

    Commits on success, rolls back on exception.
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_column_exists(
    conn: sqlite3.Connection, table: str, column: str, definition: str,
) -> None:
    """Idempotent ADD COLUMN — `CREATE TABLE IF NOT EXISTS` won't alter existing tables."""
    cols = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Create all tables. Safe to call multiple times (IF NOT EXISTS)."""
    conn = get_connection()
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(SCHEMA)
        _ensure_column_exists(conn, "politicians", "seeded_from", "TEXT DEFAULT NULL")
        conn.commit()
    finally:
        conn.close()


def log_system_event(event_type: str, details: str | None = None) -> None:
    """Log a system event (startup, mode switch, halt, etc.).

    `details` is redacted before it is stored. The log file has had this
    protection since the Finnhub token reached it 923 times
    (`monitoring/logger.py`), but that is a formatter on the logging handler
    and this is a direct INSERT, so it was never covered. CH-049 began routing
    API-probe failures here, and `requests` puts the full URL — including
    `?token=` — in its exception messages. Redacting at the sink rather than at
    that one call site, because the next caller would not know to.
    """
    from monitoring.logger import redact_secrets

    if details is not None:
        details = redact_secrets(details)

    with get_db() as conn:
        conn.execute(
            "INSERT INTO system_events (event_type, details) VALUES (?, ?)",
            (event_type, details),
        )


def log_claude_call(
    signal_id: int,
    prompt_version: str,
    prompt_text: str,
    response_raw: str | None,
    decision: "ClaudeDecision | None",
    model: str,
    tokens_in: int,
    tokens_out: int,
    latency_ms: int,
) -> int:
    """Insert a row into claude_logs. Returns the log ID."""
    from core.models import ClaudeDecision  # noqa: F811

    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO claude_logs
               (signal_id, prompt_version, prompt_text, response_raw,
                action, confidence, reasoning, risk_notes, suggested_stop_pct,
                model, tokens_in, tokens_out, latency_ms)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                signal_id,
                prompt_version,
                prompt_text,
                response_raw,
                decision.action.value if decision else None,
                decision.confidence if decision else None,
                decision.reasoning if decision else None,
                decision.risk_notes if decision else None,
                decision.suggested_stop_pct if decision else None,
                model,
                tokens_in,
                tokens_out,
                latency_ms,
            ),
        )
        return cursor.lastrowid


_PAST_TRADES_QUERY = """
    SELECT t.ticker, s.politician_name, cl.action, cl.confidence,
           t.entry_price, t.close_price, t.realized_pnl,
           cl.reasoning, t.opened_at, t.closed_at
    FROM trades t
    JOIN signals s ON t.signal_id = s.id
    LEFT JOIN claude_logs cl ON t.claude_log_id = cl.id
    WHERE {where_clause}
    ORDER BY t.created_at DESC
    LIMIT ?
"""


def _query_past_trades(where_clause: str, params: tuple) -> list[dict]:
    """Shared query for past trade history lookups."""
    sql = _PAST_TRADES_QUERY.format(where_clause=where_clause)
    with get_db() as conn:
        rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]


def get_trades_by_ticker(ticker: str, limit: int = 5) -> list[dict]:
    """Fetch past trades for a ticker, most recent first."""
    return _query_past_trades("t.ticker = ?", (ticker, limit))


def get_trades_by_politician(name: str, limit: int = 5) -> list[dict]:
    """Fetch past trades where the originating signal was from this politician."""
    return _query_past_trades("s.politician_name = ?", (name, limit))


def count_trades_this_week() -> int:
    """Count trades opened since Monday 00:00 ET of the current week."""
    # Calculate Monday 00:00 ET (UTC-4 or UTC-5 depending on DST)
    # Use US/Eastern via offset approximation: UTC-4 during EDT
    from zoneinfo import ZoneInfo

    et = ZoneInfo("US/Eastern")
    now_et = datetime.now(et)
    # Monday of this week at 00:00 ET
    monday = now_et - timedelta(days=now_et.weekday())
    monday_midnight = monday.replace(hour=0, minute=0, second=0, microsecond=0)
    # Convert to UTC string for SQLite comparison
    monday_utc = monday_midnight.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    with get_db() as conn:
        # Unconfirmed trades have opened_at NULL but may well be live at the
        # broker, so they are counted by created_at instead. Counting them is
        # the fail-safe direction: an order whose outcome we do not know must
        # consume weekly capacity, or a timeout becomes a way to exceed the cap.
        row = conn.execute(
            """SELECT COUNT(*) as cnt FROM trades
               WHERE status != ?
                 AND (opened_at >= ?
                      OR (status = ? AND created_at >= ?))""",
            (
                TradeStatus.CANCELLED.value,
                monday_utc,
                TradeStatus.UNCONFIRMED.value,
                monday_utc,
            ),
        ).fetchone()
        return row["cnt"] if row else 0


# ---------------------------------------------------------------------------
# Trade lifecycle (Sprint 3)
# ---------------------------------------------------------------------------


def create_trade(
    signal_id: int,
    claude_log_id: int | None,
    ticker: str,
    quantity: int,
    entry_price: float,
    trailing_stop_pct: float,
    stop_price: float,
    prompt_version: str | None = None,
) -> int:
    """Insert a new trade record. Returns the trade ID."""
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO trades
               (signal_id, claude_log_id, ticker, quantity, entry_price,
                trailing_stop_pct, stop_price, status, prompt_version)
               VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (signal_id, claude_log_id, ticker, quantity, entry_price,
             trailing_stop_pct, stop_price, prompt_version),
        )
        return cursor.lastrowid


def update_trade_fill(
    trade_id: int,
    fill_price: float,
    alpaca_order_id: str,
    opened_at: str,
) -> None:
    """Update a trade after the buy order is filled."""
    with get_db() as conn:
        conn.execute(
            """UPDATE trades
               SET fill_price = ?, alpaca_order_id = ?, opened_at = ?, status = 'filled'
               WHERE id = ?""",
            (fill_price, alpaca_order_id, opened_at, trade_id),
        )


def update_trade_order_id(trade_id: int, alpaca_order_id: str) -> None:
    """Persist the broker order id the moment the order is accepted.

    Called before the fill poll begins so the id survives a timeout or a crash
    mid-wait. Without it, a still-live order has no durable link back to its
    trade row and can only be recovered by hand (the IBP incident).
    """
    with get_db() as conn:
        conn.execute(
            "UPDATE trades SET alpaca_order_id = ? WHERE id = ?",
            (alpaca_order_id, trade_id),
        )


def get_trades_missing_stops() -> list[dict]:
    """Open trades whose protective stop was never recorded.

    A buy that fills while stop placement fails leaves status 'filled' with a
    NULL stop id. Nothing used to revisit those rows, so the position stayed
    unprotected until an operator noticed by hand.
    """
    placeholders = _status_placeholders(CONFIRMED_OPEN_STATUSES)
    with get_db() as conn:
        rows = conn.execute(
            f"""SELECT * FROM trades
                WHERE status IN ({placeholders})
                  AND (alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = '')
                ORDER BY opened_at""",
            _status_values(CONFIRMED_OPEN_STATUSES),
        ).fetchall()
        return [dict(row) for row in rows]


def count_untraceable_trades() -> int:
    """Trades that reached the broker with no linked Claude decision.

    Critical Rule 3 asserts every trade is traceable. The only detector for a
    broken chain used to be post-trade reflection, which fires when a position
    closes — 4 times in 4 months. That latency is why claude_log_id stayed NULL
    from 2026-04-14 to 2026-08-01 without anyone noticing.
    """
    placeholders = _status_placeholders(POSSIBLY_OPEN_STATUSES)
    with get_db() as conn:
        row = conn.execute(
            f"""SELECT COUNT(*) as cnt FROM trades
                WHERE claude_log_id IS NULL
                  AND status IN ({placeholders})""",
            _status_values(POSSIBLY_OPEN_STATUSES),
        ).fetchone()
        return row["cnt"] if row else 0


def get_unconfirmed_trades() -> list[dict]:
    """Trades whose fill outcome is unknown, for the reconciler to resolve.

    Deliberately separate from get_open_trades(): these are not known to be
    open, and treating them as open would be as wrong as treating them as
    failed. Only the broker can say which they are.
    """
    with get_db() as conn:
        rows = conn.execute(
            # 'pending' is included because on_submitted persists the order id
            # while the row is still pending. If the process dies mid-poll
            # (systemd Restart= makes this plausible), the row would otherwise
            # keep a live order and be invisible to the reconciler forever.
            """SELECT * FROM trades
               WHERE status IN (?, ?) AND alpaca_order_id IS NOT NULL
               ORDER BY created_at""",
            (TradeStatus.UNCONFIRMED.value, TradeStatus.PENDING.value),
        ).fetchall()
        return [dict(row) for row in rows]


def update_trade_stop(trade_id: int, alpaca_stop_order_id: str) -> None:
    """Update a trade after the trailing stop is placed."""
    with get_db() as conn:
        conn.execute(
            """UPDATE trades
               SET alpaca_stop_order_id = ?, status = 'stop_placed'
               WHERE id = ?""",
            (alpaca_stop_order_id, trade_id),
        )


def update_trade_close(
    trade_id: int,
    close_price: float,
    realized_pnl: float,
    closed_at: str,
) -> None:
    """Update a trade when the position is closed."""
    with get_db() as conn:
        conn.execute(
            """UPDATE trades
               SET close_price = ?, realized_pnl = ?, closed_at = ?, status = 'closed'
               WHERE id = ?""",
            (close_price, realized_pnl, closed_at, trade_id),
        )


def update_trade_status(trade_id: int, status: str) -> None:
    """Update the status field of a trade."""
    with get_db() as conn:
        conn.execute(
            "UPDATE trades SET status = ? WHERE id = ?",
            (status, trade_id),
        )


def update_signal_convergence(signal_id: int, count: int) -> None:
    """Update signals.convergence_count for the given row."""
    with get_db() as conn:
        conn.execute(
            "UPDATE signals SET convergence_count = ? WHERE id = ?",
            (count, signal_id),
        )


# Sentinel: distinguishes "cache miss/stale" from a cached NULL ("no upcoming earnings").
EARNINGS_CACHE_MISS = object()


def get_cached_earnings(
    ticker: str, max_age_hours: int = 24,
) -> str | None | object:
    """Return cached next-earnings date, or EARNINGS_CACHE_MISS on miss/stale.

    A stored value of NULL means "Finnhub confirmed no upcoming earnings" and
    is returned as Python None — distinct from a cache miss. Callers should
    compare against EARNINGS_CACHE_MISS, not None.
    """
    with get_db() as conn:
        row = conn.execute(
            """SELECT next_earnings_date FROM earnings_cache
               WHERE ticker = ?
                 AND fetched_at > datetime('now', ?)""",
            (ticker, f"-{max_age_hours} hours"),
        ).fetchone()
    if row is None:
        return EARNINGS_CACHE_MISS
    return row["next_earnings_date"]


def set_cached_earnings(ticker: str, next_earnings_date: str | None) -> None:
    """Upsert an earnings_cache row. fetched_at is set to now on every write."""
    with get_db() as conn:
        conn.execute(
            """INSERT OR REPLACE INTO earnings_cache
               (ticker, next_earnings_date, fetched_at)
               VALUES (?, ?, datetime('now'))""",
            (ticker, next_earnings_date),
        )


def get_open_trades() -> list[dict]:
    """Fetch trades we know are open (CONFIRMED_OPEN_STATUSES).

    Deliberately excludes UNCONFIRMED: those may or may not be live, and heat
    or reconciliation math must not assume they are. get_unconfirmed_trades()
    is the query that owns them.
    """
    placeholders = _status_placeholders(CONFIRMED_OPEN_STATUSES)
    with get_db() as conn:
        rows = conn.execute(
            f"""SELECT * FROM trades
                WHERE status IN ({placeholders})
                ORDER BY opened_at""",
            _status_values(CONFIRMED_OPEN_STATUSES),
        ).fetchall()
        return [dict(row) for row in rows]


def get_trade_by_id(trade_id: int) -> dict | None:
    """Fetch a single trade by ID."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM trades WHERE id = ?", (trade_id,)
        ).fetchone()
        return dict(row) if row else None


def get_trade_by_alpaca_stop_id(stop_order_id: str) -> dict | None:
    """Fetch a trade by its Alpaca trailing stop order ID."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM trades WHERE alpaca_stop_order_id = ?",
            (stop_order_id,),
        ).fetchone()
        return dict(row) if row else None


def get_trade_with_context(trade_id: int) -> dict | None:
    """Fetch a trade with its full decision chain (signal + Claude log).

    Returns all fields needed for S8.1 audit trail.
    """
    with get_db() as conn:
        row = conn.execute(
            """SELECT t.*,
                      s.politician_name, s.party, s.transaction_type,
                      s.amount_range, s.disclosure_date, s.convergence_count,
                      cl.action as claude_action, cl.confidence as claude_confidence,
                      cl.reasoning as claude_reasoning, cl.risk_notes as claude_risk_notes,
                      cl.suggested_stop_pct as claude_suggested_stop_pct,
                      cl.prompt_version as claude_prompt_version
               FROM trades t
               JOIN signals s ON t.signal_id = s.id
               LEFT JOIN claude_logs cl ON t.claude_log_id = cl.id
               WHERE t.id = ?""",
            (trade_id,),
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Cycle logging (Sprint 3)
# ---------------------------------------------------------------------------


def log_cycle_start(cycle_id: str) -> None:
    """Log the start of a pipeline cycle."""
    log_system_event("cycle_start", f"cycle_id={cycle_id}")


def log_cycle_end(
    cycle_id: str,
    signals_processed: int,
    trades_executed: int,
    status: str,
) -> None:
    """Log the end of a pipeline cycle with stats."""
    details = (
        f"cycle_id={cycle_id}, signals={signals_processed}, "
        f"trades={trades_executed}, status={status}"
    )
    log_system_event("cycle_end", details)


# ---------------------------------------------------------------------------
# Daily stats (Sprint 3)
# ---------------------------------------------------------------------------


def get_daily_stats(date_str: str) -> dict:
    """Get signal/trade counts for a given date (YYYY-MM-DD).

    Returns dict with keys: signals_processed, trades_executed.
    """
    with get_db() as conn:
        sig_row = conn.execute(
            """SELECT COUNT(*) as cnt FROM signals
               WHERE created_at >= ? AND created_at < date(?, '+1 day')""",
            (date_str, date_str),
        ).fetchone()

        trade_row = conn.execute(
            """SELECT COUNT(*) as cnt FROM trades
               WHERE opened_at >= ? AND opened_at < date(?, '+1 day')
               AND status != 'cancelled'""",
            (date_str, date_str),
        ).fetchone()

        return {
            "signals_processed": sig_row["cnt"] if sig_row else 0,
            "trades_executed": trade_row["cnt"] if trade_row else 0,
        }


# ---------------------------------------------------------------------------
# Reflections (Sprint 3)
# ---------------------------------------------------------------------------


def create_reflection(
    trade_id: int | None,
    reflection_type: str,
    content: str,
    prompt_version: str | None = None,
) -> int:
    """Insert a reflection record. Returns the reflection ID.

    trade_id can be None for weekly reflections (not tied to a single trade).
    """
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO reflections (trade_id, reflection_type, content, prompt_version)
               VALUES (?, ?, ?, ?)""",
            (trade_id, reflection_type, content, prompt_version),
        )
        return cursor.lastrowid


# ---------------------------------------------------------------------------
# System state (Sprint 4 — key-value store for runtime state)
# ---------------------------------------------------------------------------


def get_system_state(key: str) -> str | None:
    """Read a value from the system_state table. Returns None if not set."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT value FROM system_state WHERE key = ?", (key,)
        ).fetchone()
        return row["value"] if row else None


def set_system_state(key: str, value: str) -> None:
    """Upsert a value in the system_state table."""
    with get_db() as conn:
        conn.execute(
            """INSERT INTO system_state (key, value, updated_at)
               VALUES (?, ?, datetime('now'))
               ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')""",
            (key, value),
        )


# ---------------------------------------------------------------------------
# Risk rejections (Sprint 4 — S9.3)
# ---------------------------------------------------------------------------


def log_risk_rejection(
    signal_id: int | None,
    ticker: str,
    rejection_reason: str,
    rule_violated: str,
    current_value: str,
    limit_value: str,
    details: str = "",
) -> int:
    """Insert a structured risk rejection record. Returns the rejection ID."""
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO risk_rejections
               (signal_id, ticker, rejection_reason, rule_violated,
                current_value, limit_value, details)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (signal_id, ticker, rejection_reason, rule_violated,
             current_value, limit_value, details),
        )
        return cursor.lastrowid


def get_daily_risk_rejections(date_str: str) -> list[dict]:
    """Fetch all risk rejections for a given date (YYYY-MM-DD)."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM risk_rejections
               WHERE created_at >= ? AND created_at < date(?, '+1 day')
               ORDER BY created_at""",
            (date_str, date_str),
        ).fetchall()
        return [dict(row) for row in rows]


def get_rejection_summary(date_str: str) -> dict[str, int]:
    """Aggregate rejection counts by reason for a given date.

    Returns e.g. {"heat_rejected": 2, "positions_full": 1}.
    """
    with get_db() as conn:
        rows = conn.execute(
            """SELECT rejection_reason, COUNT(*) as cnt
               FROM risk_rejections
               WHERE created_at >= ? AND created_at < date(?, '+1 day')
               GROUP BY rejection_reason""",
            (date_str, date_str),
        ).fetchall()
        return {row["rejection_reason"]: row["cnt"] for row in rows}


# ---------------------------------------------------------------------------
# Config changes (Sprint 4 — S12.1)
# ---------------------------------------------------------------------------


def log_config_change(
    prompt_version: str,
    config_hash: str,
    hypothesis_entry: str | None = None,
) -> int:
    """Log a config/prompt version change. Returns the change ID."""
    with get_db() as conn:
        cursor = conn.execute(
            """INSERT INTO config_changes (prompt_version, config_hash, hypothesis_entry)
               VALUES (?, ?, ?)""",
            (prompt_version, config_hash, hypothesis_entry),
        )
        return cursor.lastrowid


def get_latest_config_change() -> dict | None:
    """Fetch the most recent config change record."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM config_changes ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Weekly data queries (Sprint 4 — S10.1)
# ---------------------------------------------------------------------------


def get_weekly_signal_count(cutoff: str) -> int:
    """Count signals created since cutoff date."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) as cnt FROM signals WHERE created_at >= ?", (cutoff,)
        ).fetchone()
        return row["cnt"] if row else 0


def get_weekly_trades(cutoff: str) -> list[dict]:
    """Fetch all trades since cutoff date."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT ticker, quantity, fill_price, status, realized_pnl,
                      opened_at, closed_at
               FROM trades WHERE created_at >= ? ORDER BY created_at""",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]


# Source of truth: strategy/technical.py::run_all_filters. ATR is measurement-
# only and excluded from the gate; screening rejections (strategy/screener.py)
# never reach filter_results, so screening_passed is derived from row presence.
_TECHNICAL_GATE_FILTERS: tuple[str, ...] = ("trend", "rsi", "volume", "earnings")


def get_weekly_funnel_counts(cutoff: str) -> dict[str, int]:
    """Count signals reaching each pipeline stage since cutoff date.

    Returns keys: signals, screening_passed, technical_passed, claude_buy.
    trades_placed is derivable from get_weekly_trades(cutoff) and is intentionally
    not duplicated here.
    """
    placeholders = ",".join("?" * len(_TECHNICAL_GATE_FILTERS))
    with get_db() as conn:
        signals = conn.execute(
            "SELECT COUNT(*) AS cnt FROM signals WHERE created_at >= ?",
            (cutoff,),
        ).fetchone()["cnt"]
        screening_passed = conn.execute(
            "SELECT COUNT(DISTINCT signal_id) AS cnt FROM filter_results "
            "WHERE created_at >= ?",
            (cutoff,),
        ).fetchone()["cnt"]
        # filter_results is append-only (CH-024), so a signal re-evaluated on a
        # later scan has several rows per filter. Take only the most recent
        # verdict per (signal_id, filter_name); counting every row would let a
        # stale pass from Monday mask a fail from Thursday.
        technical_passed = conn.execute(
            f"""WITH latest AS (
                    SELECT signal_id, filter_name, passed,
                           ROW_NUMBER() OVER (
                               PARTITION BY signal_id, filter_name
                               ORDER BY created_at DESC, id DESC
                           ) AS rn
                    FROM filter_results
                    WHERE created_at >= ?
                      AND filter_name IN ({placeholders})
                )
                SELECT COUNT(*) AS cnt FROM (
                    SELECT signal_id
                    FROM latest
                    WHERE rn = 1 AND passed = 1
                    GROUP BY signal_id
                    HAVING COUNT(DISTINCT filter_name) = ?
                )""",
            (cutoff, *_TECHNICAL_GATE_FILTERS, len(_TECHNICAL_GATE_FILTERS)),
        ).fetchone()["cnt"]
        claude_buy = conn.execute(
            "SELECT COUNT(*) AS cnt FROM claude_logs "
            "WHERE action = 'BUY' AND created_at >= ?",
            (cutoff,),
        ).fetchone()["cnt"]
    return {
        "signals": signals,
        "screening_passed": screening_passed,
        "technical_passed": technical_passed,
        "claude_buy": claude_buy,
    }


def get_weekly_rejections(cutoff: str) -> list[dict]:
    """Fetch risk rejections since cutoff date."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT ticker, rejection_reason, details
               FROM risk_rejections WHERE created_at >= ?""",
            (cutoff,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_weekly_reflections(cutoff: str) -> list[str]:
    """Fetch post-trade reflection content since cutoff date."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT content FROM reflections
               WHERE reflection_type = 'post_trade' AND created_at >= ?""",
            (cutoff,),
        ).fetchall()
        return [r["content"] for r in rows]


def get_open_position_count() -> int:
    """Count currently open positions (filled or stop_placed)."""
    with get_db() as conn:
        row = conn.execute(
            f"SELECT COUNT(*) as cnt FROM trades "
            f"WHERE status IN ({_status_placeholders(CONFIRMED_OPEN_STATUSES)})",
            _status_values(CONFIRMED_OPEN_STATUSES),
        ).fetchone()
        return row["cnt"] if row else 0


def get_last_scan_at() -> str | None:
    """Return the created_at timestamp of the most recent cycle_start event."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT created_at FROM system_events "
            "WHERE event_type = 'cycle_start' "
            "ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return row["created_at"] if row else None


def get_latest_reflection_by_type(reflection_type: str) -> str | None:
    """Fetch the most recent reflection content of a given type."""
    with get_db() as conn:
        row = conn.execute(
            """SELECT content FROM reflections
               WHERE reflection_type = ?
               ORDER BY id DESC LIMIT 1""",
            (reflection_type,),
        ).fetchone()
        return row["content"] if row else None


# ---------------------------------------------------------------------------
# Equity snapshots (dashboard mirror — CH-020)
# ---------------------------------------------------------------------------


def record_equity_snapshot(date_et: str, equity: float) -> None:
    """Persist the day's equity. First write per ET date wins (INSERT OR IGNORE)."""
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO equity_snapshots (date, equity) VALUES (?, ?)",
            (date_et, equity),
        )


def get_equity_history(days: int = 90) -> list[tuple[str, float]]:
    """Return up to `days` daily equity snapshots in chronological order (oldest first)."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT date, equity FROM equity_snapshots ORDER BY date DESC LIMIT ?",
            (days,),
        ).fetchall()
    return [(row["date"], row["equity"]) for row in reversed(rows)]


def get_trades_since(cutoff_utc: str) -> list[dict]:
    """Fetch trade rows created since `cutoff_utc`, newest first.

    `cutoff_utc` is a SQLite-comparable string (e.g. 'YYYY-MM-DD HH:MM:SS').
    Returned columns are the dashboard-mirror subset used by push_state.
    """
    with get_db() as conn:
        rows = conn.execute(
            """SELECT id, ticker, side, quantity, fill_price, close_price,
                      realized_pnl, status, opened_at, closed_at, created_at
               FROM trades
               WHERE created_at >= ?
               ORDER BY created_at DESC""",
            (cutoff_utc,),
        ).fetchall()
    return [dict(r) for r in rows]


def count_completed_cycles() -> int:
    """Gate-B count: closed buy→stop→exit cycles with realized P&L recorded."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM trades "
            "WHERE status = 'closed' AND realized_pnl IS NOT NULL",
        ).fetchone()
    return row["cnt"] if row else 0
