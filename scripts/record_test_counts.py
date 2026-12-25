"""Record what the test suite actually reported, so the dashboard stops guessing.

`scripts/push_state.py::_build_tests()` reads `tests_passed` / `tests_total`
from `system_state`, and nothing had ever written those two keys — so the
dashboard served its hardcoded fallback, "426 / 426", from Sprint 4 onwards
while the real suite grew past 900. A hand-maintained number drifts silently;
this wrapper makes the number a product of a run instead of a claim in a file.

Invocation (this is what `make test` runs):
    venv/bin/python -m scripts.record_test_counts

A narrower invocation still works and still reports, but **records nothing**:

    venv/bin/python -m scripts.record_test_counts tests/test_notify.py

"28 / 28 tests" on the dashboard, from one file, is the same false claim as the
426/426 this script exists to delete. Only a complete default run may write.

Three other rules it must not break:
  * Counts are written whether the suite went green or red. Leaving a stale
    green number up while the suite is failing is the fail-open shape Critical
    Rule 5 forbids — a regression has to be visible.
  * If the counts cannot be read, nothing is written. The last recorded run is
    more honest than a guess.
  * Dashboard bookkeeping may never change the suite's verdict. The exit code
    is always pytest's, and a database that refuses the write is a loud warning,
    not a failed `make test`.

Counts come from pytest's own JUnit XML, not from its stdout. Two reasons:
scraping the terminal summary made the counts a parsing problem with no ground
truth (`1 passed, 1 error` for a single test with a failing teardown would have
been recorded as 2 tests), and the XML names each test case individually, so a
test is counted once however many phases reported on it.
"""

import sqlite3
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

# What `make test` runs, and the *only* argument list allowed to record. Keep it
# in step with the Makefile's `test` target.
DEFAULT_PYTEST_ARGS: tuple[str, ...] = ("tests/", "-v")

# The system_state keys push_state.py reads. Changing either name here without
# changing it there puts the fallback back on the dashboard.
TESTS_PASSED_KEY = "tests_passed"
TESTS_TOTAL_KEY = "tests_total"

# pytest.ExitCode.OK and .TESTS_FAILED — the only two that mean "the session
# ran to completion and its tally is the whole suite". INTERRUPTED (2),
# INTERNAL_ERROR (3), USAGE_ERROR (4) and NO_TESTS_COLLECTED (5) all mean the
# number on the dashboard would describe a run that did not finish.
PYTEST_COMPLETED_SESSION_CODES = frozenset({0, 1})

# A `<testcase>` carrying any of these did not pass. `skipped` covers both
# `pytest.mark.skip` and `xfail` — pytest writes xfails as
# `<skipped type="pytest.xfail">`, so an xfail counts toward the total and not
# toward passed. An `xpass` has no child element, so it counts as passed.
NON_PASSING_TAGS = frozenset({"failure", "error", "skipped"})

JUNIT_REPORT_FILENAME = "pytest-report.xml"
# Both spellings pytest accepts. If the operator asked for their own report we
# leave it alone rather than overwrite it with ours.
JUNIT_OPTIONS = ("--junitxml", "--junit-xml")

NO_COUNTS_MESSAGE = (
    "record_test_counts: pytest wrote no readable result file — test counts "
    "left unchanged. The run crashed, was interrupted, or collected nothing."
)
OWN_REPORT_MESSAGE = (
    "record_test_counts: you supplied your own --junitxml, so no counts were "
    "collected and nothing was recorded; your report file is untouched."
)


@dataclass(frozen=True)
class TestCounts:
    """One entry per test case that ran: `passed`, and `total` including the rest."""

    passed: int
    total: int


def _has_own_junit_report(pytest_args: Sequence[str]) -> bool:
    return any(
        arg == option or arg.startswith(f"{option}=")
        for arg in pytest_args
        for option in JUNIT_OPTIONS
    )


def _counts_from_junit_report(report_path: Path) -> TestCounts | None:
    """Counts from pytest's JUnit XML, or None if it is missing or unreadable.

    Test cases are keyed on (classname, name) because pytest emits a second
    `<testcase>` element for the same test when two phases report — a call
    failure plus a teardown error. Deduplicating is what keeps `total` a count
    of tests rather than a count of reports.
    """
    try:
        root = ET.parse(report_path).getroot()
    except (OSError, ET.ParseError):
        return None

    passed_by_test: dict[tuple[str, str], bool] = {}
    for case in root.iter("testcase"):
        key = (case.get("classname", ""), case.get("name", ""))
        case_passed = all(child.tag not in NON_PASSING_TAGS for child in case)
        passed_by_test[key] = passed_by_test.get(key, True) and case_passed

    if not passed_by_test:
        return None
    return TestCounts(
        passed=sum(passed_by_test.values()), total=len(passed_by_test)
    )


def _run_pytest(pytest_args: Sequence[str], report_path: Path | None) -> int:
    """Run pytest in a child process, streaming its output; return its exit code.

    Output is echoed line by line as it arrives, so `make test` still shows
    progress rather than 80 seconds of silence. The counting happens in the
    *parent* afterwards, from `report_path` — inside the pytest process
    `tests/conftest.py` has repointed the database at a throwaway file.
    """
    command = [sys.executable, "-m", "pytest", *pytest_args]
    if report_path is not None:
        command.append(f"--junitxml={report_path}")
    with subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    ) as process:
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
    return process.returncode


def _why_not_recordable(
    pytest_args: Sequence[str], returncode: int
) -> str | None:
    """Why this run's counts must not reach the dashboard, or None if they may."""
    if list(pytest_args) != list(DEFAULT_PYTEST_ARGS):
        return (
            f"this was a partial run ({' '.join(pytest_args)}), not the whole "
            f"suite ({' '.join(DEFAULT_PYTEST_ARGS)})"
        )
    if returncode not in PYTEST_COMPLETED_SESSION_CODES:
        return f"pytest exited {returncode}, so the session did not complete"
    return None


def _record(counts: TestCounts) -> bool:
    """Write the counts to `system_state`. False (loudly) if the write failed.

    `data.database` is imported here rather than at module scope on purpose: it
    resolves `CAPTRADER_DB_PATH` at import time and raises on a path it refuses,
    and a dashboard bookkeeping problem must not stop the suite from running or
    from reporting. A checkout whose database has no schema is the common case — a
    fresh clone, a git worktree, or the scratch database a reviewer is told to
    use — and a green suite must not report as a failed `make test` there.
    """
    try:
        from data import database

        database.set_system_state(TESTS_PASSED_KEY, str(counts.passed))
        database.set_system_state(TESTS_TOTAL_KEY, str(counts.total))
    except (sqlite3.Error, ValueError) as exc:
        where = _configured_database_description()
        print(
            f"record_test_counts: WARN could not record {counts.passed} passed "
            f"/ {counts.total} total in {where}: {exc}. The dashboard will keep "
            "showing its previous value; pytest's own verdict is unaffected.",
            file=sys.stderr,
        )
        return False
    return True


def _configured_database_description() -> str:
    """The database path for the warning, without re-raising what just failed."""
    try:
        from data import database

        return str(database.DB_PATH)
    except ValueError as exc:
        return f"the configured database (unresolvable: {exc})"


def main(
    argv: Sequence[str] | None = None,
    runner: Callable[[Sequence[str], Path | None], int] = _run_pytest,
) -> int:
    """Run the suite, record a complete run's counts, exit with pytest's code.

    `runner` is injected so the unit tests can exercise the recording decisions
    without paying for a full suite run.
    """
    pytest_args = list(argv) if argv else list(DEFAULT_PYTEST_ARGS)

    with tempfile.TemporaryDirectory(prefix="record-test-counts-") as workdir:
        report_path = (
            None
            if _has_own_junit_report(pytest_args)
            else Path(workdir) / JUNIT_REPORT_FILENAME
        )
        returncode = runner(pytest_args, report_path)

        if report_path is None:
            print(OWN_REPORT_MESSAGE, file=sys.stderr)
            return returncode

        counts = _counts_from_junit_report(report_path)

    if counts is None:
        print(NO_COUNTS_MESSAGE, file=sys.stderr)
        return returncode

    reason = _why_not_recordable(pytest_args, returncode)
    if reason is not None:
        print(
            f"record_test_counts: {counts.passed} passed / {counts.total} total "
            f"— not recorded: {reason}.",
            file=sys.stderr,
        )
        return returncode

    if _record(counts):
        print(
            f"record_test_counts: recorded {counts.passed} passed / "
            f"{counts.total} total.",
            file=sys.stderr,
        )
    return returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
