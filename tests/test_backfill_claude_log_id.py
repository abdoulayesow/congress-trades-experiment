"""Tests for scripts/backfill_claude_log_id.py resolution logic.

The interesting case is a signal re-evaluated on several scans: trade 8 (UBS,
signal 87963) joins to claude_logs 48, 58 and 99. The original script aborted
the entire run on any such trade, which made it unusable for exactly the rows
it was written to repair.
"""

from scripts.backfill_claude_log_id import (
    Candidate,
    resolve_candidates,
)


class TestResolveCandidates:
    def test_single_candidate_is_used(self):
        candidates = [Candidate(claude_log_id=43, created_at="2026-07-17 17:00:14")]

        resolved, how = resolve_candidates(candidates, "2026-07-17 17:00:18")

        assert resolved == 43
        assert how == "unique"

    def test_no_candidates_is_unresolved(self):
        """A trade with no decision record is a real hole — never guess."""
        resolved, how = resolve_candidates([], "2026-07-17 17:00:18")

        assert resolved is None
        assert how == "NO MATCH"

    def test_picks_newest_decision_at_or_before_open(self):
        """Mirrors trade 8 (UBS): the 7/22 decision is what the trade acted on.

        Logs 58 and 99 are re-evaluations of the same signal on later scans and
        must not be credited with a trade that opened before they existed.
        """
        candidates = [
            Candidate(claude_log_id=48, created_at="2026-07-22 17:02:50"),
            Candidate(claude_log_id=58, created_at="2026-07-23 17:03:04"),
            Candidate(claude_log_id=99, created_at="2026-07-30 17:03:18"),
        ]

        resolved, how = resolve_candidates(candidates, "2026-07-22 17:03:20")

        assert resolved == 48
        assert how == "nearest-before-open"

    def test_picks_latest_when_several_precede_open(self):
        """The decision acted on is the most recent one, not the first."""
        candidates = [
            Candidate(claude_log_id=10, created_at="2026-07-20 17:00:00"),
            Candidate(claude_log_id=11, created_at="2026-07-21 17:00:00"),
            Candidate(claude_log_id=12, created_at="2026-07-30 17:00:00"),
        ]

        resolved, how = resolve_candidates(candidates, "2026-07-22 13:00:00")

        assert resolved == 11

    def test_all_candidates_after_open_is_unresolved(self):
        """Nothing preceded the fill, so no candidate can have caused it."""
        candidates = [
            Candidate(claude_log_id=58, created_at="2026-07-23 17:03:04"),
            Candidate(claude_log_id=99, created_at="2026-07-30 17:03:18"),
        ]

        resolved, how = resolve_candidates(candidates, "2026-07-22 17:03:20")

        assert resolved is None
        assert how == "NO MATCH"

    def test_candidate_exactly_at_anchor_is_eligible(self):
        candidates = [
            Candidate(claude_log_id=7, created_at="2026-07-22 17:03:20"),
            Candidate(claude_log_id=8, created_at="2026-07-23 17:03:20"),
        ]

        resolved, _ = resolve_candidates(candidates, "2026-07-22 17:03:20")

        assert resolved == 7
