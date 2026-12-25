"""Fail when a documented claim contradicts the repository.

The project's central lesson is that a claim in a binding document is not
evidence (``docs/FINAL_RETROSPECTIVE.md``): condition 6 said the bar caches were
backed up and VISION §7 said ``execution.enabled`` was governed, and both were
false for months because everyone cited them and nobody used them. CH-035 tried
to answer that with a comment in a script header and the same divergence recurred
within a day (CH-039). A note asking a human to be careful is not a control, so
this is a command that runs and exits non-zero.

It checks the four claims documentation here makes about the repo it describes:

1. ``path/to/file.py:123`` citations resolve — the file exists and has that line.
   Strict for documents the index tags ``LIVE``; a warning for the ones it tags
   ``CLOSED-ERA`` or ``SUPERSEDED``. A frozen record's citations described the
   repository as it was, and the source it points into has moved since; editing a
   panel record to satisfy a tool damages the record, and a check that can never
   go green is a check that gets deleted. The check is about claims someone might
   still act on, so only live documents have to hold.
2. Relative markdown links point at files that exist.
3. No document under ``docs/`` is unreferenced by everything else (orphans are a
   warning when allowlisted, a failure when new).
4. ``docs/README.md`` is what ``scripts/build_docs_index.py`` would generate.

Read-only: it opens files and asks git for the tracked set, and writes nothing.

Two environment dependencies, inherited from the index generator: a **full git
history** (a ``--depth 1`` clone gives every document the same date, so the index
renders differently and check 4 fails — CI needs ``fetch-depth: 0``) and **every
document under docs/ committed** (an uncommitted one has no date, so the index
refuses to render and check 4 fails until it is committed).

Invocation:
    venv/bin/python -m scripts.check_doc_claims
    venv/bin/python -m scripts.check_doc_claims --quiet   # only WARN/FAIL lines

Exit codes: 0 every claim holds (warnings do not fail); 5 the check could not be
run; 7 at least one documented claim contradicts the repo — the same code
`deployment/archive_artifacts.sh --check` uses for divergence.
"""

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

REPO_ROOT = Path(__file__).resolve().parent.parent

# Importable as `-m scripts.check_doc_claims` (the house convention) and runnable
# as a bare path. The path is extended explicitly rather than wrapped in a
# try/except ImportError, which would swallow a genuine import error inside
# build_docs_index and report it as "module not found".
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.build_docs_index import (  # noqa: E402  (needs the path above)
    DOCS_INDEX_RELPATH,
    STATUS_LIVE,
    IndexBuildError,
    document_statuses,
    find_docs,
    index_divergence,
)

# This file is tracked and the allowlist below names documents as literal path
# strings, so without subtracting it every allowlisted orphan would be
# "referenced" — by the allowlist that exempts it. Dropping an entry then made
# the document an orphan, which re-added the entry, which made it referenced: an
# unbreakable loop that reported `0 orphan(s)` on a 42-document tree.
SELF_RELPATH = Path(__file__).resolve().relative_to(REPO_ROOT).as_posix()

# Pruned wherever they appear in the tree: vendored code and build caches make
# claims about their own repositories, not about this one.
SKIP_DIR_NAMES = frozenset({"venv", "node_modules", ".git", ".pytest_cache", "dashboard"})

# Suffixes a `file:line` citation can plausibly carry. An allowlist, so a version
# number or a clock time cannot be mistaken for a citation.
CITED_SUFFIXES = (
    "py", "sh", "md", "yaml", "yml", "json", "toml", "cfg", "ini", "txt",
    "ts", "tsx", "js", "mjs", "css", "sql", "service", "timer", "example",
)

# Tracked files that are not text. Read for references, a .gz or .png yields
# nothing but megabytes of mojibake.
BINARY_SUFFIXES = frozenset({".gz", ".png", ".jpg", ".jpeg", ".ico", ".pdf", ".db",
                             ".woff", ".woff2", ".zip"})

# Documents known to be referenced by nothing else, each kept deliberately. The
# allowlist is what makes the orphan check enforceable: a *new* orphan fails,
# because otherwise the check is a count nobody reads.
KNOWN_ORPHAN_DOCS = frozenset({
    # A rejected April proposal (LangGraph graft). Kept as the record of a
    # decision, cited by nothing because nothing adopted it.
    "docs/improvements/multi-agent-architecture-graft.md",
    # A May landscape survey, same shape: surveyed, not adopted, nothing cites it.
    "docs/improvements/quant-models-landscape-survey.md",
    # A mid-window checkpoint superseded by PHASE1_EXTENDED_RETROSPECTIVE.md,
    # which is itself referenced. The checkpoint is the raw record behind it.
    "docs/PHASE1_EXTENDED_CHECKPOINT_2026-05-28.md",
    # A task brief; its output, docs/worknotes/SURVEY-002-trade-consumers.md,
    # is what later documents cite.
    "docs/worknotes/TASK-002-TRADE-CONSUMER-SURVEY.md",
})

EXIT_OK = 0
# 5 = the check could not be run (git missing, an unreadable tree); 7 = it ran
# and a claim diverged. Distinct, so a broken environment is never mistaken for
# a clean repository or for a real divergence.
EXIT_CHECK_ERROR = 5
EXIT_CLAIM_DIVERGED = 7

STATUS_OK = "OK"
STATUS_WARN = "WARN"
STATUS_FAIL = "FAIL"

_NAME_COLUMN_WIDTH = 10

# `path.ext:12` or `path.ext:12-18`, not preceded or followed by the characters
# that would make it part of a longer token (so `3.7:1` and `file.py:1.5` do not
# match).
# IGNORECASE so `Makefile`-era spellings like `CONFIG.YAML:7` are still read as
# citations; nothing in the pattern is case-sensitive.
_CITATION_RE = re.compile(
    r"(?<![\w./-])(?P<path>[\w./-]+\.(?:" + "|".join(CITED_SUFFIXES) + r"))"
    r":(?P<start>\d+)(?:-(?P<end>\d+))?(?!\.?\d)",
    re.IGNORECASE,
)

# `[text](target)`, `[text](<target with spaces>)` and `[text](target "title")`.
# Not covered, deliberately: reference-style `[x][ref]`, HTML `<a href>` /
# `<img src>`, and bare autolinks `<FILE.md>` — none appear in this repository,
# and each needs a different resolver. An unbracketed target containing a literal
# space is not a link at all under CommonMark, so it is not matched on purpose.
_LINK_RE = re.compile(
    r"\[[^\]\n]*\]\(\s*"
    r"(?:<(?P<bracketed>[^>\n]*)>|(?P<plain>[^)\s]*))"
    r"(?:\s+\"[^\"\n]*\")?\s*\)",
)

# Targets that name something other than a file in this repo.
_EXTERNAL_LINK_PREFIXES = ("http://", "https://", "mailto:", "tel:", "#")

# Any token that looks like a reference to a markdown document, qualified or not.
# One pass per tracked file beats a substring search per (file, document) pair.
_DOC_REFERENCE_RE = re.compile(r"[\w./-]*[\w-]\.md\b")


@dataclass
class CheckResult:
    """One check's verdict. Failures set the exit code; warnings only inform."""

    name: str
    summary: str
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def status(self) -> str:
        if self.failures:
            return STATUS_FAIL
        return STATUS_WARN if self.warnings else STATUS_OK


# ---------------------------------------------------------------------------
# Repository traversal
# ---------------------------------------------------------------------------


def iter_markdown_files(root: Path) -> list[str]:
    """Repo-relative paths of every markdown file worth checking, sorted."""
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIR_NAMES)
        for filename in sorted(filenames):
            if filename.endswith(".md"):
                rel = (Path(dirpath) / filename).relative_to(root).as_posix()
                found.append(rel)
    return sorted(found)


def tracked_files(root: Path) -> list[str]:
    """Repo-relative paths git tracks, binaries excluded.

    git rather than a walk: "referenced by no other tracked file" is a claim
    about the committed repository, and an untracked scratch file that happens to
    mention a document must not make it look referenced.
    """
    completed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        raise OSError(f"git ls-files failed in {root}: {completed.stderr.strip()}")
    return [
        entry
        for entry in completed.stdout.split("\0")
        if entry and Path(entry).suffix.lower() not in BINARY_SUFFIXES
    ]


def _read_text(path: Path) -> str:
    """File contents, undecodable bytes replaced rather than raising."""
    return path.read_bytes().decode("utf-8", errors="replace")


# ---------------------------------------------------------------------------
# Check 1 — file:line citations resolve
# ---------------------------------------------------------------------------


def check_citations(root: Path, md_files: list[str]) -> CheckResult:
    """Every `path/to/file.py:123` names a real file with at least that many lines.

    Strict only for documents the index tags LIVE. A CLOSED-ERA or SUPERSEDED
    document is a frozen record whose citations were true when written and whose
    target has moved since; its stale citations are counted as warnings.

    An unqualified basename (`position_tracker.py:271`, no directory) is reported
    as a warning rather than a failure: there are over a hundred of them, none
    broken, but nothing here can tell which file they mean. Both kinds of warning
    are counted per document instead of one line each — a hundred lines of
    warning on every run is alarm fatigue, and the project already has a persona
    note about that (PERSONAS.md F1).
    """
    frozen = _frozen_documents(root)
    failures: list[str] = []
    unqualified: dict[str, list[str]] = {}
    stale_in_records: dict[str, list[str]] = {}
    line_counts: dict[str, int] = {}
    total_citations = 0
    total_unqualified = 0
    total_stale_in_records = 0

    for rel in md_files:
        # A frozen record's divergences are reported, not enforced.
        divergences = failures if rel not in frozen else stale_in_records.setdefault(rel, [])
        for lineno, text in enumerate(_read_text(root / rel).splitlines(), start=1):
            for match in _CITATION_RE.finditer(text):
                total_citations += 1
                cited = match.group("path")
                where = f"{rel}:{lineno} cites `{match.group(0)}`"

                if "/" not in cited and not (root / cited).is_file():
                    unqualified.setdefault(rel, []).append(match.group(0))
                    total_unqualified += 1
                    continue

                start = int(match.group("start"))
                end = int(match.group("end") or start)
                if start < 1:
                    divergences.append(f"{where} — line numbers start at 1")
                    continue
                if start > end:
                    divergences.append(f"{where} — the range runs backwards")
                    continue
                if not (root / cited).is_file():
                    divergences.append(f"{where} — no such file")
                    continue
                try:
                    length = _line_count(root / cited, cited, line_counts)
                except OSError as e:
                    divergences.append(f"{where} — {cited} cannot be read: {e}")
                    continue
                # Only `end` is compared, and that is sufficient: `start > end`
                # is already rejected above, so `start > length` implies
                # `end > length`. `pipeline.py:900-3` — which passed when the
                # range end was the only thing validated — is caught by the
                # backwards-range guard, not here. A `start > length` clause was
                # written, could not be made to go red on its own, and was
                # removed rather than left as untestable code.
                if end > length:
                    divergences.append(f"{where} — {cited} has {length} lines")

    warnings = [
        f"{rel} — {len(examples)} unqualified basename citation(s), "
        f"e.g. `{examples[0]}`"
        for rel, examples in sorted(unqualified.items())
    ]
    for rel, stale in sorted(stale_in_records.items()):
        if not stale:
            continue
        total_stale_in_records += len(stale)
        warnings.append(
            f"{rel} — {len(stale)} stale citation(s), not enforced because the "
            f"index tags it {frozen[rel]}: {stale[0].split(' — ', 1)[-1]} "
            f"(first at {stale[0].split(' cites ', 1)[0]})",
        )
    summary = (
        f"{total_citations} citation(s) in {len(md_files)} document(s); "
        f"{total_unqualified} unqualified basename(s) in {len(unqualified)} "
        f"document(s); {total_stale_in_records} stale in frozen record(s)"
    )
    return CheckResult("citations", summary, failures, warnings)


def _frozen_documents(root: Path) -> dict[str, str]:
    """Documents the index tags as records rather than as instructions.

    Returns `{}` when the index metadata cannot be read, which leaves every
    document strict — the fail-safe direction, since the alternative is silently
    exempting documents because git was unavailable.
    """
    try:
        statuses = document_statuses(root)
    except IndexBuildError:
        return {}
    return {
        relpath: status
        for relpath, status in statuses.items()
        if status != STATUS_LIVE
    }


def _line_count(path: Path, key: str, cache: dict[str, int]) -> int:
    """Lines in `path`, memoized — one cited file is typically cited many times."""
    if key not in cache:
        with path.open("rb") as handle:
            cache[key] = sum(1 for _ in handle)
    return cache[key]


# ---------------------------------------------------------------------------
# Check 2 — relative markdown links resolve
# ---------------------------------------------------------------------------


def check_links(root: Path, md_files: list[str]) -> CheckResult:
    """Every `[text](some/path.md)` points at a file that exists."""
    failures: list[str] = []
    total_links = 0

    for rel in md_files:
        parent = (root / rel).parent
        for lineno, text in enumerate(_read_text(root / rel).splitlines(), start=1):
            for match in _LINK_RE.finditer(text):
                target = match.group("bracketed")
                if target is None:
                    target = match.group("plain")
                if not target or _is_external(target):
                    continue
                relative_part = _strip_fragment(target)
                if not relative_part:
                    continue  # a bare query string names no file to resolve
                total_links += 1
                # A leading "/" in markdown means the site root, which here is
                # the repository root.
                base = root if relative_part.startswith("/") else parent
                resolved = base / relative_part.lstrip("/")
                if not resolved.exists():
                    failures.append(
                        f"{rel}:{lineno} links to `{target}` — "
                        f"{_display_path(root, resolved)} does not exist",
                    )

    return CheckResult("links", f"{total_links} relative link(s) checked", failures)


def _is_external(target: str) -> bool:
    return target.startswith(_EXTERNAL_LINK_PREFIXES) or "://" in target


def _strip_fragment(target: str) -> str:
    """Drop `#anchor` and `?query`, then percent-decode the path that is left.

    Split before decoding, because the delimiters are the raw characters: a
    `%23` in a filename is a literal `#`, not a fragment marker. Without the
    decode, a real `docs/My Notes.md` written as `My%20Notes.md` is reported
    both as a broken link and as an orphan.
    """
    return unquote(re.split(r"[#?]", target, maxsplit=1)[0])


def _display_path(root: Path, path: Path) -> str:
    """Repo-relative when possible, so messages are copy-pasteable."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


# ---------------------------------------------------------------------------
# Check 3 — no document under docs/ is unreferenced
# ---------------------------------------------------------------------------


def check_orphans(root: Path) -> CheckResult:
    """A document nothing else mentions is unreachable; a new one fails the check.

    Two files are excluded from the referencing set on purpose. `docs/README.md`
    links to every document by construction. This file names every allowlisted
    orphan as a literal string, so counting it would let the allowlist referee
    its own entries. Either one would make the check vacuous.

    A reference is a mention of the document's basename anywhere in the tracked
    tree, qualified or not. Requiring a path-qualified mention was measured and
    rejected: it flags `docs/SELECTOR_STUDY.md`, which the ledger discusses a
    dozen times without ever writing its directory. A bare mention is a weaker
    signal than a link, but it is the signal this repository actually uses.
    """
    docs = find_docs(root)
    referenced_by = _collect_doc_references(root)

    orphans: list[str] = []
    for relpath in docs:
        basename = Path(relpath).name
        referrers = referenced_by.get(basename, set()) - {
            relpath,
            DOCS_INDEX_RELPATH,
            SELF_RELPATH,
        }
        if not referrers:
            orphans.append(relpath)

    new_orphans = [d for d in orphans if d not in KNOWN_ORPHAN_DOCS]
    allowlisted = [d for d in orphans if d in KNOWN_ORPHAN_DOCS]
    # An entry can go stale two ways, and they need different fixes: the document
    # gained a referrer (drop the entry) or the document is gone (drop the entry
    # and look for what else referenced it).
    absent_allowlist = sorted(d for d in KNOWN_ORPHAN_DOCS if d not in set(docs))
    stale_allowlist = sorted(KNOWN_ORPHAN_DOCS - set(orphans) - set(absent_allowlist))

    failures = [
        f"{relpath} is referenced by no other tracked file — link it from a "
        f"document that is reachable, or add it to KNOWN_ORPHAN_DOCS in "
        f"scripts/check_doc_claims.py with the reason"
        for relpath in new_orphans
    ]
    warnings = [f"{relpath} is a known orphan (allowlisted)" for relpath in allowlisted]
    warnings += [
        f"{relpath} is in KNOWN_ORPHAN_DOCS but is now referenced — drop the entry"
        for relpath in stale_allowlist
    ]
    warnings += [
        f"{relpath} is in KNOWN_ORPHAN_DOCS but no longer exists under docs/ — "
        f"drop the entry"
        for relpath in absent_allowlist
    ]

    summary = f"{len(docs)} document(s) under docs/; {len(orphans)} orphan(s)"
    return CheckResult("orphans", summary, failures, warnings)


def _collect_doc_references(root: Path) -> dict[str, set[str]]:
    """Map each referenced `*.md` basename to the tracked files mentioning it."""
    referenced_by: dict[str, set[str]] = {}
    for relpath in tracked_files(root):
        path = root / relpath
        if not path.is_file():
            continue  # tracked but absent from this checkout (sparse / deleted)
        for match in _DOC_REFERENCE_RE.finditer(_read_text(path)):
            basename = match.group(0).rsplit("/", 1)[-1]
            referenced_by.setdefault(basename, set()).add(relpath)
    return referenced_by


# ---------------------------------------------------------------------------
# Check 4 — the generated index matches the generator
# ---------------------------------------------------------------------------


def check_index(root: Path) -> CheckResult:
    """`docs/README.md` is byte-identical to a fresh render.

    The comparison itself lives in `scripts/build_docs_index.index_divergence`
    so the generator and this checker cannot drift into disagreeing about what
    "current" means.
    """
    try:
        divergence = index_divergence(root)
    except IndexBuildError as e:
        return CheckResult("index", "could not be rendered", failures=[str(e)])
    if divergence is None:
        return CheckResult("index", f"{DOCS_INDEX_RELPATH} matches the generator")
    return CheckResult("index", "diverged from the generator", failures=[divergence])


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------


def run_all_checks(root: Path) -> list[CheckResult]:
    """Every check, in report order. Each one runs even if an earlier one failed."""
    md_files = iter_markdown_files(root)
    return [
        check_citations(root, md_files),
        check_links(root, md_files),
        check_orphans(root),
        check_index(root),
    ]


def report(results: list[CheckResult], *, quiet: bool = False) -> int:
    """Print the findings and return the process exit code."""
    for result in results:
        if quiet and result.status == STATUS_OK:
            continue
        name = result.name.ljust(_NAME_COLUMN_WIDTH)
        print(f"docs-check: {name} {result.status:<4} {result.summary}")

    for result in results:
        for detail in result.failures:
            print(f"docs-check:   FAIL {detail}")
        for detail in result.warnings:
            print(f"docs-check:   warn {detail}")

    failures = sum(len(r.failures) for r in results)
    warnings = sum(len(r.warnings) for r in results)
    if failures:
        print(
            f"docs-check: DIVERGED — {failures} documented claim(s) contradict the "
            f"repository ({warnings} warning(s))",
        )
        return EXIT_CLAIM_DIVERGED
    print(f"docs-check: CLEAN — every documented claim holds ({warnings} warning(s))")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="suppress the per-check OK lines; failures and warnings still print",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPO_ROOT,
        help="repository root to check (default: this checkout)",
    )
    args = parser.parse_args(argv)

    try:
        results = run_all_checks(args.root)
    except OSError as e:
        print(f"docs-check: ERROR {e}", file=sys.stderr)
        return EXIT_CHECK_ERROR
    return report(results, quiet=args.quiet)


if __name__ == "__main__":
    sys.exit(main())
