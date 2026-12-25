"""Which database a process talks to, and when it refuses to guess.

`data.database` used to hardcode the repo's own `captrader.db`, so anything
that imported it from the repo root wrote the operator's live records. The
suite was never at risk — `conftest.py` repoints `DB_PATH` for every test — so
these tests cover the path that pytest does not: a process started by hand, by
a script, or by an agent.

The override refuses more than it accepts, deliberately. A redirect that
silently lands on an empty database is worse than no override at all: every
read returns nothing, no fills are recorded, and `detect_orphan_stops` sees an
empty `get_open_trades()` and calls the real position's live trailing stop an
orphan.
"""

import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from data import database


@pytest.fixture
def no_override(monkeypatch):
    """Undo `conftest.py`'s autouse override so the default path is visible.

    The autouse fixture sets both variables for every test, which is what
    protects child processes; a test about the *default* has to take them back
    off.
    """
    monkeypatch.delenv(database.DB_PATH_ENV, raising=False)
    monkeypatch.delenv(database.DB_PATH_CREATE_ENV, raising=False)


@pytest.fixture
def allow_creation(monkeypatch):
    monkeypatch.setenv(database.DB_PATH_CREATE_ENV, "1")


class TestResolveDbPath:
    """The resolver, called directly. No import machinery involved."""

    def test_an_unset_variable_means_the_repo_database(self, no_override):
        assert database._resolve_db_path() == database._DEFAULT_DB_PATH

    def test_the_default_sits_beside_the_package_not_in_the_cwd(self):
        """Pins the default to the checkout, not to wherever it was launched.

        `Path("captrader.db")` would also satisfy a name check, and would mean
        a different database for every working directory.
        """
        assert database._DEFAULT_DB_PATH.is_absolute()
        assert database._DEFAULT_DB_PATH.name == "captrader.db"
        assert (
            database._DEFAULT_DB_PATH.parent
            == Path(database.__file__).resolve().parent.parent
        )

    def test_an_existing_file_is_used(self, monkeypatch, tmp_path):
        wanted = tmp_path / "elsewhere.db"
        wanted.touch()
        monkeypatch.setenv(database.DB_PATH_ENV, str(wanted))

        assert database._resolve_db_path() == wanted

    def test_a_tilde_is_expanded(self, monkeypatch, tmp_path, allow_creation):
        monkeypatch.setenv("HOME", str(tmp_path))
        monkeypatch.setenv(database.DB_PATH_ENV, "~/captrader.db")

        assert database._resolve_db_path() == tmp_path / "captrader.db"

    @pytest.mark.parametrize("value", ["", "   ", "\t"])
    def test_a_set_but_blank_variable_is_an_error_not_a_default(
        self, monkeypatch, value
    ):
        """Blank is a mistake, and falling back would hide it.

        Returning the default here would send a run the operator meant to
        redirect at the live database — the exact accident this exists to stop.
        """
        monkeypatch.setenv(database.DB_PATH_ENV, value)

        with pytest.raises(ValueError, match=database.DB_PATH_ENV):
            database._resolve_db_path()


class TestTheRefusals:
    """Each of these is a way to end up on an empty database by accident."""

    def test_a_filename_that_does_not_exist_is_refused(self, monkeypatch, tmp_path):
        """The likeliest typo: right directory, wrong filename.

        `captrader.bd` in an existing directory passes any parent-directory
        check, and SQLite then creates a 139 KB database with a full schema and
        no rows. The service starts clean and records nothing.
        """
        typo = tmp_path / "captrader.bd"
        monkeypatch.setenv(database.DB_PATH_ENV, str(typo))
        monkeypatch.delenv(database.DB_PATH_CREATE_ENV, raising=False)

        with pytest.raises(ValueError, match="Refusing to create it"):
            database._resolve_db_path()

        assert not typo.exists(), "the refusal created the file anyway"

    def test_a_new_database_is_allowed_when_asked_for_explicitly(
        self, monkeypatch, tmp_path, allow_creation
    ):
        fresh = tmp_path / "fresh.db"
        monkeypatch.setenv(database.DB_PATH_ENV, str(fresh))

        assert database._resolve_db_path() == fresh

    def test_creation_still_refuses_a_missing_directory(
        self, monkeypatch, tmp_path, allow_creation
    ):
        nowhere = tmp_path / "no-such-dir" / "captrader.db"
        monkeypatch.setenv(database.DB_PATH_ENV, str(nowhere))

        with pytest.raises(ValueError, match="not an existing directory"):
            database._resolve_db_path()

        assert not nowhere.parent.exists()

    def test_a_relative_path_is_refused(self, monkeypatch, allow_creation):
        """`CAPTRADER_DB_PATH=captrader.db` under the service's
        WorkingDirectory *is* the live database — the opposite of a redirect."""
        monkeypatch.setenv(database.DB_PATH_ENV, "captrader.db")

        with pytest.raises(ValueError, match="relative path"):
            database._resolve_db_path()

    def test_a_directory_is_refused(self, monkeypatch, tmp_path, allow_creation):
        monkeypatch.setenv(database.DB_PATH_ENV, str(tmp_path))

        with pytest.raises(ValueError, match="is a directory"):
            database._resolve_db_path()

    def test_in_memory_is_refused(self, monkeypatch, allow_creation):
        """It would pass a parent check, then lose the schema between calls:
        `get_connection()` opens a new connection every time."""
        monkeypatch.setenv(database.DB_PATH_ENV, ":memory:")

        with pytest.raises(ValueError, match="own empty database"):
            database._resolve_db_path()


class TestTheModuleActuallyHonoursIt:
    """The behavioural control: the module-level constant must follow the
    environment, not merely a helper nobody calls.

    A resolver that works while `DB_PATH` is still hardcoded would pass every
    test above, so this asks a **separate process** what it resolved. That is
    also the situation the override exists for — a script or an agent started
    by hand, outside pytest, where `conftest.py` protects nothing.

    Deliberately not `importlib.reload`: `data/database.py` defines
    `EARNINGS_CACHE_MISS = object()` and `data/market.py` compares against it
    with `is`. Reloading mints a second sentinel, the identity check in the
    already-imported `data.market` stops matching, and the sentinel leaks into
    `datetime.strptime` as a bare object — poisoning every later test in the
    session instead of failing honestly here.
    """

    REPO_ROOT = Path(database.__file__).resolve().parent.parent

    @pytest.fixture(autouse=True)
    def the_repo_database_is_never_touched(self):
        """Make a broken control fail *loudly* rather than destructively.

        These tests run real subprocesses with the override stripped, so if
        `DB_PATH` were ever hardcoded again the child would write the repo's
        own `captrader.db` — which in the live tree is the operator's records,
        on CH-032 condition 6's must-not-delete list. That is exactly what
        happened while this file was being written, and
        `tests/test_suite_isolation.py` did not catch it: it samples the
        production mtime at its own setup, and alphabetical collection puts
        this file first, so the damage precedes the sample.
        """
        live = database._DEFAULT_DB_PATH
        before = live.stat().st_mtime_ns if live.exists() else None
        yield
        after = live.stat().st_mtime_ns if live.exists() else None
        assert after == before, (
            f"{live} was created or modified by this test. The override is not "
            "being honoured, and a real database was written."
        )

    def _in_a_fresh_process(
        self, code: str, override: str | None, allow_create: bool = True
    ) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env.pop(database.DB_PATH_ENV, None)
        env.pop(database.DB_PATH_CREATE_ENV, None)
        if override is not None:
            env[database.DB_PATH_ENV] = override
        if allow_create:
            env[database.DB_PATH_CREATE_ENV] = "1"
        return subprocess.run(
            [sys.executable, "-c", code],
            cwd=self.REPO_ROOT,
            env=env,
            capture_output=True,
            text=True,
        )

    _PRINT_PATH = "from data import database; print(database.DB_PATH)"

    def test_a_fresh_process_picks_up_the_override(self, tmp_path):
        wanted = tmp_path / "fresh.db"

        done = self._in_a_fresh_process(self._PRINT_PATH, str(wanted))

        assert done.returncode == 0, done.stderr
        assert done.stdout.strip() == str(wanted)

    def test_a_fresh_process_without_the_variable_uses_the_repo_database(self):
        done = self._in_a_fresh_process(self._PRINT_PATH, None)

        assert done.returncode == 0, done.stderr
        assert done.stdout.strip() == str(self.REPO_ROOT / "captrader.db")

    def test_a_fresh_process_refuses_a_filename_that_does_not_exist(self, tmp_path):
        typo = tmp_path / "captrader.bd"

        done = self._in_a_fresh_process(
            self._PRINT_PATH, str(typo), allow_create=False
        )

        assert done.returncode != 0
        assert "Refusing to create it" in done.stderr
        assert not typo.exists()

    def test_writes_land_in_the_overridden_database(self, tmp_path):
        """The strongest statement of the whole feature: a redirected process
        must write there, and the autouse fixture above proves it did not also
        write the repo's own."""
        wanted = tmp_path / "written.db"
        code = (
            "from data.database import init_db, log_system_event; "
            "init_db(); "
            "log_system_event('test_event', 'written here, not there')"
        )

        done = self._in_a_fresh_process(code, str(wanted))

        assert done.returncode == 0, done.stderr
        assert wanted.exists(), "init_db did not use the overridden path"
        with closing(sqlite3.connect(str(wanted))) as conn:
            rows = conn.execute("SELECT event_type FROM system_events").fetchall()
        assert rows == [("test_event",)]
