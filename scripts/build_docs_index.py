"""Generate ``docs/README.md`` — the navigable index of this project's documents.

Forty-three documents sit under ``docs/`` and the only way to find one is to
already know its name: CLAUDE.md names four, the other thirty-nine are reachable
only by ``ls``. A hand-maintained index would answer that, and would then go
stale silently — which is the project's central lesson, that a claim in a binding
document is not evidence (``docs/FINAL_RETROSPECTIVE.md``). So this index is
generated, and ``scripts/check_doc_claims.py`` fails when the file on disk is no
longer what this script would write. The index is a derived artifact with a
checker, not a promise.

Output is deterministic and, more than that, **stable**: no generation timestamp
and no per-document commit date, so the rendered bytes change only when the set
of documents, their titles or their statuses change. Both omissions are the same
guard against the same failure — a check that fires on routine work is a check
that gets switched off (PERSONAS.md F1, alarm fatigue). The timestamp would have
made it fire daily; the commit date made it fire on every commit under `docs/`,
which CI caught.

Two things this depends on, both deliberate:

- **A full git history.** Dates come from ``git log -1`` per document, so in a
  shallow clone (``--depth 1``) every document carries the one commit's date and
  the rendered index differs from the committed one, making ``--check`` exit 7.
  Determinism is a claim about a full checkout, not about any checkout. CI clones
  shallow by default; a ``docs-check`` job needs ``fetch-depth: 0``.
- **Every document under docs/ committed.** An uncommitted document has no date,
  and rather than invent one this refuses to render at all — which also fails the
  staleness check until the document is committed.

Invocation:
    venv/bin/python -m scripts.build_docs_index            # writes docs/README.md
    venv/bin/python -m scripts.build_docs_index --check    # silent; exit 7 if stale

Exit codes: 0 written / current; 5 git metadata unavailable or the hand-kept
status map has gone stale; 6 no documents found; 7 --check found the index stale
or absent.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# The index is itself under docs/, so it must never index itself: if it did, the
# file's own presence would change what the generator produces and the "is the
# index current" check could never pass.
DOCS_DIR_RELPATH = "docs"
DOCS_INDEX_RELPATH = "docs/README.md"
REGENERATE_COMMAND = "venv/bin/python -m scripts.build_docs_index"

EXIT_OK = 0
EXIT_BUILD_ERROR = 5
EXIT_NOTHING_TO_INDEX = 6
EXIT_STALE = 7

STATUS_LIVE = "LIVE"
STATUS_CLOSED_ERA = "CLOSED-ERA"
STATUS_SUPERSEDED = "SUPERSEDED"

# CH-032's `stop` was accepted on this date; the trading program closed with it.
# A document last touched before then was written for a program that no longer
# runs, which is what CLOSED-ERA means.
PROGRAM_CLOSURE_DATE = "2026-09-02"

# The four binding source-of-truth documents, in the order CLAUDE.md lists them.
# Three live under docs/project/ and the fourth does not; that asymmetry is real
# and nothing here moves a file to tidy it.
BINDING_DOCS = (
    "docs/project/VISION.md",
    "docs/project/PERSONAS.md",
    "docs/project/STORY_MAP.md",
    "docs/RISK_RESEARCH.md",
)

# Documents whose status the commit date gets WRONG. Deliberately short: every
# other document is classified by date alone (see `_status_for`), so this map
# does not need an entry per document and must not grow one.
STATUS_OVERRIDES = {
    # Binding today despite an April commit date. That is not the same as being
    # a historical record. (The public copy withdrew one claim, S4.)
    "docs/project/PERSONAS.md": STATUS_LIVE,
    # The framework every panel convened today runs under (CLAUDE.md,
    # "Governance"), last edited before the closure.
    "docs/STRATEGY_REVIEW.md": STATUS_LIVE,
    # The dashboard it designs is deployed and in use.
    "docs/DASHBOARD_DESIGN.md": STATUS_LIVE,
    # Everything below describes the Trend Program (VISION Amendment A2),
    # dropped 2026-10-17: CH-038/CH-038b closed `superseded` and no S14 code was
    # ever written. Recent commit dates, dead subject matter — the one case
    # where recency is actively misleading.
    "docs/TREND_PROGRAM_AMENDMENT.md": STATUS_SUPERSEDED,
    "docs/CH036_EVIDENCE_PACK.md": STATUS_SUPERSEDED,
    "docs/CH036_PANEL_POSITIONS.md": STATUS_SUPERSEDED,
    "docs/CH037_PANEL_POSITIONS.md": STATUS_SUPERSEDED,
    "docs/CH038_PANEL_POSITIONS.md": STATUS_SUPERSEDED,
}

# Governance documents, named explicitly because no filename rule separates them
# from the studies.
GOVERNANCE_DOCS = frozenset(
    {
        "docs/CHANGE_HYPOTHESIS.md",
        "docs/STRATEGY_REVIEW.md",
        "docs/REVIEW_ECONOMICS.md",
        "docs/PROJECT_CONTEXT.md",
        "docs/FINAL_RETROSPECTIVE.md",
    },
)

# Grouping is by rule, not by a per-file table, so a new document lands in a
# sensible section without an edit here. First match wins; the last entry is a
# catch-all, so every document is placed.
GROUP_RULES = (
    ("Binding source-of-truth documents", lambda rel, name: rel in BINDING_DOCS),
    ("Governance and process", lambda rel, name: rel in GOVERNANCE_DOCS),
    (
        "Pre-registrations",
        lambda rel, name: "PREDECLARATION" in name or "PREREGISTRATION" in name,
    ),
    (
        "Strategy-review panels",
        lambda rel, name: "PANEL_POSITIONS" in name or "EVIDENCE_PACK" in name,
    ),
    (
        "Studies and measurement",
        lambda rel, name: any(
            token in name
            for token in ("STUDY", "COMPARISON", "CORROBORATION", "SCREEN", "AUDIT")
        ),
    ),
    ("Phase records", lambda rel, name: name.startswith("PHASE1")),
    ("VISION amendments", lambda rel, name: "AMENDMENT" in name),
    ("Work notes", lambda rel, name: rel.startswith("docs/worknotes/")),
    (
        "Improvement proposals and surveys",
        lambda rel, name: rel.startswith("docs/improvements/"),
    ),
    ("Operations and design", lambda rel, name: True),
)

_HEADING_RE = re.compile(r"^#\s+(.+?)\s*$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# The header names only what lives in this repository's own scripts. An earlier
# version claimed "`make docs-check` fails when this file is stale" while no such
# target existed — a false claim about a guard, baked into the artifact whose
# purpose is to stop false claims about guards (docs/FINAL_RETROSPECTIVE.md).
HEADER = f"""<!-- GENERATED FILE — do not edit by hand. -->
<!-- Generated by scripts/build_docs_index.py. Regenerate with: -->
<!--     {REGENERATE_COMMAND} -->
<!-- scripts/check_doc_claims.py exits non-zero while this file differs. -->
"""

LEGEND = f"""Every document under `docs/`, grouped, with its own title and a status tag:

- **{STATUS_LIVE}** — in force today.
- **{STATUS_CLOSED_ERA}** — written before the trading program closed on {PROGRAM_CLOSURE_DATE}
  and kept as the record of that era. Read it as history, not as instruction.
- **{STATUS_SUPERSEDED}** — the thing it describes was dropped or replaced.

A document's status is derived from the date of its last commit, against the
closure date above; that date is not printed here, so editing a document does not
by itself make this file stale. `git log -1 --date=short -- <file>` has it.

The four binding source-of-truth documents come first. They win over every other
document in this tree, this index included.
"""


class IndexBuildError(RuntimeError):
    """The index cannot be rendered truthfully — render nothing rather than guess."""


class NoDocumentsError(IndexBuildError):
    """There is nothing under docs/ to index, which earns its own exit code."""


# ---------------------------------------------------------------------------
# Document discovery and metadata
# ---------------------------------------------------------------------------


def find_docs(root: Path) -> list[str]:
    """Repo-relative paths of every indexable document, sorted.

    Sorted rather than walk-ordered: `os.walk` returns directory entries in
    filesystem order, which differs between machines and would make the output
    non-deterministic.
    """
    docs_dir = root / DOCS_DIR_RELPATH
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(docs_dir):
        dirnames.sort()
        for filename in filenames:
            if not filename.endswith(".md"):
                continue
            rel = (Path(dirpath) / filename).relative_to(root).as_posix()
            if rel == DOCS_INDEX_RELPATH:
                continue
            found.append(rel)
    return sorted(found)


def first_heading(path: Path) -> str:
    """The document's own first `# ` heading, or its filename if it has none."""
    try:
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                match = _HEADING_RE.match(line)
                if match:
                    return match.group(1)
    except OSError as e:
        raise IndexBuildError(f"cannot read {path}: {e}") from e
    return path.name


def last_commit_date(root: Path, relpath: str) -> str:
    """`YYYY-MM-DD` of the document's last commit.

    Raises rather than substituting a placeholder: a placeholder would make the
    generated bytes depend on whether git happened to answer, and the staleness
    check would then pass or fail by environment instead of by content.
    """
    try:
        completed = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "log",
                "-1",
                "--format=%ad",
                "--date=short",
                "--",
                relpath,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as e:
        raise IndexBuildError(f"git is not available: {e}") from e
    if completed.returncode != 0:
        raise IndexBuildError(
            f"git log failed for {relpath}: {completed.stderr.strip()}",
        )
    date = completed.stdout.strip()
    if not _DATE_RE.match(date):
        raise IndexBuildError(
            f"no commit date for {relpath} — commit it before regenerating the "
            f"index, or the index is not reproducible",
        )
    return date


def document_statuses(root: Path) -> dict[str, str]:
    """Status for every indexable document, keyed by repo-relative path.

    The commit date is an input here and does not leave this function: it decides
    the status and is then discarded, because anything that renders a commit date
    churns (see `_render_entry`).

    Shared with `scripts/check_doc_claims.py`, which exempts the documents this
    marks as records from the strict citation check. One implementation, so the
    index and the checker cannot disagree about which documents are still live.
    """
    docs = find_docs(root)
    _refuse_stale_overrides(docs)
    return {
        relpath: _status_for(relpath, last_commit_date(root, relpath))
        for relpath in docs
    }


def _refuse_stale_overrides(docs: list[str]) -> None:
    """A hand-kept map naming a document that no longer exists is a stale claim."""
    stale = sorted(set(STATUS_OVERRIDES) - set(docs))
    if stale:
        raise IndexBuildError(
            "STATUS_OVERRIDES names documents that do not exist: " + ", ".join(stale),
        )


def _status_for(relpath: str, commit_date: str) -> str:
    """Hand-kept override if there is one, otherwise derived from the commit date."""
    override = STATUS_OVERRIDES.get(relpath)
    if override is not None:
        return override
    return STATUS_LIVE if commit_date >= PROGRAM_CLOSURE_DATE else STATUS_CLOSED_ERA


def _group_for(relpath: str) -> str:
    name = Path(relpath).name
    for title, matches in GROUP_RULES:
        if matches(relpath, name):
            return title
    # Unreachable: GROUP_RULES ends in a catch-all. Explicit so a future edit
    # that removes it fails loudly instead of dropping documents.
    raise IndexBuildError(f"no group matched {relpath}")


def _sort_key(relpath: str) -> tuple:
    """Binding documents keep CLAUDE.md's order; everything else sorts by path."""
    if relpath in BINDING_DOCS:
        return (0, BINDING_DOCS.index(relpath))
    return (1, relpath)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------


def render_index(root: Path) -> str:
    """The full text of `docs/README.md`. Deterministic, no side effects."""
    docs = find_docs(root)
    if not docs:
        raise NoDocumentsError(f"no documents found under {root / DOCS_DIR_RELPATH}")

    statuses = document_statuses(root)

    grouped: dict[str, list[str]] = {}
    for relpath in docs:
        grouped.setdefault(_group_for(relpath), []).append(relpath)

    lines = [HEADER, "# Documentation index", "", LEGEND]
    for title, _ in GROUP_RULES:
        members = grouped.get(title)
        if not members:
            continue
        lines.extend([f"## {title}", ""])
        for relpath in sorted(members, key=_sort_key):
            lines.append(_render_entry(root, relpath, statuses[relpath]))
        lines.append("")
    return "\n".join(lines).rstrip("\n") + "\n"


def _render_entry(root: Path, relpath: str, status: str) -> str:
    """One document, one line. Links are relative to `docs/README.md`'s directory.

    No commit date in the line, deliberately. An earlier version printed one and
    CI caught what that costs: a document's last-commit date moves every time it
    is edited, so **every commit touching anything under docs/ made this file
    stale** — and because regenerating is itself a commit, the fix was always
    "commit, regenerate, commit again". A check that fails on routine work gets
    deleted or `|| true`-d (PERSONAS.md F1), which would cost more than the date
    is worth. The classification is the stable part: a recent document stays
    LIVE as its date moves and a frozen one stays CLOSED-ERA, so this file now
    changes only when a document is added, removed, renamed, retitled, or
    genuinely crosses the closure boundary. The date is one command away:
    `git log -1 --date=short -- <file>`.
    """
    heading = first_heading(root / relpath)
    link = Path(relpath).relative_to(DOCS_DIR_RELPATH).as_posix()
    return f"- **{status}** · [{link}]({link}) — {heading}"


# ---------------------------------------------------------------------------
# Writing and checking
# ---------------------------------------------------------------------------


def index_divergence(root: Path) -> str | None:
    """`None` when `docs/README.md` matches a fresh render, else why it does not.

    The single implementation of that comparison: `--check` here and
    `scripts/check_doc_claims.py` both call this, so the two can never disagree
    about what "current" means.
    """
    expected = render_index(root).encode("utf-8")
    path = root / DOCS_INDEX_RELPATH
    try:
        # Bytes, not read_text(): text mode folds CRLF into LF, so a file with
        # different bytes would compare equal.
        actual = path.read_bytes()
    except FileNotFoundError:
        return (
            f"{DOCS_INDEX_RELPATH} does not exist — run `{REGENERATE_COMMAND}` "
            f"to generate it"
        )
    except OSError as e:
        return f"{DOCS_INDEX_RELPATH} cannot be read: {e}"
    if actual == expected:
        return None
    return (
        f"{DOCS_INDEX_RELPATH} is stale at {_first_difference(actual, expected)} "
        f"— run `{REGENERATE_COMMAND}`"
    )


def _first_difference(actual: bytes, expected: bytes) -> str:
    """Human-locatable description of where the two texts diverge."""
    actual_lines = actual.decode("utf-8", errors="replace").splitlines()
    expected_lines = expected.decode("utf-8", errors="replace").splitlines()
    for number, (got, want) in enumerate(zip(actual_lines, expected_lines), start=1):
        if got != want:
            return f"line {number} (on disk {got!r}, expected {want!r})"
    if len(actual_lines) != len(expected_lines):
        return f"line {min(len(actual_lines), len(expected_lines)) + 1} (length differs)"
    return "an unprintable difference (trailing bytes)"


def write_index(root: Path) -> bool:
    """Write `docs/README.md`. Returns True if the bytes on disk changed."""
    expected = render_index(root).encode("utf-8")
    path = root / DOCS_INDEX_RELPATH
    if path.exists() and path.read_bytes() == expected:
        return False
    path.write_bytes(expected)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="write nothing and print nothing; exit 7 if the index is stale",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="repository root to index (default: this checkout)",
    )
    args = parser.parse_args(argv)

    try:
        if args.check:
            return EXIT_OK if index_divergence(args.root) is None else EXIT_STALE
        changed = write_index(args.root)
    except NoDocumentsError as e:
        print(f"build-docs-index: ERROR {e}", file=sys.stderr)
        return EXIT_NOTHING_TO_INDEX
    except IndexBuildError as e:
        print(f"build-docs-index: ERROR {e}", file=sys.stderr)
        return EXIT_BUILD_ERROR
    except OSError as e:
        print(f"build-docs-index: ERROR cannot write the index: {e}", file=sys.stderr)
        return EXIT_BUILD_ERROR

    state = "updated" if changed else "already current"
    print(f"build-docs-index: {DOCS_INDEX_RELPATH} {state}")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
