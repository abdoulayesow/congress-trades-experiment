"""One-shot backfill of trades.claude_log_id via the signal_id join (traceability fix).

Historical trade rows have claude_log_id NULL because the pipeline never threaded
the id returned by log_claude_call() into create_trade() — it was hardcoded to
None from 2026-04-14 until the forward fix shipped on 2026-08-01 (strategy
review, Critical Rule 3). This script repairs the rows written before that.

Resolution is deterministic:

- exactly one claude_logs row for the trade's signal_id -> use it;
- several rows (the same signal re-evaluated on later scans) -> use the newest
  one recorded at or before the trade was opened, since that is the decision the
  trade acted on;
- no rows at all -> ABORT without writing. A trade with no decision record is a
  real traceability hole, not something to paper over with a guess.

Default behavior is DRY-RUN — prints the proposed mapping without touching the
DB. Pass --commit to land the writes. Idempotent: only rows with NULL
claude_log_id are touched.

--commit first snapshots the DB via the sqlite3 backup API (safe against the
live bot) to captrader.db.bak-claude-log-id-backfill.

Invocation:
    venv/bin/python -m scripts.backfill_claude_log_id             # dry-run
    venv/bin/python -m scripts.backfill_claude_log_id --commit    # writes

Not invoked on the scheduler — operator runs by hand.
"""

import argparse
import sqlite3
import sys
from dataclasses import dataclass

from data.database import DB_PATH, get_db

BACKUP_PATH = DB_PATH.with_name(DB_PATH.name + ".bak-claude-log-id-backfill")

# How a trade's claude_log_id was determined, for the operator-facing report.
_UNIQUE = "unique"
_NEAREST = "nearest-before-open"
_NO_MATCH = "NO MATCH"


@dataclass
class Candidate:
    claude_log_id: int
    created_at: str


@dataclass
class ProposedLink:
    trade_id: int
    ticker: str
    signal_id: int
    candidates: list[Candidate]
    resolved_id: int | None
    resolution: str

    @property
    def is_resolved(self) -> bool:
        return self.resolved_id is not None


def comparable_ts(value: str) -> str:
    """Normalise a timestamp so string comparison is chronological.

    trades.opened_at is ISO-8601 with a 'T' separator and an offset
    ("2026-07-22T17:03:20.464157+00:00"); claude_logs.created_at is SQLite's
    "YYYY-MM-DD HH:MM:SS". Both are UTC, so trimming to seconds and matching
    the separator makes them directly comparable.
    """
    return value.replace("T", " ")[:19]


def resolve_candidates(candidates: list[Candidate], anchor: str) -> tuple[int | None, str]:
    """Pick the claude_logs row a trade acted on.

    `anchor` is the trade's opened_at (or created_at when it never opened).
    With several candidates, the decision that produced the trade is the most
    recent one logged at or before that moment; later rows are re-evaluations
    of the same signal on subsequent scans.
    """
    if not candidates:
        return None, _NO_MATCH
    if len(candidates) == 1:
        return candidates[0].claude_log_id, _UNIQUE

    at_or_before = [c for c in candidates if c.created_at <= anchor]
    if not at_or_before:
        return None, _NO_MATCH
    return max(at_or_before, key=lambda c: c.created_at).claude_log_id, _NEAREST


def load_proposed_links() -> list[ProposedLink]:
    """One ProposedLink per trade with NULL claude_log_id."""
    with get_db() as conn:
        trades = conn.execute(
            """SELECT id, ticker, signal_id, opened_at, created_at FROM trades
                WHERE claude_log_id IS NULL ORDER BY id"""
        ).fetchall()
        links = []
        for t in trades:
            rows = conn.execute(
                "SELECT id, created_at FROM claude_logs WHERE signal_id = ? ORDER BY id",
                (t["signal_id"],),
            ).fetchall()
            candidates = [
                Candidate(claude_log_id=r["id"], created_at=r["created_at"])
                for r in rows
            ]
            anchor = comparable_ts(t["opened_at"] or t["created_at"])
            resolved_id, resolution = resolve_candidates(candidates, anchor)
            links.append(
                ProposedLink(
                    trade_id=t["id"],
                    ticker=t["ticker"],
                    signal_id=t["signal_id"],
                    candidates=candidates,
                    resolved_id=resolved_id,
                    resolution=resolution,
                )
            )
    return links


def print_links(links: list[ProposedLink], header: str) -> None:
    print(f"\n{header}")
    print(
        f"{'trade_id':>8} {'ticker':8} {'signal_id':>9} {'chosen':>7}  "
        f"{'how':<20} candidates"
    )
    print("-" * 82)
    for link in links:
        chosen = str(link.resolved_id) if link.is_resolved else "—"
        ids = ", ".join(str(c.claude_log_id) for c in link.candidates) or "NONE"
        flag = "" if link.is_resolved else "  <-- UNRESOLVED"
        print(
            f"{link.trade_id:>8} {link.ticker:8} {link.signal_id:>9} {chosen:>7}  "
            f"{link.resolution:<20} {ids}{flag}"
        )


def snapshot_db() -> None:
    """Copy the live DB via the sqlite3 backup API (consistent even mid-write)."""
    source = sqlite3.connect(str(DB_PATH))
    try:
        dest = sqlite3.connect(str(BACKUP_PATH))
        try:
            source.backup(dest)
        finally:
            dest.close()
    finally:
        source.close()
    print(f"DB snapshot written to {BACKUP_PATH}")


def write_links(links: list[ProposedLink]) -> int:
    """Apply the joins in a single transaction. Returns rows updated."""
    with get_db() as conn:
        # Wait briefly on a transient lock from the live bot instead of failing outright.
        conn.execute("PRAGMA busy_timeout=5000")
        for link in links:
            conn.execute(
                "UPDATE trades SET claude_log_id = ? WHERE id = ? AND claude_log_id IS NULL",
                (link.resolved_id, link.trade_id),
            )
        # Invariant scoped to the rows we targeted — a trade inserted by the bot
        # mid-run must not roll back a valid backfill.
        placeholders = ", ".join("?" for _ in links)
        remaining = conn.execute(
            f"SELECT COUNT(*) AS n FROM trades WHERE claude_log_id IS NULL AND id IN ({placeholders})",
            [link.trade_id for link in links],
        ).fetchone()["n"]
        if remaining:
            raise RuntimeError(f"{remaining} targeted trades still NULL after update; rolled back")
    return len(links)


def main(commit: bool) -> int:
    links = load_proposed_links()
    if not links:
        print("No trades with NULL claude_log_id. Nothing to do.")
        return 0

    if any(not link.is_resolved for link in links):
        print_links(links, "ABORT — unresolvable trades found; no writes performed:")
        return 1

    if commit:
        snapshot_db()
        updated = write_links(links)
        print_links(links, f"WROTE claude_log_id on {updated} trade rows:")
    else:
        print_links(links, "DRY-RUN — proposed links (pass --commit to land):")
    return 0


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument(
        "--commit",
        action="store_true",
        help="Actually write to the trades table. Default is dry-run.",
    )
    return p.parse_args()


if __name__ == "__main__":
    sys.exit(main(commit=_parse_args().commit))
