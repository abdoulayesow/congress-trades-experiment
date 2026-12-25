"""Shared test fixtures for CapTrader."""

import logging
import sqlite3

import pytest

from data.database import SCHEMA
from strategy import phase_gate


def pytest_configure(config):
    """Keep the suite out of the production log before collection imports anything.

    `scripts/push_state.py` calls `setup_logging()` at module scope, so importing
    it (via `tests/test_push_state.py`) attaches a RotatingFileHandler rooted at
    `CWD/logs/captrader.log` to the shared "captrader" logger — and because
    `setup_logging()` returns early when the logger already has handlers, that
    handler survives for the whole session. Every test that logs afterwards writes
    fabricated fills and halts into the real operational record.

    That import happens at *collection* time, before any fixture can run, so the
    guard has to be installed here. Seeding a NullHandler makes `setup_logging()`
    take its existing early-return path — no production behaviour changes.
    """
    logger = logging.getLogger("captrader")
    logger.handlers.clear()
    logger.addHandler(logging.NullHandler())


@pytest.fixture(autouse=True)
def _keep_tests_off_the_production_log():
    """Restore the inert handler after any test that reconfigures logging."""
    logger = logging.getLogger("captrader")
    saved = list(logger.handlers)
    yield
    logger.handlers[:] = saved or [logging.NullHandler()]


@pytest.fixture(autouse=True)
def _never_touch_the_production_db(tmp_path, monkeypatch):
    """Safety net so an unfixtured test cannot open the real `captrader.db`.

    `tmp_db` is opt-in, so isolation currently depends on every test author
    remembering to request it. This points `DB_PATH` at a throwaway file for
    every test; tests that do request `tmp_db` override it with their own
    schema-initialised path.
    """
    monkeypatch.setattr("data.database.DB_PATH", tmp_path / "unconfigured.db")
    # Also set the environment variable, which is the only part of this a
    # *child* process can inherit. `setattr` above protects this interpreter;
    # anything a test spawns resolves its own path at import and would otherwise
    # land on the repo's real database.
    monkeypatch.setenv("CAPTRADER_DB_PATH", str(tmp_path / "unconfigured.db"))
    monkeypatch.setenv("CAPTRADER_DB_PATH_CREATE", "1")


@pytest.fixture
def tmp_db(tmp_path, monkeypatch):
    """Create a temporary SQLite database with the full schema."""
    db_path = tmp_path / "test.db"
    monkeypatch.setattr("data.database.DB_PATH", db_path)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript(SCHEMA)
    conn.close()
    return db_path


def insert_signal(ticker="AAPL", politician="Nancy Pelosi", tx_type="Purchase") -> int:
    """Insert a minimal signal row and return its ID."""
    import data.database as db

    with db.get_db() as conn:
        cur = conn.execute(
            "INSERT INTO signals (ticker, politician_name, transaction_type) VALUES (?, ?, ?)",
            (ticker, politician, tx_type),
        )
        return cur.lastrowid


def make_call_metadata(response_raw="{}", model="test", tokens_in=0,
                       tokens_out=0, latency_ms=0):
    """Build a metadata dict matching call_claude's return shape."""
    return {
        "response_raw": response_raw,
        "model": model,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "latency_ms": latency_ms,
    }


@pytest.fixture
def execution_authorized(tmp_path, monkeypatch):
    """Grant the CH-033 governance authorization.

    Since CH-033, `execution.enabled=true` is necessary but not sufficient to
    reach Step 5 — entries also require a marker naming the CH that authorized
    the reversal. Tests that must exercise the execution path opt in here.
    Tests that do NOT request this fixture see the production default: blocked.

    The marker is redirected into tmp_path so a test can never authorize the
    real working tree, and so a stray repo-root `.execution_authorized` cannot
    make these tests pass for the wrong reason.
    """
    marker = tmp_path / ".execution_authorized"
    marker.write_text("Authorized by CH-999 (test fixture only).\n")
    monkeypatch.setattr(phase_gate, "EXECUTION_AUTHORIZATION_FILE", marker)
    return marker
