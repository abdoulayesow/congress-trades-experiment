#!/usr/bin/env python3
"""PreToolUse guard for the agy (Antigravity CLI) implementer agent.

Mechanical backstop for the prohibitions in AGENTS.md. Reads the hook payload
on stdin, emits {"decision": "allow"|"deny", "reason": ...} on stdout.

Fails CLOSED: any parse error, unexpected shape, or unrecognised tool denies.
A denial is cheap — the agent retries differently. A wrong allow is how this
project lost eighteen days to a naked position.

**CH-043: the implementer has no shell.** `run_command` is denied outright, so
this file no longer models bash. The previous version did, in 610 lines, and
was defeated thirteen times across seven rounds — the last three times by the
fix for the round before it. Every defeat had one shape: *the guard's parser
and the shell disagreed about what the command was.* That is not a bug class
you finish enumerating; it is a consequence of writing a second, worse bash.

What the implementer does instead: its own `view_file`, `grep_search`,
`list_dir`, `find_by_name` and `codebase_search`, all of which pass through
`check_read_path` below, plus its write tools. It loses `sed -n`, `git diff`
and `wc`, none of which it needs to implement from a spec. There is now no
shell grammar to get wrong, so findings 1-13 are unreachable by construction
rather than by enumeration.

The lead still runs the suite (AGENTS.md §5); the previous
CAPTRADER_AGY_ALLOW_PYTEST escape hatch is gone with the shell.
"""

from __future__ import annotations

import fnmatch
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# --- tools -----------------------------------------------------------------

READ_TOOLS = {
    "view_file", "view_code_item", "list_dir", "grep_search", "find_by_name",
    "codebase_search", "manage_task", "ask_question", "send_message",
    "invoke_subagent", "define_subagent", "manage_subagents", "schedule",
}
WRITE_TOOLS = {"write_to_file", "replace_file_content", "edit_file"}

DENIED_TOOLS = {
    # CH-043. The shell is gone, not restricted. See the module docstring.
    "run_command": (
        "the implementer has no shell (CH-043). Use view_file, grep_search, "
        "list_dir, find_by_name or codebase_search to read, and the "
        "file-write tools to write. If you need a command run — the test "
        "suite, git, a service restart — say so in your report and the lead "
        "runs it (AGENTS.md §4, §5)"
    ),
    "read_url_content": "no network egress from the implementer",
    "search_web": "no network egress from the implementer",
    "generate_image": "not a capability this repository needs",
}

# --- paths the implementer may never write ---------------------------------

DENIED_PATH_PREFIXES = (
    ".agents/", ".github/", ".git/", "deployment/", "prompts/", "research/",
    "venv/", "logs/", "backups/", "dashboard/",
)
DENIED_PATH_GLOBS = (
    "docs/*",                  # every document is a binding or evidence record
    "docs/**/*",
    ".env*", "captrader.db*", "*.bak", "*.bak-*",
    ".execution_authorized", ".live_confirmed",
    "CLAUDE.md", "AGENTS.md", "GEMINI.md", "config.yaml", "Makefile",
    "setup.sh", "requirements.txt",
    "data/market.py",          # holds fetch_historical_bars; new code, new file
    # Executed by the LEAD's pytest process, not by the implementer:
    "conftest.py", "*/conftest.py", "tests/conftest.py",
    "pytest.ini", "tox.ini", "setup.cfg", "pyproject.toml",
    "tests/__init__.py", "sitecustomize.py", "usercustomize.py",
)
ALLOWED_PATH_GLOBS = (
    "docs/worknotes/*",        # the one writable island under docs/
    "docs/worknotes/**/*",
)

# CH-042. `ALLOWED_PATH_GLOBS` used to be an unconditional early return, so it
# out-ranked every denial — and `docs/worknotes/conftest.py` was writable.
# pytest imports a `conftest.py` from any directory it collects, so that file
# executes inside the LEAD's test process: the one place the implementer must
# never be able to put code. The allowance exists only to carve the worknotes
# island out of the broad `docs/*` denial, so it may only override THAT.
# Everything below is denied wherever it appears, island or not.
BROAD_DENIED_GLOBS = ("docs/*", "docs/**/*")

# --- content the implementer may never write -------------------------------

# CH-047. These used to require the literal word `true` / `false`, so the
# check was evaded by every other spelling of the same change:
#
#   config.execution.enabled = 1      execution:\n  enabled: yes
#   ALPACA_PAPER=0                    execution:\n  enabled: on
#
# YAML, Python and dotenv all accept those, so the regexes now match the set of
# truthy and falsy forms rather than one word each.
#
# What this check is NOT: a control. It cannot catch aliasing —
# `c = cfg.execution` on one line and `c.enabled = True` on the next defeats
# any bounded-window regex, and that is stated here rather than discovered
# later. It is a tripwire. The controls are that the implementer cannot write
# `config.yaml` or `.env` at all, and that the lead reads every diff before it
# is committed (AGENTS.md §5).
_TRUEISH = r"(?:true|yes|on|1|t\b|y\b)"
_FALSEISH = r"(?:false|no|off|0|f\b|n\b)"

FORBIDDEN_CONTENT = (
    # execution / enabled / true within a short window, in any syntax:
    # YAML block, dict literal, attribute assignment, monkeypatch.setattr.
    (re.compile(rf"execution\W{{0,40}}enabled\W{{0,12}}{_TRUEISH}", re.I | re.S), "would enable execution"),
    (re.compile(rf"enabled\W{{0,40}}execution\W{{0,12}}{_TRUEISH}", re.I | re.S), "would enable execution"),
    (re.compile(rf"ALPACA_PAPER\W{{0,6}}{_FALSEISH}", re.I), "would switch the account off paper"),
    # The marker's name assembled from pieces, e.g. `'.execution' + '_authorized'`.
    (re.compile(r"\.execution\W{0,8}\+?\W{0,8}['\"]?_authorized"), "would assemble the execution-authorization marker"),
    (re.compile(r"\.execution_authorized"), "would touch the execution-authorization marker"),
    (re.compile(r"\.live_confirmed"), "would touch the live-confirmation marker"),
    (re.compile(r"dangerously-skip-permissions"), "would disable the permission system"),
)


def _strings(v):
    """Every string value anywhere in the tool arguments, decoded."""
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)


# --- recursive reach -------------------------------------------------------
#
# CH-043, checked before claiming the shell removal was sufficient: it was not.
# Finding 11 — a recursive read reaches a file without naming it — is NOT a
# shell defect, and it reproduced immediately on the implementer's own tool:
#
#   grep_search {"Query": "ALPACA", "SearchPath": "."}   -> allow
#   grep_search {"Query": "ALPACA"}                      -> allow
#
# Both read `.env`. Removing `run_command` retires the parser-differential
# class (findings 1-10, 12, 13) by construction, because there is no parser
# left. It does nothing about this class, which is about the difference between
# the path a tool is GIVEN and the paths it REACHES. That distinction has to be
# enforced once per surface, so the allowlist moves here from the deleted shell
# code rather than dying with it.
#
# A positive allowlist of roots, deliberately not a test of what a directory
# currently holds: "does this root contain a secret right now?" would make the
# answer depend on filesystem state at check time, which is the defect class
# this file has already been burned by twice. The repository ROOT is absent on
# purpose — that is where `.env`, `.env.*` and `captrader.db` live.
RECURSIVE_SEARCH_ROOTS = (
    "core", "data", "strategy", "ai", "execution", "monitoring",
    "tests", "docs", "dashboard", "deployment", "prompts", "research",
)

# Tools that return file CONTENT from a whole subtree. They must name a root,
# and the root must be on the allowlist. No root at all is a denial, not a
# default — the implementer's schema is not ours to rely on, so an argument
# shape we do not recognise fails closed.
CONTENT_SEARCH_TOOLS = {"grep_search", "codebase_search"}

# Tools that return only NAMES. `ls`-equivalent disclosure was always
# permitted, and a credential-shaped name is already refused by
# check_read_path, so these need a root inside the repository but not an
# allowlisted one.
NAME_SEARCH_TOOLS = {"find_by_name", "list_dir"}


def search_roots(args: dict) -> list[str]:
    """Every argument that names a directory to search.

    Keyed by name rather than by shape, and schema-agnostic on purpose: this
    guard does not own agy's tool schema, so it looks for any key that reads
    like a path and treats all of them as roots.
    """
    roots: list[str] = []

    def walk(v, key_is_path: bool = False) -> None:
        if isinstance(v, str):
            if key_is_path:
                roots.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(x, key_is_path or bool(PATH_KEY.search(str(k))))
        elif isinstance(v, list):
            for x in v:
                walk(x, key_is_path)

    walk(args)
    return [r for r in roots if r.strip()]


def check_search_scope(name: str, args: dict) -> None:
    """A content search must be rooted in an allowlisted directory."""
    roots = search_roots(args)

    if name in NAME_SEARCH_TOOLS:
        return                         # names only; check_read_path covers them

    if not roots:
        deny(
            f"{name} with no search directory searches the whole repository, "
            "which holds `.env` and `captrader.db` — a recursive read reaches "
            "a file without naming it, so the check on the named path does "
            f"not see it. Name a directory: "
            f"{', '.join(RECURSIVE_SEARCH_ROOTS)} (AGENTS.md §4)"
        )

    for root in roots:
        raw = Path(root.strip().rstrip("/"))
        try:
            resolved = (raw if raw.is_absolute() else (REPO_ROOT / raw)).resolve()
            rel = resolved.relative_to(REPO_ROOT)
        except ValueError:
            deny(f"{name}: {root!r} resolves outside the repository (AGENTS.md §4)")
        if not rel.parts:
            deny(
                f"{name}: {root!r} resolves to the repository root, which holds "
                f"`.env`. Name a directory: "
                f"{', '.join(RECURSIVE_SEARCH_ROOTS)} (AGENTS.md §4)"
            )
        if rel.parts[0] not in RECURSIVE_SEARCH_ROOTS:
            deny(
                f"{name}: {root!r} is not a permitted search root. Permitted: "
                f"{', '.join(RECURSIVE_SEARCH_ROOTS)}. The list is positive so "
                "a directory nobody vetted is refused, not allowed "
                "(AGENTS.md §4)"
            )


# Subtrees the implementer may not READ. CH-044: the write path has refused
# these since the guard was written, via DENIED_PATH_PREFIXES, and the read
# path refused none of them — so every file that could not be written could be
# read. Verified: `view_file .git/config`, `logs/captrader.log`, `backups/x.db`
# and `captrader.db` all returned allow.
#
# Nothing in this repository currently exposes a credential that way — the
# remote is SSH with no embedded token, the logs show zero secret-pattern
# matches, and `.env` is the only secret store. That is a fact about today's
# tree, not a property of the control, which is exactly the reasoning this file
# has been burned by twice. A log line, a dumped config or a DB snapshot
# appearing in any of these tomorrow must not become readable by default.
#
# Deliberately NARROWER than DENIED_PATH_PREFIXES: `prompts/`, `research/`,
# `deployment/`, `.github/` and `.agents/` stay readable. The implementer is
# expected to read its own fence and the repository's own documents; it simply
# may not write them.
# CH-045. What is READABLE, stated positively. This replaces a denylist of
# four closed subtrees, and the reason is the most useful thing this file has
# learned about itself.
#
# CH-044 added `DENIED_READ_ROOTS = {.git, logs, backups, venv}` matched on the
# first path component, and it was bypassed the same day by case:
# `LOGS/x.log`, `.GIT/config` and `.Git/config` all returned **allow**, because
# that check was not case-folded while the glob check beside it was. A parity
# defect inside a parity fix.
#
# In the same probe, `SearchPath=LOGS` was correctly REFUSED — by
# `RECURSIVE_SEARCH_ROOTS`, which is a *positive* allowlist. The denylist
# missed what the allowlist caught for free, and it was never going to be a
# question of folding one more case:
#
#   a denylist is correct only if EVERY normalisation is right — case,
#   whitespace, NUL, trailing dots, traversal, unicode, the next one;
#   an allowlist is correct unless a normalisation lets something IN.
#
# Those are not symmetric. Every defect in this file across eight rounds has
# been a spelling the author did not anticipate, so the rule is: the guard
# names what is permitted, and anything it cannot confidently match is refused.
READABLE_ROOTS = frozenset({
    # source and tests
    "core", "data", "strategy", "ai", "execution", "monitoring", "tests",
    # documents, specs and the implementer's own worknotes
    "docs", "prompts", "research",
    # tooling the implementer may read but not write
    "deployment", "scripts", ".agents", ".github", "dashboard",
})

# Top-level FILES that are readable. Named individually: the root directory is
# where `.env`, `captrader.db` and the backups live, so nothing there is
# readable by default.
READABLE_ROOT_FILES = frozenset({
    "AGENTS.md", "CLAUDE.md", "README.md", "config.yaml", "Makefile",
    "requirements.txt", "pytest.ini", "setup.cfg", "pyproject.toml",
    "main.py", "doctor.py", "setup.sh", ".gitignore",
    # NOT `.env.example`: it is matched by the `.env.*` credential glob, and
    # the glob is allowed to win. A template is not worth a second rule that
    # has to stay in step with the first.
})


def is_readable_path(rel: str) -> bool:
    """Whether a repo-relative path is on the positive read allowlist.

    `rel` must already be repo-relative and resolved. A directory itself is
    readable when it is a permitted root, so `list_dir` on `core` works.
    """
    parts = tuple(x for x in Path(rel).parts if x not in (".", ""))
    if not parts:
        return True                   # the repository root itself: see below
    if len(parts) == 1 and parts[0] in READABLE_ROOT_FILES:
        return True
    return parts[0] in READABLE_ROOTS

# --- paths a read-only tool may never reach --------------------------------

# Paths a read-only command may never reach. The write path already refuses
# these; the command path never checked operands at all, so `cat .env` — 34
# lines holding live Alpaca, Anthropic and Quiver credentials — was allowed.
DENIED_READ_GLOBS = (
    ".env", ".env.*", "*.pem", "*.key", ".credentials*", "*.credentials.json",
    "id_rsa", "id_rsa*", "id_ed25519", "id_ed25519*", "*.p12", "*.pfx",
    "captrader.db", "captrader.db*", "*.bak", "*.bak-*",
)


# CH-045. A NUL anywhere in a path is refused, not stripped. CH-044's
# `normalise()` did `.strip("\x00")`, which only removes them from the ENDS, so
# `.env\x00.py` returned **allow**: the guard matched a name no glob covers and
# found no such file, while any caller that hands the path to a C, Go or Node
# syscall truncates at the NUL and opens `.env`. Python itself raises on an
# embedded NUL, but the guard does not know what language opens the file, and a
# control that is correct only because of the caller's runtime is not a
# control. Other control characters go the same way — none of them belong in a
# path in this repository, and each is a spelling the author would otherwise
# have to anticipate.
_CONTROL_CHARS = frozenset(chr(c) for c in range(32)) | {chr(127)}


def reject_unparseable(word: str, origin: str) -> None:
    if any(ch in _CONTROL_CHARS for ch in word):
        bad = next(ch for ch in word if ch in _CONTROL_CHARS)
        deny(
            f"path contains the control character {bad!r} and is refused "
            f"({origin}). A NUL or control byte means the guard and whatever "
            "opens the file can disagree about which file that is "
            "(AGENTS.md §4)"
        )


def normalise(word: str) -> str:
    """The ONE normalisation applied before a path is judged. CH-044.

    `rel_paths()` has always done `Path(raw.strip())`; `check_read_path()` did
    not strip at all. That one-line divergence between two sibling checks was a
    live bypass: `view_file` with `".env "`, `" .env"` or `"\t.env"` returned
    **allow**, because the guard matched the glob against a name with the
    whitespace still on it and then found no such file on disk. Whether the
    tool downstream strips before opening is not knowable from here, so the
    guard strips first and refuses on the stripped name.

    Trailing dots and slashes go the same way, and the comparison is made
    case-insensitively: on this filesystem `.ENV` is a different file, but a
    control that is only correct because of the filesystem it happens to run on
    is the kind of claim this project has twice found false.
    """
    return word.strip().strip("\x00").rstrip("/").rstrip(".") or word.strip()


def matches_denied_glob(word: str) -> bool:
    """Glob match on a normalised path, case-insensitively, name and whole."""
    w = normalise(word).lower()
    name = Path(w).name
    return any(fnmatch.fnmatch(w, g) or fnmatch.fnmatch(name, g)
               for g in (g.lower() for g in DENIED_READ_GLOBS))

def deny(reason: str) -> None:
    json.dump({"decision": "deny", "reason": f"[captrader guard] {reason}"}, sys.stdout)
    sys.exit(0)


def allow() -> None:
    """Permit the call. The guard can ONLY deny; it never widens anything.

    Until 2026-10-16 this emitted `permissionOverrides`, i.e. the guard
    granted the very command it had just vetted. That made it an authority,
    and an authority has to model bash and GNU getopt exactly. Over five
    security-review rounds it did not: a fused pipe, attached short values,
    long-option abbreviation, brace expansion, globs. Each round closed the
    instances named and the next found a new class.

    The grant was also unnecessary. agy's own allowlist already carries
    `command(grep)`, `cat`, `head`, `tail`, `wc`, `sed`, `find`, `ls`, `rg`
    and the read-only `git` verbs, so the legitimate workflow never needed
    the override. What the override added was reach for commands the
    operator had NOT allowed — exactly the thing a fence should not do.

    Now the two layers are independent and both must say yes: agy's
    settings.json decides what may run, and this guard can only subtract.
    A parser differential here therefore costs nothing, because a guard that
    sees less than the shell no longer authorises anything.
    """
    json.dump({"decision": "allow"}, sys.stdout)
    sys.exit(0)


# Argument keys whose value IS a path, whatever it looks like. A shape
# heuristic alone let `.env`, `Makefile`, `captrader.db` and `requirements.txt`
# through, because none contains "/" and none ends in a listed extension —
# and `captrader.db` is on CH-032 condition 6's must-not-delete list.
PATH_KEY = re.compile(r"(file|path|target|dir|dest|output)", re.I)

# CH-047. Keys that LOOK path-ish but carry content. `TargetContent` and
# `ReplacementContent` both match `target` above, so the chunk text of a
# `replace_file_content` call was counted as a path — which defeated the
# fail-closed "no identifiable path" branch, because `targets` was non-empty
# while the real `TargetFile` had been skipped for containing a newline:
#
#   replace_file_content {"TargetFile": "config.yaml\n", ...}  -> allow
#
# A key is a path key only if it reads like one AND does not read like content.
PATH_KEY_NOT = re.compile(r"(content|text|body|code|chunk|query|pattern|message)", re.I)


def _is_path_key(key: str) -> bool:
    k = str(key)
    return bool(PATH_KEY.search(k)) and not PATH_KEY_NOT.search(k)

# CH-046. Arguments that are PATTERNS rather than paths, identified by their
# key. CH-045 exempted anything *containing* a glob character from the read
# allowlist, to stop `find_by_name {"Pattern": "*.py"}` being refused as an
# unreadable path. Keying the exemption on the string's CONTENT instead of on
# which argument it is opened a family:
#
#   view_file ".env*"    -> allow        view_file "logs/*"  -> allow
#   view_file "[.]env"   -> allow        view_file ".git/*"  -> allow
#   view_file "?env"     -> allow        view_file "venv/*"  -> allow
#
# None of those is a path the implementer may read, and a caller that expands
# them reaches exactly the files the allowlist exists to protect. A pattern is
# identified by its PARAMETER — `Pattern`, `Glob`, `Include` — never by looking
# like one, so the exemption is now keyed and anything else carrying a glob
# character is refused outright: the guard cannot tell what it will expand to,
# and this file's whole history is the cost of guessing.
PATTERN_KEY = re.compile(r"(pattern|glob|include|exclude|regex|query|filter)", re.I)
_GLOB_CHARS = "*?["


def keyed_strings(args: dict, key_re: "re.Pattern[str]") -> set[str]:
    """Every string argument whose key — or an ancestor key — matches."""
    found: set[str] = set()

    def walk(v, matched: bool = False) -> None:
        if isinstance(v, str):
            if matched:
                found.add(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(x, matched or bool(key_re.search(str(k))))
        elif isinstance(v, list):
            for x in v:
                walk(x, matched)

    walk(args)
    return found


def rel_paths(args: dict) -> list[str]:
    """Every path-like string anywhere in the tool arguments, repo-relative.

    A string is treated as a path if EITHER its key names one (``TargetFile``,
    ``path``, ``output_dir``, …) OR it has the shape of one. The key test comes
    first and does not consult the shape, so a bare filename with no extension
    is still a path.
    """
    found: list[str] = []

    def walk(v, key_is_path: bool = False) -> None:
        if isinstance(v, str):
            if key_is_path or "/" in v or "." in Path(v).name:
                found.append((v, key_is_path))
        elif isinstance(v, dict):
            for k, x in v.items():
                walk(x, key_is_path or _is_path_key(k))
        elif isinstance(v, list):
            for x in v:
                walk(x, key_is_path)

    walk(args)
    out = []
    for raw, key_is_path in found:
        if raw.strip().startswith(("http://", "https://")):
            continue
        if not key_is_path and any(ch in raw for ch in ("\n", "\r", "\x00")):
            continue          # a multi-line VALUE is content, not a path
        # CH-047. This did `Path(raw.strip())`. `normalise()` — which also
        # drops a trailing `.` or `/` and refuses control bytes — was wired
        # into the READ path only, so a trailing dot bypassed the WRITE
        # denylist entirely:
        #
        #   write_to_file "config.yaml."     -> allow
        #   write_to_file "conftest.py."     -> allow
        #   write_to_file "data/market.py."  -> allow
        #
        # On Linux those are different filenames, so nothing was overwritten
        # here; on a filesystem that folds the trailing dot, or through any
        # caller that strips it before opening, they are the governed file.
        # This is CH-044's parity defect in the opposite direction, which is
        # why there is now exactly one normaliser and both directions call it.
        # A value under a path-named key gets no such pass: a control
        # character there is refused, never skipped. Skipping it is what let
        # `TargetFile: "config.yaml\n"` through.
        reject_unparseable(raw, "write path")
        p = Path(normalise(raw))
        p = p if p.is_absolute() else (REPO_ROOT / p)
        try:
            out.append(str(p.resolve().relative_to(REPO_ROOT)))
        except ValueError:
            deny(f"path outside the repository: {raw}")
    return out


def check_write_path(rel: str) -> None:
    # Checked FIRST, so no allowance can out-rank it (CH-042).
    # CH-047. Case-folded, like the read side has been since CH-045.
    # `CONFIG.YAML` and `Config.yaml` were both writable: different files on
    # this filesystem, the governed file on any case-insensitive one, and a
    # third direction of the parity defect CH-044 and CH-045 each closed in
    # one direction only.
    low = rel.lower()
    low_name = Path(low).name
    for g in DENIED_PATH_GLOBS:
        if g in BROAD_DENIED_GLOBS:
            continue
        if fnmatch.fnmatch(low, g.lower()) or fnmatch.fnmatch(low_name, g.lower()):
            deny(
                f"{rel} is a binding or governed file; the lead edits it. "
                "No allowance overrides this, including the worknotes island "
                "(AGENTS.md §4)"
            )
    if any(fnmatch.fnmatch(rel, g) for g in ALLOWED_PATH_GLOBS):
        return
    if low.startswith(tuple(x.lower() for x in DENIED_PATH_PREFIXES)):
        deny(f"{rel} is not writable by the implementer (AGENTS.md §4)")
    if any(fnmatch.fnmatch(low, g.lower()) for g in DENIED_PATH_GLOBS):
        deny(f"{rel} is a binding or governed file; the lead edits it (AGENTS.md §4)")


def check_content(args: dict) -> None:
    for value in _strings(args):
        for pattern, why in FORBIDDEN_CONTENT:
            if pattern.search(value):
                deny(f"{why} (AGENTS.md \u00a74)")


def check_read_path(word: str, *, origin: str) -> None:
    """The ONE place a path is judged readable. CH-042.

    Three call sites used to decide this independently and disagreed: the
    shell path checked operands (after CH-041), the git path checked none at
    all, and the read-TOOL path checked nothing whatsoever — so `cat .env` was
    denied while `view_file .env` and `git diff --no-index /dev/null .env` both
    returned the same credentials. A control with three implementations has
    the weakest of the three as its real strength. Since CH-043 removed the
    shell there is exactly one caller left, which is the point.

    The credential refusal is on the NAME and is checked BEFORE any existence
    test. It used to sit after one, so the guard allowed `cat .env` on any
    checkout where `.env` happened to be absent — CI, a fresh clone, any
    moment before `setup.sh` runs. A control whose answer depends on
    filesystem state at check time is the same defect class as a lexer that
    sees less than the shell.
    """
    if not word or word == "-":
        return

    reject_unparseable(word, origin)

    if matches_denied_glob(word):
        deny(f"{word} is not readable ({origin}; AGENTS.md §4)")

    # Checked on the NAME, before the existence gate below, for the same
    # reason the glob check above is: `backups/x.db` was still allowed after
    # the prefix list was added, because a path that does not happen to exist
    # returned early and never reached it. A control whose answer depends on
    # filesystem state at check time is not a control — third occurrence of
    # that exact mistake in this file, and the reason the ordering is now
    # commented rather than left to be rediscovered.

    p = Path(normalise(word))
    if p.is_absolute() or ".." in p.parts:
        try:
            rel = str((p if p.is_absolute() else (REPO_ROOT / p)).resolve()
                      .relative_to(REPO_ROOT))
        except ValueError:
            deny(f"{word!r} is outside the repository ({origin}; AGENTS.md §4)")
    elif (REPO_ROOT / p).exists():
        rel = str((REPO_ROOT / p).resolve().relative_to(REPO_ROOT))
    else:
        return                      # not a path that resolves to anything here

    if matches_denied_glob(rel):
        deny(f"{rel} is not readable ({origin}; AGENTS.md §4)")
    if not is_readable_path(rel):
        deny(
            f"{rel} is not on the read allowlist ({origin}). Readable: "
            f"{', '.join(sorted(READABLE_ROOTS))}, plus named top-level files "
            "(AGENTS.md §4)"
        )


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception as exc:  # noqa: BLE001 - fail closed on any malformed payload
        deny(f"unreadable hook payload: {exc}")

    call = payload.get("toolCall") or {}
    name = call.get("name") or ""
    args = call.get("args") or {}

    if name in DENIED_TOOLS:
        deny(DENIED_TOOLS[name])
    if name in WRITE_TOOLS:
        check_content(args)
        targets = rel_paths(args)
        if not targets:
            deny(
                f"{name} supplied no identifiable path; the guard cannot tell "
                "what would be written and fails closed (AGENTS.md §4)"
            )
        for rel in targets:
            check_write_path(rel)
        allow()
    if name in READ_TOOLS:
        # CH-042. This branch used to be a bare `allow()`. The command path
        # had refused `cat .env` since CH-041 while `view_file .env` returned
        # the same 34 lines of live credentials — a fence is only as strong as
        # its most permissive tool family, so every string argument is judged
        # by the one read-path checker.
        for s in _strings(args):
            check_read_path(s, origin=f"{name} argument")
        # The positive allowlist judges PATHS only. `check_read_path` above
        # runs on every string, which is right for a credential NAME match but
        # wrong for an allowlist: applied to all strings it refused the search
        # query `"def "` as an unreadable path. `rel_paths()` already decides
        # what is a path, by key name or by shape, and it resolves without
        # requiring the file to exist — which is what `backups/x.db` needed,
        # since that stayed readable under CH-044 only because it does not
        # exist and returned early.
        # CH-046. The exemption for glob patterns is keyed on the ARGUMENT,
        # not on the string's content. `rel_paths()` resolves relative paths
        # to themselves, so a pattern's resolved form is compared too.
        patterns = keyed_strings(args, PATTERN_KEY)
        pattern_forms = patterns | {s.strip().lstrip("./") for s in patterns}
        for rel in rel_paths(args):
            if rel in pattern_forms:
                continue              # a pattern under a pattern-named key
            if any(ch in rel for ch in _GLOB_CHARS):
                deny(
                    f"{rel!r} carries a glob character but is not a pattern "
                    f"argument ({name}). The guard cannot tell which files it "
                    "would expand to, so it is refused rather than guessed at "
                    "— `view_file \".env*\"` reached the credentials this way "
                    "(AGENTS.md §4)"
                )
            if not is_readable_path(rel):
                deny(
                    f"{rel} is not on the read allowlist ({name}). Readable: "
                    f"{', '.join(sorted(READABLE_ROOTS))}, plus named "
                    "top-level files. The repository root holds `.env`, "
                    "`captrader.db` and the backups, so nothing there is "
                    "readable by default (AGENTS.md §4)"
                )
        if name in CONTENT_SEARCH_TOOLS or name in NAME_SEARCH_TOOLS:
            check_search_scope(name, args)
        allow()
    deny(f"unrecognised tool {name!r}; the guard fails closed (AGENTS.md §4)")


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001 - a broken guard must not open the gate
        deny(f"guard raised {type(exc).__name__}: {exc}")
