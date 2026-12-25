"""Tests for scripts/check_doc_claims.py and scripts/build_docs_index.py.

The checker exists because a claim in a binding document is not evidence
(docs/FINAL_RETROSPECTIVE.md), so a checker that has never been seen red is not
a check. Every control here is exercised against a miniature repository in
`tmp_path` that is deliberately broken one way at a time: a citation past the end
of a file, a dangling link, a new orphan, a hand-edited index. The clean version
of the same tree must exit 0, otherwise the failures prove nothing.

Fixtures rather than the real `docs/` tree: a test that goes red every time
someone adds a document would be removed within a week.
"""

import subprocess
from pathlib import Path

import pytest

from scripts import build_docs_index, check_doc_claims
from scripts.build_docs_index import (
    DOCS_INDEX_RELPATH,
    IndexBuildError,
    index_divergence,
    render_index,
    write_index,
)
from scripts.check_doc_claims import (
    EXIT_CLAIM_DIVERGED,
    EXIT_OK,
    STATUS_FAIL,
    STATUS_OK,
    STATUS_WARN,
    check_citations,
    check_index,
    check_links,
    check_orphans,
    iter_markdown_files,
    main,
    run_all_checks,
)

REPO_ROOT = Path(__file__).resolve().parent.parent

# Fixed author dates so the generated index is byte-stable across test runs and
# so both sides of the LIVE / CLOSED-ERA rule can be exercised. The clean tree is
# committed NEW, i.e. every document LIVE, because LIVE is where the citation
# check is strict; OLD is how a test turns one document into a frozen record.
OLD_COMMIT_DATE = "2026-01-05T12:00:00"
NEW_COMMIT_DATE = "2026-10-01T12:00:00"
# A third date on the same side of the closure boundary as NEW: it moves a
# document's commit date without moving its status.
MID_COMMIT_DATE = "2026-09-15T12:00:00"

SOURCE_FILE_LINES = 10


class FixtureRepo:
    """A miniature committed repository to run the checks against."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._pending: list[str] = []

    def add(self, relpath: str, text: str) -> None:
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self._pending.append(relpath)

    def track(self, relpath: str) -> None:
        """Stage a file that already exists on disk, e.g. the generated index."""
        self._pending.append(relpath)

    def init(self) -> None:
        self._git("init", "-q")
        self._git("config", "user.email", "fixture@example.invalid")
        self._git("config", "user.name", "fixture")

    def commit(self, date: str = NEW_COMMIT_DATE) -> None:
        """Commit the files added since the last commit, at a fixed author date.

        Files are staged by name rather than with `-A`: the production checkout
        carries an untracked `venv` symlink, and a test that models the habit of
        staging everything teaches the wrong one.
        """
        if self._pending:
            self._git("add", "--", *self._pending)
            self._pending.clear()
        self._git("commit", "-q", "--no-gpg-sign", f"--date={date}", "-m", "fixture")

    def _git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-C", str(self.root), *args],
            check=True,
            capture_output=True,
            text=True,
        )


@pytest.fixture
def neutral_hand_maps(monkeypatch):
    """Empty the two hand-kept maps for fixture trees.

    Both name documents in the real `docs/` tree and both complain when an entry
    no longer matches — `render_index` refuses outright, `check_orphans` warns.
    That is the point against the real tree and pure noise against a fixture one.
    The tests that exercise those guards repopulate the map they need.
    """
    monkeypatch.setattr(build_docs_index, "STATUS_OVERRIDES", {})
    monkeypatch.setattr(check_doc_claims, "KNOWN_ORPHAN_DOCS", frozenset())


@pytest.fixture
def clean_repo(tmp_path, neutral_hand_maps) -> FixtureRepo:
    """A tree in which every documented claim holds.

    One source file, two documents that cite it correctly and link to each other,
    and a freshly generated index.
    """
    repo = FixtureRepo(tmp_path)
    repo.init()
    repo.add("core/pipeline.py", "".join(f"line {n}\n" for n in range(1, SOURCE_FILE_LINES + 1)))
    repo.add(
        "docs/project/VISION.md",
        "# Vision — fixture\n\n"
        "The gate sits at `core/pipeline.py:7`. See [the guide](../GUIDE.md).\n",
    )
    repo.add(
        "docs/project/PERSONAS.md",
        "# Personas — fixture\n\nSee [the guide](../GUIDE.md).\n",
    )
    repo.add(
        "docs/GUIDE.md",
        "# Guide — fixture\n\n"
        "Range citation `core/pipeline.py:3-9`, and back to "
        "[project/VISION.md](project/VISION.md) and "
        "[project/PERSONAS.md](project/PERSONAS.md).\n",
    )
    repo.commit()
    # After the commit, so every document already has a git date to render.
    write_index(repo.root)
    return repo


def _failure_text(results) -> str:
    return "\n".join(detail for result in results for detail in result.failures)


def _citation_total(result) -> int:
    """The citation count out of the check's own summary line."""
    return int(result.summary.split()[0])


def _link_total(result) -> int:
    """The link count out of the check's own summary line.

    Load-bearing: "no failures" is also what an unmatched link looks like, so a
    link-syntax test that does not count is a test that cannot fail.
    """
    return int(result.summary.split()[0])


def _by_name(results) -> dict:
    return {result.name: result for result in results}


# ---------------------------------------------------------------------------
# Check 1 — file:line citations
# ---------------------------------------------------------------------------


class TestCitationCheck:
    def test_clean_tree_has_no_citation_failures(self, clean_repo):
        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert result.status == STATUS_OK

    def test_line_past_end_of_file_fails(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/pipeline.py:999`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.status == STATUS_FAIL
        assert len(result.failures) == 1
        assert "docs/GUIDE.md:3" in result.failures[0]
        assert "core/pipeline.py:999" in result.failures[0]
        assert f"has {SOURCE_FILE_LINES} lines" in result.failures[0]

    def test_range_end_past_end_of_file_fails(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/pipeline.py:8-40`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert len(result.failures) == 1
        assert "core/pipeline.py:8-40" in result.failures[0]

    def test_citation_of_a_missing_file_fails(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/deleted.py:4`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert len(result.failures) == 1
        assert "no such file" in result.failures[0]

    def test_last_line_of_the_file_is_in_range(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            f"# Guide\n\nSee `core/pipeline.py:{SOURCE_FILE_LINES}`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []

    def test_line_zero_fails(self, clean_repo):
        """Line numbers are 1-based; `:0` is a malformed citation, not line one."""
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/pipeline.py:0`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert len(result.failures) == 1
        assert "line numbers start at 1" in result.failures[0]

    def test_unqualified_basename_warns_but_does_not_fail(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `pipeline.py:999`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert result.status == STATUS_WARN
        assert "unqualified" in result.warnings[0]
        assert "docs/GUIDE.md" in result.warnings[0]

    def test_a_frozen_record_only_warns_about_a_stale_citation(self, clean_repo):
        """A CLOSED-ERA document's citations described the repo as it was."""
        clean_repo.add(
            "docs/GUIDE.md",
            "# Guide\n\nVerified at `core/pipeline.py:900`, see "
            "[vision](project/VISION.md) and [personas](project/PERSONAS.md).\n",
        )
        clean_repo.commit(date=OLD_COMMIT_DATE)

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert result.status == STATUS_WARN
        stale = [w for w in result.warnings if "stale citation" in w]
        assert len(stale) == 1
        assert "docs/GUIDE.md" in stale[0]
        assert build_docs_index.STATUS_CLOSED_ERA in stale[0]
        assert "1 stale in frozen record(s)" in result.summary

    def test_a_live_document_with_the_same_defect_still_fails(self, clean_repo):
        """The exemption is the index's status tag, not the defect's shape."""
        clean_repo.add(
            "docs/GUIDE.md",
            "# Guide\n\nVerified at `core/pipeline.py:900`, see "
            "[vision](project/VISION.md) and [personas](project/PERSONAS.md).\n",
        )
        clean_repo.commit(date=NEW_COMMIT_DATE)

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.status == STATUS_FAIL
        assert "core/pipeline.py:900" in result.failures[0]
        assert not [w for w in result.warnings if "stale citation" in w]

    def test_a_range_running_backwards_fails(self, clean_repo):
        """`:900-3` passed when only the range end was validated."""
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/pipeline.py:900-3`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert len(result.failures) == 1
        assert "runs backwards" in result.failures[0]

    def test_a_range_entirely_past_the_end_fails(self, clean_repo):
        """`:11-12` on a ten-line file. (`:99-4` is caught as backwards.)"""
        (clean_repo.root / "docs/GUIDE.md").write_text(
            f"# Guide\n\nSee `core/pipeline.py:{SOURCE_FILE_LINES + 1}-"
            f"{SOURCE_FILE_LINES + 2}`.\n",
            encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert len(result.failures) == 1
        assert f"has {SOURCE_FILE_LINES} lines" in result.failures[0]

    def test_an_uppercase_extension_is_still_a_citation(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `core/PIPELINE.PY:900`.\n", encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert _citation_total(result) == 2  # VISION's, plus this one

    def test_a_decimal_is_not_a_citation(self, clean_repo):
        """`3.7:1` and a clock time must not be read as file:line."""
        before = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))
        # docs/GUIDE.md holds exactly one citation; what replaces it holds none.
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nDependence 3.7:1, scan at 09:45, cost `core/pipeline.py:3.5`.\n"
            "Back to [the vision](project/VISION.md) and "
            "[the personas](project/PERSONAS.md).\n",
            encoding="utf-8",
        )

        result = check_citations(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert result.warnings == []
        # Counted, not merely unfailed: `core/pipeline.py:3.5` would otherwise
        # match as `:3`, land in range, and leave the two assertions above green.
        assert _citation_total(result) == _citation_total(before) - 1


# ---------------------------------------------------------------------------
# Check 2 — relative markdown links
# ---------------------------------------------------------------------------


class TestLinkCheck:
    def test_clean_tree_has_no_broken_links(self, clean_repo):
        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert result.status == STATUS_OK

    def test_dangling_link_fails(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee [the plan](PLAN.md).\n", encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.status == STATUS_FAIL
        assert "docs/GUIDE.md:3" in result.failures[0]
        assert "PLAN.md" in result.failures[0]

    def test_links_resolve_relative_to_the_citing_document(self, clean_repo):
        """`docs/GUIDE.md` linking `project/VISION.md` means `docs/project/VISION.md`."""
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee [vision](project/VISION.md).\n", encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []

    def test_anchor_and_query_are_stripped(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee [vision](project/VISION.md#section-7).\n", encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []

    def test_a_percent_encoded_target_is_decoded(self, clean_repo):
        before = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))
        (clean_repo.root / "docs/My Notes.md").write_text("# My notes\n", encoding="utf-8")
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee [notes](My%20Notes.md).\n", encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        # docs/GUIDE.md held two links and now holds one: the total drops by
        # exactly one, and by two if the new target form matched nothing.
        assert _link_total(result) == _link_total(before) - 1


    def test_an_angle_bracketed_target_may_contain_a_space(self, clean_repo):
        before = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))
        (clean_repo.root / "docs/My Notes.md").write_text("# My notes\n", encoding="utf-8")
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee [notes](<My Notes.md>).\n", encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert _link_total(result) == _link_total(before) - 1


    def test_a_link_title_is_not_part_of_the_target(self, clean_repo):
        before = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))
        (clean_repo.root / "docs/GUIDE.md").write_text(
            '# Guide\n\nSee [vision](project/VISION.md "The vision").\n', encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []
        assert _link_total(result) == _link_total(before) - 1


    def test_external_links_are_not_resolved(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\n[alpaca](https://alpaca.markets/docs) and [top](#intro).\n",
            encoding="utf-8",
        )

        result = check_links(clean_repo.root, iter_markdown_files(clean_repo.root))

        assert result.failures == []


# ---------------------------------------------------------------------------
# Check 3 — orphan documents
# ---------------------------------------------------------------------------


class TestOrphanCheck:
    def test_referenced_documents_are_not_orphans(self, clean_repo):
        result = check_orphans(clean_repo.root)

        assert result.failures == []
        assert result.status == STATUS_OK

    def test_a_new_orphan_fails(self, clean_repo):
        clean_repo.add("docs/LONELY.md", "# Lonely\n\nNothing points here.\n")
        clean_repo.commit(date=NEW_COMMIT_DATE)

        result = check_orphans(clean_repo.root)

        assert result.status == STATUS_FAIL
        assert len(result.failures) == 1
        assert "docs/LONELY.md" in result.failures[0]
        assert "KNOWN_ORPHAN_DOCS" in result.failures[0]

    def test_an_allowlisted_orphan_only_warns(self, clean_repo, monkeypatch):
        clean_repo.add("docs/LONELY.md", "# Lonely\n\nNothing points here.\n")
        clean_repo.commit(date=NEW_COMMIT_DATE)
        monkeypatch.setattr(
            check_doc_claims, "KNOWN_ORPHAN_DOCS", frozenset({"docs/LONELY.md"}),
        )

        result = check_orphans(clean_repo.root)

        assert result.failures == []
        assert result.status == STATUS_WARN
        assert "known orphan" in result.warnings[0]

    def test_a_stale_allowlist_entry_warns(self, clean_repo, monkeypatch):
        monkeypatch.setattr(
            check_doc_claims, "KNOWN_ORPHAN_DOCS", frozenset({"docs/GUIDE.md"}),
        )

        result = check_orphans(clean_repo.root)

        assert result.failures == []
        assert any("drop the entry" in w for w in result.warnings)

    def test_the_generated_index_does_not_rescue_an_orphan(self, clean_repo):
        """The index links everything, so counting it would make this check vacuous."""
        clean_repo.add("docs/LONELY.md", "# Lonely\n\nNothing points here.\n")
        clean_repo.commit(date=NEW_COMMIT_DATE)
        write_index(clean_repo.root)
        # Committed, not merely written: references are read from the tracked
        # set, so an untracked index could not rescue anything and the exclusion
        # would go untested.
        clean_repo.track(DOCS_INDEX_RELPATH)
        clean_repo.commit(date=NEW_COMMIT_DATE)
        index_text = (clean_repo.root / DOCS_INDEX_RELPATH).read_text(encoding="utf-8")
        assert "LONELY.md" in index_text  # the index really does reference it

        result = check_orphans(clean_repo.root)

        assert any("docs/LONELY.md" in failure for failure in result.failures)

    def test_the_allowlist_cannot_referee_its_own_entries(self, clean_repo):
        """This checker names its allowlisted orphans as literal strings.

        It is also a tracked file, so without excluding itself every allowlisted
        document counted as referenced — by the allowlist exempting it — and the
        check reported zero orphans on a tree that had five.
        """
        clean_repo.add("docs/LONELY.md", "# Lonely\n\nNothing points here.\n")
        # A stand-in for this very file, at the same path, naming the document
        # exactly the way KNOWN_ORPHAN_DOCS does.
        clean_repo.add(
            check_doc_claims.SELF_RELPATH,
            'KNOWN_ORPHAN_DOCS = frozenset({"docs/LONELY.md"})\n',
        )
        clean_repo.commit()

        result = check_orphans(clean_repo.root)

        assert any("docs/LONELY.md" in failure for failure in result.failures)

    def test_an_absent_allowlist_entry_says_so(self, clean_repo, monkeypatch):
        """Absent needs a different fix from referenced, so it gets its own words."""
        monkeypatch.setattr(
            check_doc_claims, "KNOWN_ORPHAN_DOCS", frozenset({"docs/GONE.md"}),
        )

        result = check_orphans(clean_repo.root)

        assert result.failures == []
        assert any("no longer exists" in w for w in result.warnings)

    def test_an_untracked_mention_does_not_count_as_a_reference(self, clean_repo):
        """Referenced means referenced by the committed repository."""
        clean_repo.add("docs/LONELY.md", "# Lonely\n\nNothing points here.\n")
        clean_repo.commit(date=NEW_COMMIT_DATE)
        (clean_repo.root / "scratch.md").write_text(
            "see docs/LONELY.md\n", encoding="utf-8",
        )

        result = check_orphans(clean_repo.root)

        assert any("docs/LONELY.md" in failure for failure in result.failures)


# ---------------------------------------------------------------------------
# Check 4 — the generated index is current
# ---------------------------------------------------------------------------


class TestIndexCheck:
    def test_generated_index_matches(self, clean_repo):
        result = check_index(clean_repo.root)

        assert result.failures == []
        assert result.status == STATUS_OK

    def test_missing_index_fails_with_the_regeneration_command(self, clean_repo):
        (clean_repo.root / DOCS_INDEX_RELPATH).unlink()

        result = check_index(clean_repo.root)

        assert result.status == STATUS_FAIL
        assert "does not exist" in result.failures[0]
        assert "scripts.build_docs_index" in result.failures[0]

    def test_hand_edited_index_fails_and_names_the_line(self, clean_repo):
        path = clean_repo.root / DOCS_INDEX_RELPATH
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines[1] = "<!-- edited by hand -->\n"
        path.write_text("".join(lines), encoding="utf-8")

        result = check_index(clean_repo.root)

        assert result.status == STATUS_FAIL
        assert "line 2" in result.failures[0]

    def test_a_new_document_makes_the_index_stale(self, clean_repo):
        clean_repo.add("docs/GUIDE.md", "# Guide — retitled\n\nSee [guide](GUIDE.md).\n")
        clean_repo.commit(date=NEW_COMMIT_DATE)

        result = check_index(clean_repo.root)

        assert result.status == STATUS_FAIL
        assert "stale" in result.failures[0]


# ---------------------------------------------------------------------------
# The generator
# ---------------------------------------------------------------------------


class TestGenerator:
    def test_render_is_deterministic(self, clean_repo):
        first = render_index(clean_repo.root).encode("utf-8")
        second = render_index(clean_repo.root).encode("utf-8")

        assert first == second

    def test_output_carries_neither_a_timestamp_nor_a_commit_date(self, clean_repo):
        """Both omissions guard the same thing: a check that fires on routine work.

        A generation timestamp would make the staleness check fire daily. A
        per-document commit date made it fire on every commit under docs/, which
        is what CI caught.
        """
        text = render_index(clean_repo.root)

        assert "Generated by scripts/build_docs_index.py" in text
        assert "do not edit by hand" in text
        for date in (OLD_COMMIT_DATE, NEW_COMMIT_DATE, MID_COMMIT_DATE):
            assert date.split("T")[0] not in text
        # The closure boundary is a constant of the project, not a commit date.
        assert build_docs_index.PROGRAM_CLOSURE_DATE in text

    def test_a_changed_commit_date_does_not_change_the_index(self, clean_repo):
        """The property CI found missing, pinned.

        Re-commit a document at a different date on the same side of the closure
        boundary: its title and status are unchanged, so the index must be
        byte-identical. Rendering the date put every commit under docs/ one edit
        away from a stale index.
        """
        before = render_index(clean_repo.root).encode("utf-8")
        clean_repo.add(
            "docs/GUIDE.md",
            # Same first heading, same links, different body.
            "# Guide — fixture\n\nRewritten body, `core/pipeline.py:4`, see "
            "[project/VISION.md](project/VISION.md) and "
            "[project/PERSONAS.md](project/PERSONAS.md).\n",
        )
        clean_repo.commit(date=MID_COMMIT_DATE)

        assert render_index(clean_repo.root).encode("utf-8") == before

    def test_crossing_the_closure_boundary_does_change_the_index(self, clean_repo):
        """The complement: a status change is exactly what should make it stale."""
        before = render_index(clean_repo.root).encode("utf-8")
        clean_repo.add(
            "docs/GUIDE.md",
            "# Guide — fixture\n\nSee [project/VISION.md](project/VISION.md) and "
            "[project/PERSONAS.md](project/PERSONAS.md).\n",
        )
        clean_repo.commit(date=OLD_COMMIT_DATE)

        assert render_index(clean_repo.root).encode("utf-8") != before

    def test_check_flag_agrees_then_disagrees_after_a_hand_edit(self, clean_repo):
        assert build_docs_index.main(["--check", "--root", str(clean_repo.root)]) == EXIT_OK

        path = clean_repo.root / DOCS_INDEX_RELPATH
        path.write_text(
            path.read_text(encoding="utf-8") + "- a line someone added\n", encoding="utf-8",
        )

        assert (
            build_docs_index.main(["--check", "--root", str(clean_repo.root)])
            == build_docs_index.EXIT_STALE
        )

    def test_check_flag_prints_nothing(self, clean_repo, capsys):
        build_docs_index.main(["--check", "--root", str(clean_repo.root)])

        captured = capsys.readouterr()
        assert captured.out == ""
        assert captured.err == ""

    def test_writing_twice_changes_nothing(self, clean_repo):
        before = (clean_repo.root / DOCS_INDEX_RELPATH).read_bytes()

        assert write_index(clean_repo.root) is False
        assert (clean_repo.root / DOCS_INDEX_RELPATH).read_bytes() == before

    def test_the_header_names_no_guard_outside_these_scripts(self):
        """The header used to claim `make docs-check` fails on a stale index.

        No such target existed: a false claim about a guard, baked into the
        artifact whose purpose is to stop false claims about guards. The header
        may name only what lives in these scripts.
        """
        assert "make " not in build_docs_index.HEADER
        assert "scripts/check_doc_claims.py" in build_docs_index.HEADER

    def test_the_index_does_not_index_itself(self, clean_repo):
        text = render_index(clean_repo.root)

        assert "README.md" not in text

    def test_binding_documents_come_first(self, clean_repo):
        text = render_index(clean_repo.root)

        assert text.index("Binding source-of-truth") < text.index("project/VISION.md")
        # VISION before PERSONAS is CLAUDE.md's order, the reverse of alphabetical.
        assert text.index("project/VISION.md") < text.index("project/PERSONAS.md")
        assert text.index("project/PERSONAS.md") < text.index("docs/GUIDE.md".split("/")[-1])

    def test_commit_date_decides_live_versus_closed_era(self, clean_repo):
        clean_repo.add(
            "docs/GUIDE.md",
            "# Guide — fixture\n\nSee [vision](project/VISION.md) and "
            "[personas](project/PERSONAS.md).\n",
        )
        clean_repo.commit(date=OLD_COMMIT_DATE)

        lines = render_index(clean_repo.root).splitlines()
        guide = next(line for line in lines if "GUIDE.md" in line)
        vision = next(line for line in lines if "VISION.md" in line)

        assert build_docs_index.STATUS_CLOSED_ERA in guide
        assert build_docs_index.STATUS_LIVE in vision

    def test_status_override_wins_over_the_commit_date(self, clean_repo, monkeypatch):
        monkeypatch.setattr(
            build_docs_index,
            "STATUS_OVERRIDES",
            {"docs/GUIDE.md": build_docs_index.STATUS_SUPERSEDED},
        )

        line = next(
            line for line in render_index(clean_repo.root).splitlines() if "GUIDE.md" in line
        )

        assert build_docs_index.STATUS_SUPERSEDED in line

    def test_stale_status_override_refuses_to_render(self, clean_repo, monkeypatch):
        """A map naming a document that no longer exists is itself a stale claim."""
        monkeypatch.setattr(
            build_docs_index,
            "STATUS_OVERRIDES",
            {"docs/RENAMED_AWAY.md": build_docs_index.STATUS_LIVE},
        )

        with pytest.raises(IndexBuildError, match="docs/RENAMED_AWAY.md"):
            render_index(clean_repo.root)

    def test_uncommitted_document_refuses_to_render(self, clean_repo):
        """Without a commit date the output is not reproducible, so render nothing."""
        (clean_repo.root / "docs/NEW.md").write_text("# New\n", encoding="utf-8")

        with pytest.raises(IndexBuildError, match="no commit date"):
            render_index(clean_repo.root)

    def test_empty_docs_tree_is_an_error_not_an_empty_index(self, tmp_path, neutral_hand_maps):
        repo = FixtureRepo(tmp_path)
        repo.init()
        repo.add("README.md", "# Fixture\n")
        repo.commit()

        with pytest.raises(build_docs_index.NoDocumentsError):
            render_index(repo.root)


# ---------------------------------------------------------------------------
# The checker end to end
# ---------------------------------------------------------------------------


class TestCheckerEndToEnd:
    def test_clean_tree_exits_zero(self, clean_repo, capsys):
        assert main(["--root", str(clean_repo.root)]) == EXIT_OK
        assert "CLEAN" in capsys.readouterr().out

    def test_a_tree_broken_three_ways_exits_non_zero_and_names_each(self, clean_repo, capsys):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\n"
            "A citation past the end: `core/pipeline.py:900`.\n"
            "A dangling link: [plan](PLAN.md).\n",
            encoding="utf-8",
        )
        index_path = clean_repo.root / DOCS_INDEX_RELPATH
        index_path.write_text(
            index_path.read_text(encoding="utf-8") + "- stale line\n", encoding="utf-8",
        )

        assert main(["--root", str(clean_repo.root)]) == EXIT_CLAIM_DIVERGED

        out = capsys.readouterr().out
        assert "core/pipeline.py:900" in out
        assert "PLAN.md" in out
        assert DOCS_INDEX_RELPATH in out
        assert "DIVERGED" in out

    def test_every_check_runs_even_when_an_earlier_one_fails(self, clean_repo):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\n`core/pipeline.py:900` and [plan](PLAN.md).\n", encoding="utf-8",
        )

        results = _by_name(run_all_checks(clean_repo.root))

        assert {"citations", "links", "orphans", "index"} == set(results)
        assert results["citations"].failures
        assert results["links"].failures

    def test_warnings_alone_do_not_fail(self, clean_repo, capsys):
        (clean_repo.root / "docs/GUIDE.md").write_text(
            "# Guide\n\nSee `pipeline.py:900`, [vision](project/VISION.md) and "
            "[personas](project/PERSONAS.md).\n",
            encoding="utf-8",
        )
        write_index(clean_repo.root)

        assert main(["--root", str(clean_repo.root)]) == EXIT_OK
        assert "warn" in capsys.readouterr().out

    def test_quiet_suppresses_the_passing_lines(self, clean_repo, capsys):
        main(["--quiet", "--root", str(clean_repo.root)])

        out = capsys.readouterr().out
        assert STATUS_OK not in out
        assert "CLEAN" in out

    def test_the_checker_writes_nothing(self, clean_repo):
        """Read-only is a requirement, not a description."""
        before = _tree_fingerprint(clean_repo.root)

        run_all_checks(clean_repo.root)

        assert _tree_fingerprint(clean_repo.root) == before


def _tree_fingerprint(root: Path) -> dict[str, tuple[int, int]]:
    """Size and mtime of every file outside .git, to catch any write."""
    return {
        path.relative_to(root).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns)
        for path in sorted(root.rglob("*"))
        if path.is_file() and ".git" not in path.parts
    }


# ---------------------------------------------------------------------------
# Wiring against the real checkout — structural claims only, never content
# ---------------------------------------------------------------------------


class TestRealCheckoutWiring:
    def test_skipped_directories_are_actually_skipped(self):
        found = iter_markdown_files(REPO_ROOT)

        assert found, "the real checkout has markdown files"
        for relpath in found:
            assert not any(
                part in check_doc_claims.SKIP_DIR_NAMES for part in Path(relpath).parts
            ), relpath

    def test_the_real_tree_is_actually_scanned(self):
        """Guards against a traversal that silently matches nothing."""
        result = check_citations(REPO_ROOT, iter_markdown_files(REPO_ROOT))

        assert "citation(s)" in result.summary
        assert not result.summary.startswith("0 citation(s)")
