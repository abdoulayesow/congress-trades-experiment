"""Tests for scripts/push_state.py — dashboard mirror sidecar (CH-020)."""

from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
import requests

from core.config import CapTraderConfig
from scripts import push_state as ps
from tests.conftest import insert_signal


# ---------------------------------------------------------------------------
# Naive-timestamp normalization (B3 — dashboard "X ago" timezone fix)
# ---------------------------------------------------------------------------


class TestNormalizeNaiveUtc:
    """Legacy SQLite ``trades.created_at`` is stored as naive ``'%Y-%m-%d %H:%M:%S'``.

    The dashboard parses that string with ``Date.parse`` which interprets it as
    *local* time, drifting "X ago" labels by the operator's TZ offset. The wire
    boundary in ``build_state`` re-stamps it as tz-aware UTC ISO.
    """

    def test_naive_string_becomes_tz_aware_iso(self):
        result = ps._normalize_naive_utc("2026-05-19 12:01:15")
        assert result is not None
        # Must parse back as UTC.
        parsed = datetime.fromisoformat(result)
        assert parsed.tzinfo is not None
        assert parsed.utcoffset() == timezone.utc.utcoffset(parsed)
        assert parsed.year == 2026 and parsed.hour == 12

    def test_tz_aware_iso_passes_through_unchanged(self):
        already = "2026-05-19T13:30:19.875525+00:00"
        assert ps._normalize_naive_utc(already) == already

    def test_z_suffix_iso_passes_through_unchanged(self):
        already = "2026-05-19T13:30:19Z"
        assert ps._normalize_naive_utc(already) == already

    def test_none_and_empty_pass_through(self):
        assert ps._normalize_naive_utc(None) is None
        assert ps._normalize_naive_utc("") == ""

    def test_unparseable_string_passes_through(self):
        # Defensive: a single bad row must not fail the whole push.
        assert ps._normalize_naive_utc("not a timestamp") == "not a timestamp"

    def test_build_recent_fills_normalizes_naive_created_at(self):
        rows = [
            {"id": 1, "ticker": "AAA", "created_at": "2026-05-19 12:01:15"},
            {"id": 2, "ticker": "BBB", "created_at": "2026-05-19T13:30:19+00:00"},
        ]
        with patch.object(ps, "get_trades_since", return_value=rows):
            result = ps._build_recent_fills(days=90)
        assert "T" in result[0]["created_at"]
        assert result[0]["created_at"].endswith("+00:00")
        assert result[1]["created_at"] == "2026-05-19T13:30:19+00:00"


# ---------------------------------------------------------------------------
# Canonicalization + signing (golden vector — shared with dashboard Vitest)
# ---------------------------------------------------------------------------


class TestCanonicalize:
    def test_sorts_keys_and_strips_whitespace(self):
        """Both sides MUST agree byte-for-byte on this representation."""
        body = ps.canonicalize({"b": 2, "a": 1, "nested": {"y": 4, "x": 3}})
        assert body == b'{"a":1,"b":2,"nested":{"x":3,"y":4}}'

    def test_equivalent_dicts_produce_identical_bytes(self):
        """Insertion order does not affect canonical form."""
        a = ps.canonicalize({"x": 1, "y": 2})
        b = ps.canonicalize({"y": 2, "x": 1})
        assert a == b


class TestSignPayload:
    def test_golden_vector_matches_known_hmac(self):
        """Pin the HMAC computation. If this changes, the dashboard breaks."""
        signature = ps.sign_payload(b'{"a":1,"b":2}', "test-secret")
        # Verified: echo -n '{"a":1,"b":2}' | openssl dgst -sha256 -hmac test-secret
        # Dashboard Vitest must reproduce this exact digest.
        assert signature == (
            "b21e0b5a5b0497b13fd05cb02fc84962ec48c6bfe1c7929f060fbdc860163488"
        )

    def test_different_secret_produces_different_signature(self):
        body = b'{"a":1}'
        assert ps.sign_payload(body, "secret-a") != ps.sign_payload(body, "secret-b")


# ---------------------------------------------------------------------------
# push_state_safe — must never raise
# ---------------------------------------------------------------------------


class TestPushStateSafe:
    @pytest.fixture(autouse=True)
    def _isolate_env(self, monkeypatch):
        monkeypatch.delenv("DASHBOARD_PUSH_URL", raising=False)
        monkeypatch.delenv("DASHBOARD_PUSH_SECRET", raising=False)

    def test_missing_env_logs_and_returns(self, caplog):
        ps.push_state_safe(config=MagicMock(), reason="test")
        assert any(
            "DASHBOARD_PUSH_URL" in rec.message and rec.levelname == "WARNING"
            for rec in caplog.records
        )

    def test_connection_error_is_swallowed(self, monkeypatch, caplog):
        monkeypatch.setenv("DASHBOARD_PUSH_URL", "https://example.invalid/api/state")
        monkeypatch.setenv("DASHBOARD_PUSH_SECRET", "x")
        with patch.object(ps, "build_state", return_value={"schema_version": 1}):
            with patch("scripts.push_state.requests.post") as mock_post:
                mock_post.side_effect = requests.ConnectionError("boom")
                ps.push_state_safe(config=MagicMock(), reason="test")
        assert any("failed" in rec.message.lower() for rec in caplog.records)

    def test_non_2xx_response_logs_warning(self, monkeypatch, caplog):
        monkeypatch.setenv("DASHBOARD_PUSH_URL", "https://example.invalid/api/state")
        monkeypatch.setenv("DASHBOARD_PUSH_SECRET", "x")
        with patch.object(ps, "build_state", return_value={"schema_version": 1}):
            with patch("scripts.push_state.requests.post") as mock_post:
                mock_post.return_value = MagicMock(status_code=401)
                ps.push_state_safe(config=MagicMock(), reason="test")
        assert any(
            "non-2xx" in rec.message and rec.levelname == "WARNING"
            for rec in caplog.records
        )

    def test_2xx_response_logs_info(self, monkeypatch, caplog):
        monkeypatch.setenv("DASHBOARD_PUSH_URL", "https://example.invalid/api/state")
        monkeypatch.setenv("DASHBOARD_PUSH_SECRET", "x")
        with patch.object(ps, "build_state", return_value={"schema_version": 1}):
            with patch("scripts.push_state.requests.post") as mock_post:
                mock_post.return_value = MagicMock(status_code=200)
                ps.push_state_safe(config=MagicMock(), reason="test")
        assert any(
            "ok" in rec.message and rec.levelname == "INFO"
            for rec in caplog.records
        )

    def test_one_retry_on_connection_error(self, monkeypatch):
        monkeypatch.setenv("DASHBOARD_PUSH_URL", "https://example.invalid/api/state")
        monkeypatch.setenv("DASHBOARD_PUSH_SECRET", "x")
        with patch.object(ps, "build_state", return_value={"schema_version": 1}):
            with patch("scripts.push_state.requests.post") as mock_post:
                mock_post.side_effect = [
                    requests.ConnectionError("first attempt"),
                    MagicMock(status_code=200),
                ]
                ps.push_state_safe(config=MagicMock(), reason="test")
                assert mock_post.call_count == 2


# ---------------------------------------------------------------------------
# CH parser — defensive against the freeform doc shape
# ---------------------------------------------------------------------------


class TestChParser:
    def test_parses_real_change_hypothesis_doc(self):
        entries = ps._build_ch()
        assert len(entries) >= 3, "expected at least 3 CHs in the doc"
        for entry in entries:
            assert entry["id"].startswith("CH-")
            assert entry["title"]
            assert entry["status"]  # may be 'unknown' but never empty

    def test_returns_empty_list_when_doc_missing(self, monkeypatch, tmp_path):
        monkeypatch.setattr(ps, "CH_DOC_PATH", tmp_path / "does-not-exist.md")
        assert ps._build_ch() == []

    def test_extract_metadata_strips_markdown_bold(self):
        lines = [
            "",
            "- **Date:** 2026-04-23",
            "- **Status:** confirmed (applied)",
            "- **What changed:** thing",
        ]
        found = ps._extract_ch_metadata(lines, start_idx=0)
        assert found == {"date": "2026-04-23", "status": "confirmed (applied)"}

    def test_extract_metadata_stops_at_next_ch_header(self):
        lines = [
            "- **Date:** 2026-04-23",
            "### CH-002: next entry",
            "- **Status:** should-not-be-found",
        ]
        found = ps._extract_ch_metadata(lines, start_idx=0)
        assert found == {"date": "2026-04-23"}


# ---------------------------------------------------------------------------
# Scheduling helper — picks next future time
# ---------------------------------------------------------------------------


class TestNextScanIso:
    def test_returns_none_for_empty_times(self):
        assert ps._next_scan_iso([]) is None

    def test_skips_unparseable_entries(self):
        assert ps._next_scan_iso(["not-a-time", "also-bad"]) is None

    def test_picks_earliest_future_time(self):
        result = ps._next_scan_iso(["09:35", "13:00"])
        assert result is not None
        assert result.endswith("+00:00")


# ---------------------------------------------------------------------------
# Service builder — reads system_state written by main.py at startup
# ---------------------------------------------------------------------------


class TestBuildService:
    def test_returns_defaults_when_state_empty(self, tmp_db):
        service = ps._build_service()
        assert service["status"] == "active"
        assert service["pid"] is None
        assert service["restarts"] == 0
        assert service["started_at"] is None
        assert service["uptime_seconds"] is None

    def test_reads_state_written_by_startup(self, tmp_db):
        from data.database import set_system_state
        set_system_state("bot_starts", "3")
        set_system_state("bot_pid", "1234")
        set_system_state("bot_started_at", "2026-06-04T19:35:00+00:00")
        service = ps._build_service()
        # 3 starts = 2 restarts (first start is not a restart)
        assert service["restarts"] == 2
        assert service["pid"] == 1234
        assert service["started_at"] == "2026-06-04T19:35:00+00:00"
        assert isinstance(service["uptime_seconds"], int)


# ---------------------------------------------------------------------------
# Gate builders — exercise the SQLite paths
# ---------------------------------------------------------------------------


class TestGateB:
    def test_passes_with_one_closed_trade(self, tmp_db):
        sig_id = insert_signal()
        from data.database import create_trade, update_trade_close
        trade_id = create_trade(
            signal_id=sig_id, claude_log_id=None, ticker="AAPL",
            quantity=10, entry_price=100.0, trailing_stop_pct=15.0,
            stop_price=85.0,
        )
        update_trade_close(trade_id, close_price=120.0, realized_pnl=200.0,
                           closed_at="2026-06-04T15:30:00+00:00")
        gate = ps._build_gate_b()
        assert gate == {"passed": True, "completed": 1, "required": 1}

    def test_fails_with_no_closed_trades(self, tmp_db):
        gate = ps._build_gate_b()
        assert gate == {"passed": False, "completed": 0, "required": 1}


# ---------------------------------------------------------------------------
# Phase label — string composition matters for the dashboard header
# ---------------------------------------------------------------------------


class TestPhaseLabel:
    def test_live_mode(self):
        assert ps._phase_label({"passed": True}, {"passed": True}, paper=False) \
            == "Phase 2 · live"

    def test_paper_both_gates_passed(self):
        assert ps._phase_label({"passed": True}, {"passed": True}, paper=True) \
            == "Phase 1-extended · Gate B cleared"

    def test_paper_gate_a_only(self):
        assert ps._phase_label({"passed": True}, {"passed": False}, paper=True) \
            == "Phase 1-extended · Gate A cleared"

    def test_paper_neither_gate(self):
        assert ps._phase_label({"passed": False}, {"passed": False}, paper=True) \
            == "Phase 1-extended"
