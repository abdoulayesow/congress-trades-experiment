"""Tests for scripts/record_test_counts.py — the dashboard's test counts.

The defect this guards against was not a crash: `tests_passed`/`tests_total`
were never written by anything, so the dashboard served push_state's 426/426
fallback for months while the suite grew past 900. Nobody noticed because a
plausible number looks like a measured one. Two near-misses in review were the
same shape — a one-file run recording "28 / 28", and a `1 passed, 1 error`
teardown recording two tests — so most of what is pinned here is *which* runs
are allowed to write at all, and what a recorded number means.

Controls are over behaviour, never source text: what landed in `system_state`,
what the process exited with, and (for streaming) whether the operator saw a
line before the child process ended.
"""

import os
import sqlite3
import sys
from pathlib import Path
from typing import Callable, Sequence

import pytest

from data.database import SCHEMA, get_system_state
from scripts import record_test_counts
from scripts.record_test_counts import (
    DEFAULT_PYTEST_ARGS,
    TESTS_PASSED_KEY,
    TESTS_TOTAL_KEY,
    main,
)

CLASSNAME = "tests.test_thing"

# pytest's exit codes for a session that did not run to completion.
INCOMPLETE_SESSION_CODES = [2, 3, 4, 5]

STREAM_MARKER = "STREAM_MARKER"
STREAM_SENTINEL_ENV = "RECORD_TEST_COUNTS_STREAM_SENTINEL"

# Six tests: 2 plain passes, an xfail, an xpass, a skip, and one that prints a
# summary-shaped decoy line. Counts to 4 passed / 6 total, exit code 0.
TINY_GREEN_SUITE = '''
import pytest


def test_one():
    assert True


def test_two():
    assert True


@pytest.mark.xfail(reason="deliberate — in the total, not in passed")
def test_xfail():
    assert False


@pytest.mark.xfail(reason="deliberate — an unexpected pass is still a pass")
def test_xpass():
    assert True


@pytest.mark.skip(reason="deliberate — a skip is a test that ran")
def test_skip():
    pass


def test_prints_a_decoy_summary():
    """Counts must come from the XML report, never from this line."""
    print("=========== 999 passed, 999 failed in 1.00s ===========")
'''

# Two tests, one of which fails *and* errors in teardown — pytest's stdout calls
# that "2 failed, 1 error". Counts to 0 passed / 2 total, exit code 1.
TINY_RED_SUITE = '''
import pytest


def test_boom():
    assert False


@pytest.fixture
def boom_teardown():
    yield
    raise RuntimeError("teardown boom")


def test_fails_and_teardown_errors(boom_teardown):
    assert False
'''

# Passes only if the parent echoed its marker while it was still running.
TINY_STREAMING_SUITE = f'''
import os
import pathlib
import time

SENTINEL = pathlib.Path(os.environ["{STREAM_SENTINEL_ENV}"])
TIMEOUT_SECONDS = 15


def test_the_parent_echoes_this_line_before_the_run_ends():
    print("{STREAM_MARKER}", flush=True)
    deadline = time.monotonic() + TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if SENTINEL.exists():
            return
        time.sleep(0.05)
    raise AssertionError("the parent never echoed the marker: output was buffered")
'''


def junit_report(*cases: tuple[str, str | None]) -> str:
    """Minimal JUnit XML in pytest's shape: (test name, non-passing tag or None).

    Repeating a name is how pytest reports one test whose call and teardown both
    had something to say, so repeating it here is deliberate.
    """
    elements = "".join(
        f'<testcase classname="{CLASSNAME}" name="{name}">'
        + (f'<{tag} message="deliberate" />' if tag else "")
        + "</testcase>"
        for name, tag in cases
    )
    return (
        '<?xml version="1.0" encoding="utf-8"?>'
        f'<testsuites><testsuite name="pytest">{elements}</testsuite></testsuites>'
    )


def fake_runner(
    returncode: int,
    report: str | None,
    seen: list[tuple[list[str], Path | None]] | None = None,
) -> Callable[[Sequence[str], Path | None], int]:
    """A stand-in for the pytest subprocess, so unit tests cost milliseconds.

    `report` is the JUnit XML the child would have written, or None for a child
    that wrote nothing (crashed, interrupted, collected nothing).
    """

    def run(pytest_args: Sequence[str], report_path: Path | None) -> int:
        if seen is not None:
            seen.append((list(pytest_args), report_path))
        if report is not None and report_path is not None:
            report_path.write_text(report)
        return returncode

    return run


def recorded() -> tuple[str | None, str | None]:
    """What is actually in `system_state` — the only thing the dashboard reads."""
    return get_system_state(TESTS_PASSED_KEY), get_system_state(TESTS_TOTAL_KEY)


GREEN_REPORT = junit_report(
    ("test_a", None), ("test_b", None), ("test_c", None), ("test_x", "skipped")
)


class TestCompleteRunRecords:
    def test_a_complete_green_run_records_what_pytest_reported(self, tmp_db):
        assert main([], runner=fake_runner(0, GREEN_REPORT)) == 0

        assert recorded() == ("3", "4")

    def test_a_failing_run_still_records_and_records_it_honestly(self, tmp_db):
        """A green number left up while the suite is red is fail-open."""
        main([], runner=fake_runner(0, GREEN_REPORT))

        failing = junit_report(("test_a", None), ("test_b", "failure"))
        assert main([], runner=fake_runner(1, failing)) == 1

        assert recorded() == ("1", "2")

    def test_an_xfail_is_in_the_total_but_not_in_passed(self, tmp_db):
        report = junit_report(("test_a", None), ("test_x", "skipped"))

        main([], runner=fake_runner(0, report))

        assert recorded() == ("1", "2")

    def test_an_error_is_in_the_total_but_not_in_passed(self, tmp_db):
        report = junit_report(("test_a", None), ("test_e", "error"))

        main([], runner=fake_runner(1, report))

        assert recorded() == ("1", "2")


class TestCountsAreTestsNotReports:
    """`tests_total` is a count of tests. pytest's stdout tally is not."""

    def test_a_test_that_passes_then_errors_in_teardown_counts_once(self, tmp_db):
        # pytest's summary line for this is "1 passed, 1 error".
        report = junit_report(("test_a", None), ("test_a", "error"))

        main([], runner=fake_runner(1, report))

        assert recorded() == ("0", "1")

    def test_a_test_that_fails_then_errors_in_teardown_counts_once(self, tmp_db):
        report = junit_report(("test_a", "failure"), ("test_a", "error"))

        main([], runner=fake_runner(1, report))

        assert recorded() == ("0", "1")

    def test_the_same_name_in_a_different_class_is_a_different_test(self, tmp_db):
        report = (
            '<?xml version="1.0" encoding="utf-8"?><testsuites>'
            '<testsuite name="pytest">'
            '<testcase classname="tests.test_one" name="test_a" />'
            '<testcase classname="tests.test_two" name="test_a" />'
            "</testsuite></testsuites>"
        )

        main([], runner=fake_runner(0, report))

        assert recorded() == ("2", "2")


class TestPartialRunRecordsNothing:
    """One file's count must never be published as the suite's count."""

    def test_a_named_file_reports_but_does_not_record(self, tmp_db, capsys):
        assert main(["tests/test_notify.py"], runner=fake_runner(0, GREEN_REPORT)) == 0

        assert recorded() == (None, None)
        stderr = capsys.readouterr().err
        assert "3 passed / 4 total" in stderr
        assert "not recorded" in stderr
        assert "partial run" in stderr

    def test_an_extra_flag_makes_it_a_partial_run(self, tmp_db):
        args = [*DEFAULT_PYTEST_ARGS, "-x"]

        main(args, runner=fake_runner(0, GREEN_REPORT))

        assert recorded() == (None, None)

    def test_a_previous_recording_survives_a_partial_run(self, tmp_db):
        main([], runner=fake_runner(0, GREEN_REPORT))

        main(["tests/test_notify.py"], runner=fake_runner(0, junit_report(("t", None))))

        assert recorded() == ("3", "4")


class TestIncompleteSessionRecordsNothing:
    @pytest.mark.parametrize("returncode", INCOMPLETE_SESSION_CODES)
    def test_a_session_that_did_not_complete_does_not_record(
        self, returncode, tmp_db, capsys
    ):
        assert main([], runner=fake_runner(returncode, GREEN_REPORT)) == returncode

        assert recorded() == (None, None)
        assert "did not complete" in capsys.readouterr().err


class TestUnreadableReport:
    def test_a_child_that_wrote_no_report_records_nothing(self, tmp_db, capsys):
        assert main([], runner=fake_runner(2, None)) == 2

        assert recorded() == (None, None)
        assert "no readable result file" in capsys.readouterr().err

    def test_a_truncated_report_records_nothing(self, tmp_db, capsys):
        assert main([], runner=fake_runner(0, "<testsuites><testsuite")) == 0

        assert recorded() == (None, None)
        assert "no readable result file" in capsys.readouterr().err

    def test_a_report_with_no_test_cases_records_nothing(self, tmp_db, capsys):
        """`no tests ran` is not a measurement of zero tests.

        Exit code 0 deliberately: pytest's own code for this is 5, which the
        session gate already refuses, and that would make this test pass
        whatever the counting code did with an empty report.
        """
        assert main([], runner=fake_runner(0, junit_report())) == 0

        assert recorded() == (None, None)
        assert "no readable result file" in capsys.readouterr().err

    def test_a_previous_recording_survives_an_unreadable_report(self, tmp_db):
        main([], runner=fake_runner(0, GREEN_REPORT))

        main([], runner=fake_runner(2, None))

        assert recorded() == ("3", "4")


class TestOperatorSuppliedReport:
    @pytest.mark.parametrize(
        "flag", ["--junitxml=mine.xml", "--junit-xml=mine.xml", "--junitxml"]
    )
    def test_their_own_report_file_is_not_overwritten_or_counted(
        self, flag, tmp_db, capsys
    ):
        seen: list[tuple[list[str], Path | None]] = []

        assert main([*DEFAULT_PYTEST_ARGS, flag], runner=fake_runner(0, GREEN_REPORT, seen)) == 0

        # No report path was requested, so nothing of ours was written.
        assert seen[0][1] is None
        assert recorded() == (None, None)
        assert "your report file is untouched" in capsys.readouterr().err


class TestDatabaseFailure:
    """A dashboard bookkeeping failure must not become the suite's verdict."""

    def test_a_database_with_no_schema_warns_and_keeps_pytests_code(
        self, tmp_path, monkeypatch, capsys
    ):
        schemaless = tmp_path / "no-schema.db"
        schemaless.touch()
        monkeypatch.setattr("data.database.DB_PATH", schemaless)

        assert main([], runner=fake_runner(1, GREEN_REPORT)) == 1

        stderr = capsys.readouterr().err
        assert "WARN could not record" in stderr
        assert str(schemaless) in stderr
        assert "recorded 3 passed" not in stderr

    def test_a_read_only_database_warns_and_keeps_pytests_code(
        self, tmp_path, monkeypatch, capsys
    ):
        readonly = tmp_path / "read-only.db"
        connection = sqlite3.connect(readonly)
        connection.executescript(SCHEMA)
        connection.close()
        os.chmod(readonly, 0o444)
        monkeypatch.setattr("data.database.DB_PATH", readonly)

        assert main([], runner=fake_runner(0, GREEN_REPORT)) == 0

        stderr = capsys.readouterr().err
        assert "WARN could not record" in stderr
        assert str(readonly) in stderr

    def test_a_write_failure_leaves_the_previous_value_alone(
        self, tmp_db, tmp_path, monkeypatch
    ):
        main([], runner=fake_runner(0, GREEN_REPORT))

        schemaless = tmp_path / "no-schema.db"
        schemaless.touch()
        with monkeypatch.context() as repointed:
            repointed.setattr("data.database.DB_PATH", schemaless)
            main([], runner=fake_runner(0, junit_report(("t", None))))

        assert recorded() == ("3", "4")


class TestExitCode:
    @pytest.mark.parametrize("returncode", [0, 1, 2, 3, 4, 5])
    def test_exits_with_pytests_return_code(self, returncode, tmp_db):
        """`make test` must still fail the build when the suite fails."""
        assert main([], runner=fake_runner(returncode, GREEN_REPORT)) == returncode


class TestArguments:
    def test_forwards_the_arguments_it_was_given(self, tmp_db):
        seen: list[tuple[list[str], Path | None]] = []

        main(["tests/test_notify.py", "-x"], runner=fake_runner(0, GREEN_REPORT, seen))

        assert seen[0][0] == ["tests/test_notify.py", "-x"]

    def test_defaults_to_the_make_test_invocation(self, tmp_db):
        seen: list[tuple[list[str], Path | None]] = []

        main([], runner=fake_runner(0, GREEN_REPORT, seen))

        assert seen[0][0] == list(DEFAULT_PYTEST_ARGS)


class _AcknowledgingStream:
    """Creates `sentinel` the instant the marker arrives, and records everything."""

    def __init__(self, sentinel: Path) -> None:
        self.sentinel = sentinel
        self.chunks: list[str] = []

    def write(self, chunk: str) -> int:
        self.chunks.append(chunk)
        if STREAM_MARKER in chunk and not self.sentinel.exists():
            self.sentinel.write_text("seen\n")
        return len(chunk)

    def flush(self) -> None:
        pass


class TestRealSubprocess:
    """The default runner, against throwaway suites rather than the real one."""

    def _as_the_default_run(self, monkeypatch, suite: Path) -> None:
        """Make this tiny suite *be* the default run, so the gate lets it record."""
        monkeypatch.setattr(
            record_test_counts,
            "DEFAULT_PYTEST_ARGS",
            # `-s` so the decoy test's summary-shaped print really does reach
            # the parent's stdout — otherwise the decoy proves nothing.
            (str(suite), "-v", "-s", "-p", "no:cacheprovider"),
        )

    def test_records_a_real_green_run(self, tmp_db, tmp_path, monkeypatch, capsys):
        suite = tmp_path / "test_tiny_green.py"
        suite.write_text(TINY_GREEN_SUITE)
        self._as_the_default_run(monkeypatch, suite)

        assert main([]) == 0

        # 2 passes + 1 xpass + 1 decoy printer passed; xfail and skip did not.
        assert recorded() == ("4", "6")
        # The decoy's "999 passed, 999 failed" really was streamed to the
        # operator — and ignored, because counting does not read stdout.
        assert "999 passed, 999 failed" in capsys.readouterr().out

    def test_records_a_real_red_run_and_returns_its_failure(
        self, tmp_db, tmp_path, monkeypatch
    ):
        suite = tmp_path / "test_tiny_red.py"
        suite.write_text(TINY_RED_SUITE)
        self._as_the_default_run(monkeypatch, suite)

        assert main([]) == 1

        # pytest's own summary says "2 failed, 1 error" — that is 2 tests.
        assert recorded() == ("0", "2")

    def test_a_real_partial_run_reports_but_records_nothing(
        self, tmp_db, tmp_path, capsys
    ):
        suite = tmp_path / "test_tiny_green.py"
        suite.write_text(TINY_GREEN_SUITE)

        assert main([str(suite), "-p", "no:cacheprovider"]) == 0

        assert recorded() == (None, None)
        assert "4 passed / 6 total — not recorded" in capsys.readouterr().err

    def test_output_reaches_the_operator_before_the_run_ends(
        self, tmp_db, tmp_path, monkeypatch
    ):
        """A buffered implementation fails this: the child waits and gives up.

        `capsys`-style assertions cannot tell streaming from buffering, because
        both leave the same text behind once the process has exited.
        """
        suite = tmp_path / "test_tiny_stream.py"
        suite.write_text(TINY_STREAMING_SUITE)
        sentinel = tmp_path / "parent-echoed-the-marker"
        monkeypatch.setenv(STREAM_SENTINEL_ENV, str(sentinel))
        sink = _AcknowledgingStream(sentinel)
        monkeypatch.setattr(sys, "stdout", sink)

        returncode = main([str(suite), "-s", "-p", "no:cacheprovider"])

        assert sentinel.exists(), "the parent never echoed the marker"
        assert returncode == 0, "the child timed out waiting for the parent's echo"


class TestPushStateContract:
    """The original defect was a key nobody wrote. Pin the key names together."""

    def test_push_state_serves_the_recorded_counts(self, tmp_db):
        from scripts.push_state import _build_tests

        main([], runner=fake_runner(0, GREEN_REPORT))

        assert _build_tests() == {"passed": 3, "total": 4}

    def test_unrecorded_database_shows_an_obvious_placeholder(self, tmp_db):
        from scripts.push_state import _build_tests

        # Nothing recorded: the fallback must not look like a real suite.
        assert _build_tests() == {"passed": 0, "total": 0}
