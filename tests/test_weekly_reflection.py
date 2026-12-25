"""Tests for ai/weekly_reflection.py — S10.1 weekly meta-reflection."""

import json
from unittest.mock import MagicMock, patch

import pytest

from core.config import ClaudeConfig
from core.models import WeeklyReflection
from ai.weekly_reflection import (
    _estimate_cost,
    _parse_weekly_response,
    build_weekly_prompt,
    gather_weekly_data,
    generate_weekly_reflection,
    get_latest_weekly_reflection,
    reset_weekly_cost,
)
from data.database import (
    create_reflection,
    get_db,
    get_system_state,
    get_weekly_funnel_counts,
    set_system_state,
)


# ---------------------------------------------------------------------------
# Cost estimation
# ---------------------------------------------------------------------------


class TestCostEstimation:
    def test_zero_tokens(self):
        assert _estimate_cost(0, 0) == 0.0

    def test_realistic_estimate(self):
        # 1000 input + 500 output tokens @ Opus 4.7 ($15/$75 per MTok)
        cost = _estimate_cost(1000, 500)
        assert cost > 0
        assert cost < 0.10  # ~$0.05 under current pricing

    def test_large_call(self):
        # 100k input + 2k output @ Opus 4.7 ($15/$75 per MTok) -> 1.5 + 0.15 = 1.65
        cost = _estimate_cost(100_000, 2_000)
        assert cost == pytest.approx(1.65, abs=0.01)


# ---------------------------------------------------------------------------
# Response parsing
# ---------------------------------------------------------------------------


class TestParseWeeklyResponse:
    def test_valid_json(self):
        raw = json.dumps({
            "patterns_detected": ["Pattern 1", "Pattern 2"],
            "strengths_observed": ["Strength 1"],
            "concerns": ["Concern 1"],
            "attention_area": "Watch sector rotation",
            "summary": "Good week overall.",
        })
        result = _parse_weekly_response(raw)
        assert result is not None
        assert len(result.patterns_detected) == 2
        assert result.attention_area == "Watch sector rotation"

    def test_json_in_code_fence(self):
        raw = '```json\n{"patterns_detected": [], "strengths_observed": [], "concerns": [], "attention_area": "test", "summary": "ok"}\n```'
        result = _parse_weekly_response(raw)
        assert result is not None

    def test_invalid_json_returns_none(self):
        assert _parse_weekly_response("not json at all") is None

    def test_empty_response(self):
        assert _parse_weekly_response("") is None

    def test_partial_fields_still_valid(self):
        """WeeklyReflection has defaults, so partial JSON can still parse."""
        raw = json.dumps({"summary": "Just a summary"})
        result = _parse_weekly_response(raw)
        assert result is not None
        assert result.summary == "Just a summary"
        assert result.patterns_detected == []


# ---------------------------------------------------------------------------
# Data gathering
# ---------------------------------------------------------------------------


class TestGatherWeeklyData:
    def test_returns_expected_keys(self, tmp_db):
        data = gather_weekly_data()
        assert "signals_summary" in data
        assert "funnel_summary" in data
        assert "trades_summary" in data
        assert "closed_positions_summary" in data
        assert "week_pnl" in data
        assert "open_positions_count" in data

    def test_empty_week(self, tmp_db):
        data = gather_weekly_data()
        assert "0 signals" in data["signals_summary"]
        assert "No trades" in data["trades_summary"]

    def test_funnel_summary_format(self, tmp_db):
        data = gather_weekly_data()
        assert "Signals:" in data["funnel_summary"]
        assert "Screening passed:" in data["funnel_summary"]
        assert "Technical passed:" in data["funnel_summary"]
        assert "Claude BUY:" in data["funnel_summary"]
        assert "Trades placed:" in data["funnel_summary"]
        assert "->" in data["funnel_summary"]


# ---------------------------------------------------------------------------
# Funnel counts (CH-005)
# ---------------------------------------------------------------------------


def _insert_signal(conn) -> int:
    cur = conn.execute(
        "INSERT INTO signals (ticker, politician_name, transaction_type) "
        "VALUES ('AAPL', 'Test', 'Purchase')"
    )
    return cur.lastrowid


def _insert_filter_results(conn, signal_id: int, passed_filters: list[str]) -> None:
    """Write one filter_results row per gate plus atr (matches run_all_filters)."""
    all_filters = ("trend", "rsi", "volume", "atr", "earnings")
    conn.executemany(
        "INSERT INTO filter_results (signal_id, filter_name, passed) VALUES (?, ?, ?)",
        [(signal_id, name, 1 if name in passed_filters else 0) for name in all_filters],
    )


def _insert_claude_log(conn, signal_id: int, action: str) -> None:
    conn.execute(
        "INSERT INTO claude_logs (signal_id, prompt_version, prompt_text, action) "
        "VALUES (?, 'v1', 'prompt', ?)",
        (signal_id, action),
    )


class TestGetWeeklyFunnelCounts:
    def test_empty_db_returns_zeros(self, tmp_db):
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts == {
            "signals": 0,
            "screening_passed": 0,
            "technical_passed": 0,
            "claude_buy": 0,
        }

    def test_signal_with_no_filter_results_only_counts_at_signals_stage(self, tmp_db):
        with get_db() as conn:
            _insert_signal(conn)
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts["signals"] == 1
        assert counts["screening_passed"] == 0
        assert counts["technical_passed"] == 0

    def test_signal_reaches_technical_stage(self, tmp_db):
        with get_db() as conn:
            sid = _insert_signal(conn)
            _insert_filter_results(conn, sid, passed_filters=["trend", "rsi", "volume", "earnings", "atr"])
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts["signals"] == 1
        assert counts["screening_passed"] == 1
        assert counts["technical_passed"] == 1

    def test_partial_gate_pass_does_not_count_as_technical_passed(self, tmp_db):
        with get_db() as conn:
            sid = _insert_signal(conn)
            _insert_filter_results(conn, sid, passed_filters=["trend", "rsi", "volume"])
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts["screening_passed"] == 1
        assert counts["technical_passed"] == 0

    def test_atr_failure_does_not_block_technical_passed(self, tmp_db):
        with get_db() as conn:
            sid = _insert_signal(conn)
            _insert_filter_results(conn, sid, passed_filters=["trend", "rsi", "volume", "earnings"])
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts["technical_passed"] == 1

    def test_latest_evaluation_wins_when_a_signal_is_re_evaluated(self, tmp_db):
        """CH-024: with append-only rows, only the newest verdict counts.

        A signal that passed on Monday and failed on Thursday must not be
        reported as having cleared the technical gate. Counting every row
        would let the stale pass mask the current fail.
        """
        with get_db() as conn:
            sid = _insert_signal(conn)
            conn.executemany(
                "INSERT INTO filter_results "
                "(signal_id, filter_name, passed, created_at) VALUES (?, ?, ?, ?)",
                [
                    (sid, name, 1, "2026-07-20 17:00:00")
                    for name in ("trend", "rsi", "volume", "atr", "earnings")
                ]
                + [
                    (sid, "volume", 0, "2026-07-23 17:00:00"),
                ],
            )

        counts = get_weekly_funnel_counts("2020-01-01")

        assert counts["technical_passed"] == 0

    def test_re_pass_after_earlier_failure_counts(self, tmp_db):
        """The symmetric case: a later pass supersedes an earlier failure."""
        with get_db() as conn:
            sid = _insert_signal(conn)
            conn.executemany(
                "INSERT INTO filter_results "
                "(signal_id, filter_name, passed, created_at) VALUES (?, ?, ?, ?)",
                [
                    (sid, "volume", 0, "2026-07-20 17:00:00"),
                ]
                + [
                    (sid, name, 1, "2026-07-23 17:00:00")
                    for name in ("trend", "rsi", "volume", "atr", "earnings")
                ],
            )

        counts = get_weekly_funnel_counts("2020-01-01")

        assert counts["technical_passed"] == 1

    def test_claude_buy_count(self, tmp_db):
        with get_db() as conn:
            sid1 = _insert_signal(conn)
            sid2 = _insert_signal(conn)
            _insert_claude_log(conn, sid1, "BUY")
            _insert_claude_log(conn, sid2, "SKIP")
        counts = get_weekly_funnel_counts("2020-01-01")
        assert counts["claude_buy"] == 1

    def test_cutoff_excludes_older_rows(self, tmp_db):
        future_cutoff = "2099-01-01"
        with get_db() as conn:
            _insert_signal(conn)
        counts = get_weekly_funnel_counts(future_cutoff)
        assert counts["signals"] == 0


# ---------------------------------------------------------------------------
# Prompt building
# ---------------------------------------------------------------------------


class TestBuildWeeklyPrompt:
    def test_template_populated(self, tmp_db):
        data = gather_weekly_data()
        config = ClaudeConfig()
        prompt = build_weekly_prompt(data, config)
        assert "signals" in prompt.lower()
        # All data placeholders should be replaced (template uses {{}} for JSON examples)
        assert "{signals_summary}" not in prompt
        assert "{funnel_summary}" not in prompt
        assert "{trades_summary}" not in prompt
        assert "{week_pnl}" not in prompt

    def test_uses_v2_template_by_default(self, tmp_db):
        data = gather_weekly_data()
        prompt = build_weekly_prompt(data, ClaudeConfig())
        assert "Pipeline Funnel" in prompt

    def test_v1_template_still_loadable(self, tmp_db):
        data = gather_weekly_data()
        prompt = build_weekly_prompt(data, ClaudeConfig(reflection_prompt_version="v1"))
        assert "Pipeline Funnel" not in prompt
        assert "Signals Processed" in prompt


# ---------------------------------------------------------------------------
# Full generation (mocked Claude)
# ---------------------------------------------------------------------------


class TestGenerateWeeklyReflection:
    @patch("ai.weekly_reflection._get_client")
    def test_successful_generation(self, mock_get_client, tmp_db):
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=json.dumps({
            "patterns_detected": ["Tech sector outperformed"],
            "strengths_observed": ["Good risk management"],
            "concerns": [],
            "attention_area": "Watch earnings season",
            "summary": "Solid week of trading.",
        }))]
        mock_response.usage.input_tokens = 500
        mock_response.usage.output_tokens = 200

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        mock_get_client.return_value = mock_client

        config = ClaudeConfig()
        result = generate_weekly_reflection(config)

        assert result is not None
        assert len(result.patterns_detected) == 1
        assert result.cost_usd > 0

    @patch("ai.weekly_reflection._get_client")
    def test_stored_to_reflections_table(self, mock_get_client, tmp_db):
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=json.dumps({
            "patterns_detected": ["P1"],
            "strengths_observed": ["S1"],
            "concerns": [],
            "attention_area": "A1",
            "summary": "Sum",
        }))]
        mock_response.usage.input_tokens = 100
        mock_response.usage.output_tokens = 50

        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        mock_get_client.return_value = mock_client

        config = ClaudeConfig()
        generate_weekly_reflection(config)

        content = get_latest_weekly_reflection()
        assert content is not None
        assert "Weekly Reflection" in content

    def test_cost_cap_blocks_expensive_call(self, tmp_db):
        """If weekly cost already at cap, should abort."""
        set_system_state("weekly_reflection_cost_usd", "2.0")
        config = ClaudeConfig()
        result = generate_weekly_reflection(config)
        assert result is None


# ---------------------------------------------------------------------------
# Cost tracking
# ---------------------------------------------------------------------------


class TestWeeklyCostTracking:
    def test_reset_cost(self, tmp_db):
        set_system_state("weekly_reflection_cost_usd", "1.5")
        reset_weekly_cost()
        assert get_system_state("weekly_reflection_cost_usd") == "0"


# ---------------------------------------------------------------------------
# Latest reflection retrieval
# ---------------------------------------------------------------------------


class TestGetLatestReflection:
    def test_none_when_empty(self, tmp_db):
        assert get_latest_weekly_reflection() is None

    def test_returns_most_recent(self, tmp_db):
        id1 = create_reflection(None, "weekly", "Week 1 reflection")
        id2 = create_reflection(None, "weekly", "Week 2 reflection")
        assert id2 > id1  # second insert has higher ID
        result = get_latest_weekly_reflection()
        # Both have same created_at (same second), so order by id DESC
        assert "Week" in result
