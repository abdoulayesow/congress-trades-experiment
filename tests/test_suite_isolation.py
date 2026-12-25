"""The suite must not write to the operator's live log or database.

On 2026-08-17 a routine `pytest -q` from the project root wrote ~1,200 lines
into `logs/captrader.log`, including `TRADING HALTED: Drawdown 20.0% exceeded`
and `PARTIAL FILL: IBP canceled with 30 share(s)`. None of it happened. The
operational record is what this project reasons from when diagnosing the bot,
so fabricated fills and halts sitting in it are a correctness problem, not
untidiness.

Root cause: `scripts/push_state.py` calls `setup_logging()` at module scope, so
importing it during collection attached a RotatingFileHandler rooted at the real
log for the entire session. `tests/conftest.py::pytest_configure` now seeds an
inert handler first, which makes `setup_logging()` take its early-return path.

These tests assert the invariant directly rather than the mechanism, so they
still hold if the fix is later implemented some other way.
"""

import logging
from pathlib import Path

import data.database as db

REPO_ROOT = Path(__file__).resolve().parent.parent
PRODUCTION_LOG = REPO_ROOT / "logs" / "captrader.log"
PRODUCTION_DB = REPO_ROOT / "captrader.db"


def test_no_handler_writes_to_the_production_log():
    """No handler on the shared logger may target the operator's log file."""
    offenders = []
    for handler in logging.getLogger("captrader").handlers:
        target = getattr(handler, "baseFilename", None)
        if target and Path(target).resolve() == PRODUCTION_LOG.resolve():
            offenders.append(handler)

    assert not offenders, (
        f"{offenders} would write test output into {PRODUCTION_LOG}. "
        "Something called setup_logging() before conftest seeded its guard."
    )


def test_db_path_is_redirected_away_from_the_production_database():
    """The autouse safety net must be in force even without the tmp_db fixture.

    This test deliberately does not request `tmp_db` — that is the whole point.
    Isolation used to depend on each test author remembering to ask for it.
    """
    assert Path(db.DB_PATH).resolve() != PRODUCTION_DB.resolve(), (
        f"DB_PATH still points at {PRODUCTION_DB}; a test that writes would "
        "corrupt the live trading database."
    )


def test_writing_through_the_db_layer_does_not_reach_the_production_file(tmp_db):
    """End-to-end: a real insert lands in the temp DB, and the live file is untouched."""
    before = PRODUCTION_DB.stat().st_mtime_ns if PRODUCTION_DB.exists() else None

    with db.get_db() as conn:
        conn.execute(
            "INSERT INTO signals (ticker, politician_name, transaction_type) "
            "VALUES (?, ?, ?)",
            ("ISOLATE", "Test Filer", "Purchase"),
        )

    with db.get_db() as conn:
        row = conn.execute(
            "SELECT ticker FROM signals WHERE ticker = 'ISOLATE'"
        ).fetchone()
    assert row is not None, "insert did not land in the temporary database"

    after = PRODUCTION_DB.stat().st_mtime_ns if PRODUCTION_DB.exists() else None
    assert before == after, f"{PRODUCTION_DB} was modified by a test write"
