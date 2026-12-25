"""Tests for ai/claude_engine.py — prompt building, API call, response parsing."""

import json
import sqlite3
from unittest.mock import MagicMock, patch

import anthropic
import pytest

from ai.claude_engine import (
    MIN_TRACKED_TRADES_FOR_HISTORY,
    _format_historical_context,
    _format_politician_track_record,
    _parse_claude_response,
    build_prompt,
    call_claude,
    evaluate_signal,
)
from core.config import ClaudeConfig
from core.models import (
    ClaudeDecision,
    CongressSignal,
    PastTradeContext,
    PoliticianRecord,
    SignalFilterSummary,
    TechnicalSnapshot,
    TradeAction,
)


@pytest.fixture
def config():
    return ClaudeConfig(
        model="claude-opus-4-7",
        decision_prompt_version="v1",
        confidence_threshold=0.7,
        api_timeout_seconds=30,
        max_retries=3,
    )


@pytest.fixture
def summary():
    signal = CongressSignal(
        ticker="AAPL",
        politician_name="Nancy Pelosi",
        party="D",
        state="CA",
        transaction_type="Purchase",
        amount_range="$50,001 - $100,000",
        transaction_date="2026-04-01",
        disclosure_date="2026-04-05",
        convergence_count=2,
        signal_id=1,
    )
    technical = TechnicalSnapshot(
        ticker="AAPL",
        current_price=175.50,
        sma_50=165.00,
        sma_10=172.00,
        sma_30=168.00,
        rsi_14=52.3,
        volume_current=5000000,
        volume_avg_20=4000000,
        volume_ratio=1.25,
        atr_14=3.50,
    )
    politician = PoliticianRecord(
        name="Nancy Pelosi",
        party="D",
        state="CA",
        total_trades_tracked=10,
        profitable_trades=7,
        win_rate=0.70,
    )
    return SignalFilterSummary(
        signal=signal,
        technical=technical,
        filters=[],
        all_passed=True,
        politician=politician,
    )


def _make_valid_response_json(**overrides):
    data = {
        "action": "BUY",
        "confidence": 0.85,
        "reasoning": "Strong technical setup with congressional support.",
        "risk_notes": "RSI approaching overbought territory.",
        "suggested_stop_pct": 15.0,
    }
    data.update(overrides)
    return json.dumps(data)


# ---------------------------------------------------------------------------
# Prompt building tests (S4.1)
# ---------------------------------------------------------------------------


class TestBuildPrompt:
    def test_deterministic(self, summary, config):
        """Same inputs always produce the same prompt."""
        prompt1 = build_prompt(summary, [], config)
        prompt2 = build_prompt(summary, [], config)
        assert prompt1 == prompt2

    def test_populates_signal_data(self, summary, config):
        prompt = build_prompt(summary, [], config)
        assert "Nancy Pelosi" in prompt
        assert "AAPL" in prompt
        assert "Purchase" in prompt
        assert "$50,001 - $100,000" in prompt

    def test_populates_technical_data(self, summary, config):
        prompt = build_prompt(summary, [], config)
        assert "175.50" in prompt
        assert "165.00" in prompt
        assert "52.3" in prompt
        assert "1.25" in prompt
        # MA trend labels rendered (not raw Python conditionals)
        assert "price is above" in prompt
        assert "bullish (10 > 30)" in prompt

    def test_with_history(self, summary, config):
        history = [
            PastTradeContext(
                ticker="AAPL",
                politician_name="Nancy Pelosi",
                action="BUY",
                confidence=0.75,
                entry_price=150.0,
                realized_pnl=500.0,
                reasoning="Previous signal",
            )
        ]
        prompt = build_prompt(summary, history, config)
        assert "Previous signal" in prompt
        assert "+500.00" in prompt
        assert "No prior trade history" not in prompt

    def test_without_history(self, summary, config):
        prompt = build_prompt(summary, [], config)
        assert "No prior trade history" in prompt


class TestFormatPoliticianTrackRecord:
    """CH-007: neutral-prior framing for untracked politicians."""

    def test_none_politician_returns_neutral_prior(self):
        result = _format_politician_track_record(None)
        assert "not yet tracked" in result
        assert "neutral prior" in result

    def test_below_threshold_returns_neutral_prior(self):
        politician = PoliticianRecord(
            name="New Member",
            total_trades_tracked=MIN_TRACKED_TRADES_FOR_HISTORY - 1,
            profitable_trades=0,
            win_rate=0.0,
        )
        result = _format_politician_track_record(politician)
        assert "not yet tracked" in result

    def test_at_threshold_returns_track_record(self):
        politician = PoliticianRecord(
            name="Seasoned",
            total_trades_tracked=MIN_TRACKED_TRADES_FOR_HISTORY,
            profitable_trades=3,
            win_rate=0.60,
        )
        result = _format_politician_track_record(politician)
        assert "60% win rate" in result
        assert f"over {MIN_TRACKED_TRADES_FOR_HISTORY} tracked trades" in result

    def test_above_threshold_returns_track_record(self):
        politician = PoliticianRecord(
            name="Nancy Pelosi",
            total_trades_tracked=20,
            profitable_trades=15,
            win_rate=0.75,
        )
        result = _format_politician_track_record(politician)
        assert "75% win rate" in result
        assert "over 20 tracked trades" in result

    def test_non_round_fraction_renders_as_percent(self):
        """CH-022 Amendment 1 regression: win_rate is a fraction [0,1], not 0-100.

        Locks the convention that the formatter performs the *100 conversion.
        Before A1, win_rate=0.516 rendered as '1% win rate'.
        """
        politician = PoliticianRecord(
            name="Tim Moore",
            total_trades_tracked=10,
            profitable_trades=8,
            win_rate=0.8,
        )
        result = _format_politician_track_record(politician)
        assert "80% win rate" in result
        assert "over 10 tracked trades" in result

        fractional = PoliticianRecord(
            name="Salazar",
            total_trades_tracked=29,
            profitable_trades=15,
            win_rate=15 / 29,
        )
        assert "52% win rate" in _format_politician_track_record(fractional)


class TestV2PromptIntegration:
    """CH-007: end-to-end v2 template renders the neutral-prior phrase."""

    @staticmethod
    def _track_record_line(prompt: str) -> str:
        """Extract the 'Politician track record:' line from the rendered prompt."""
        for line in prompt.splitlines():
            if line.startswith("- **Politician track record:**"):
                return line
        raise AssertionError("Track record line not found in prompt")

    def test_v2_renders_neutral_prior_for_untracked(self, summary):
        # Politician on the fixture has 10 trades — replace with an untracked one
        summary.politician = PoliticianRecord(
            name="Backbench Rep",
            total_trades_tracked=1,
            profitable_trades=0,
            win_rate=0.0,
        )
        config = ClaudeConfig(decision_prompt_version="v2")
        prompt = build_prompt(summary, [], config)
        line = self._track_record_line(prompt)
        assert "not yet tracked in our system" in line
        assert "neutral prior" in line
        # The v1 numeric framing must NOT appear for untracked politicians
        assert "win rate" not in line

    def test_v2_renders_track_record_for_tracked(self, summary):
        # Fixture politician already has 10 trades (above threshold)
        config = ClaudeConfig(decision_prompt_version="v2")
        prompt = build_prompt(summary, [], config)
        line = self._track_record_line(prompt)
        assert "70% win rate" in line
        assert "over 10 tracked trades" in line
        assert "not yet tracked" not in line

    def test_v1_still_loadable(self, summary):
        """D1 versioning contract: v1 template remains usable after v2 ships."""
        config = ClaudeConfig(decision_prompt_version="v1")
        prompt = build_prompt(summary, [], config)
        # v1 uses the legacy numeric phrasing
        assert "70% win rate" in prompt
        assert "10 tracked trades" in prompt


class TestFormatHistoricalContext:
    def test_empty_history(self):
        assert _format_historical_context([]) == "No prior trade history for this signal."

    def test_formats_entries(self):
        history = [
            PastTradeContext(
                ticker="AAPL",
                politician_name="Test Person",
                action="BUY",
                confidence=0.8,
                entry_price=100.0,
                realized_pnl=200.0,
                reasoning="Good setup",
            )
        ]
        result = _format_historical_context(history)
        assert "AAPL" in result
        assert "+200.00" in result
        assert "Good setup" in result

    def test_open_position_no_pnl(self):
        history = [
            PastTradeContext(
                ticker="MSFT",
                politician_name="Test",
                action="BUY",
                confidence=0.7,
                entry_price=300.0,
            )
        ]
        result = _format_historical_context(history)
        assert "open" in result


# ---------------------------------------------------------------------------
# Response parsing tests (S4.2)
# ---------------------------------------------------------------------------


class TestParseClaudeResponse:
    def test_valid_json(self):
        raw = _make_valid_response_json()
        decision = _parse_claude_response(raw)
        assert decision is not None
        assert decision.action == TradeAction.BUY
        assert decision.confidence == 0.85

    def test_json_with_markdown_fences(self):
        raw = "```json\n" + _make_valid_response_json() + "\n```"
        decision = _parse_claude_response(raw)
        assert decision is not None
        assert decision.action == TradeAction.BUY

    def test_json_with_plain_fences(self):
        raw = "```\n" + _make_valid_response_json() + "\n```"
        decision = _parse_claude_response(raw)
        assert decision is not None

    def test_invalid_json_returns_none(self):
        assert _parse_claude_response("not json at all") is None

    def test_missing_required_field_returns_none(self):
        raw = json.dumps({"action": "BUY", "confidence": 0.5})
        assert _parse_claude_response(raw) is None

    def test_confidence_out_of_range_returns_none(self):
        raw = _make_valid_response_json(confidence=1.5)
        assert _parse_claude_response(raw) is None

    def test_invalid_action_returns_none(self):
        raw = _make_valid_response_json(action="SELL")
        assert _parse_claude_response(raw) is None

    def test_skip_action_parses(self):
        raw = _make_valid_response_json(action="SKIP", confidence=0.3)
        decision = _parse_claude_response(raw)
        assert decision is not None
        assert decision.action == TradeAction.SKIP

    def test_watch_action_parses(self):
        raw = _make_valid_response_json(action="WATCH", confidence=0.5)
        decision = _parse_claude_response(raw)
        assert decision is not None
        assert decision.action == TradeAction.WATCH


# ---------------------------------------------------------------------------
# API call tests (S4.3)
# ---------------------------------------------------------------------------


def _mock_anthropic_response(text, input_tokens=100, output_tokens=50):
    """Create a mock Anthropic API response."""
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text=text)]
    mock_response.usage = MagicMock(input_tokens=input_tokens, output_tokens=output_tokens)
    return mock_response


class TestCallClaude:
    @patch("ai.claude_engine._get_client")
    def test_successful_call(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.messages.create.return_value = _mock_anthropic_response(
            _make_valid_response_json()
        )

        decision, metadata = call_claude("test prompt", config)
        assert decision is not None
        assert decision.action == TradeAction.BUY
        assert metadata["tokens_in"] == 100
        assert metadata["tokens_out"] == 50
        assert metadata["latency_ms"] >= 0

    @patch("ai.claude_engine._get_client")
    def test_retries_on_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        # Fail twice, succeed on third
        mock_client.messages.create.side_effect = [
            anthropic.APIConnectionError(request=MagicMock()),
            anthropic.APIConnectionError(request=MagicMock()),
            _mock_anthropic_response(_make_valid_response_json()),
        ]

        decision, metadata = call_claude("test prompt", config)
        assert decision is not None
        assert mock_client.messages.create.call_count == 3

    @patch("ai.claude_engine._get_client")
    def test_all_retries_fail_returns_none(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.messages.create.side_effect = anthropic.APIConnectionError(
            request=MagicMock()
        )

        decision, metadata = call_claude("test prompt", config)
        assert decision is None
        assert mock_client.messages.create.call_count == 3

    @patch("ai.claude_engine._get_client")
    def test_timeout_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.messages.create.side_effect = anthropic.APITimeoutError(
            request=MagicMock()
        )

        decision, metadata = call_claude("test prompt", config)
        assert decision is None

    @patch("ai.claude_engine._get_client")
    def test_unparseable_response_returns_none(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.messages.create.return_value = _mock_anthropic_response(
            "I'm not sure what to recommend here."
        )

        decision, metadata = call_claude("test prompt", config)
        assert decision is None
        assert metadata["response_raw"] == "I'm not sure what to recommend here."


# ---------------------------------------------------------------------------
# Evaluate signal integration tests (S4.1-S4.3 combined)
# ---------------------------------------------------------------------------


class TestEvaluateSignal:
    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_logs_to_db(self, mock_history, mock_call, tmp_db, summary, config):
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.85,
            reasoning="Strong setup",
            risk_notes="Monitor RSI",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata(
            response_raw='{"action":"BUY"}', model="test-model",
            tokens_in=100, tokens_out=50, latency_ms=500,
        ))

        summary.signal.signal_id = insert_signal()

        result = evaluate_signal(summary, config)
        assert result is not None

        # Verify claude_logs entry
        import data.database as db
        with db.get_db() as conn:
            row = conn.execute("SELECT * FROM claude_logs").fetchone()
            assert row is not None
            assert row["action"] == "BUY"
            assert row["confidence"] == 0.85

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_skip_below_threshold(self, mock_history, mock_call, tmp_db, summary, config):
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.5,  # Below 0.7 threshold
            reasoning="Weak signal",
            risk_notes="Low confidence",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata())

        summary.signal.signal_id = insert_signal()

        result = evaluate_signal(summary, config)
        assert result is None

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_skip_action_returns_none(self, mock_history, mock_call, tmp_db, summary, config):
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.SKIP,
            confidence=0.9,
            reasoning="Bad setup",
            risk_notes="Avoid",
            suggested_stop_pct=15.0,
        )
        mock_call.return_value = (decision, make_call_metadata())

        summary.signal.signal_id = insert_signal()

        result = evaluate_signal(summary, config)
        assert result is None

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_buy_above_threshold_returns_decision(self, mock_history, mock_call,
                                                   tmp_db, summary, config):
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        decision = ClaudeDecision(
            action=TradeAction.BUY,
            confidence=0.85,
            reasoning="Strong signal",
            risk_notes="Watch RSI",
            suggested_stop_pct=18.0,
        )
        mock_call.return_value = (decision, make_call_metadata())

        summary.signal.signal_id = insert_signal()

        result = evaluate_signal(summary, config)
        assert result is not None
        assert result.decision.action == TradeAction.BUY
        assert result.decision.confidence == 0.85
        assert result.decision.suggested_stop_pct == 18.0
        # Critical Rule 3: the claude_logs row id must come back with the
        # decision so the caller can persist trades.claude_log_id.
        assert result.claude_log_id is not None

    @patch("ai.claude_engine.call_claude")
    @patch("ai.claude_engine.fetch_historical_context")
    def test_claude_failure_returns_none(self, mock_history, mock_call,
                                         tmp_db, summary, config):
        from tests.conftest import insert_signal, make_call_metadata

        mock_history.return_value = []
        mock_call.return_value = (None, make_call_metadata(response_raw=None))

        summary.signal.signal_id = insert_signal()

        result = evaluate_signal(summary, config)
        assert result is None

    def test_no_signal_id_returns_none(self, summary, config):
        summary.signal.signal_id = None
        result = evaluate_signal(summary, config)
        assert result is None
