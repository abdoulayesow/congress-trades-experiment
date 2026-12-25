"""Tests for monitoring/notify.py — out-of-band operator alerts.

The channel exists because the IBP incident sat unresolved for 18 days: the
dashboard is pull-only, so nothing reached the operator unless they went
looking. Its two hard requirements are (a) never raise into a trading cycle
and (b) never spam, because a muted channel is worth nothing.
"""

from unittest.mock import MagicMock, patch

import pytest

from monitoring.notify import (
    CHAT_ID_ENV,
    TOKEN_ENV,
    alert_stop_unhealthy,
    alert_unprotected,
    send_alert,
)


@pytest.fixture
def configured(monkeypatch):
    monkeypatch.setenv(TOKEN_ENV, "test-token")
    monkeypatch.setenv(CHAT_ID_ENV, "12345")


class TestSendAlert:
    @patch("monitoring.notify.requests.post")
    def test_sends_when_configured(self, mock_post, configured, tmp_db):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        assert send_alert("hello", key="test") is True

        url, = mock_post.call_args[0]
        assert url == "https://api.telegram.org/bottest-token/sendMessage"
        assert mock_post.call_args.kwargs["json"]["chat_id"] == "12345"
        assert mock_post.call_args.kwargs["json"]["text"] == "hello"

    @patch("monitoring.notify.requests.post")
    def test_noop_without_credentials(self, mock_post, monkeypatch, tmp_db):
        monkeypatch.delenv(TOKEN_ENV, raising=False)
        monkeypatch.delenv(CHAT_ID_ENV, raising=False)

        assert send_alert("hello", key="test") is False
        mock_post.assert_not_called()

    @patch("monitoring.notify.requests.post")
    def test_delivery_failure_never_raises(self, mock_post, configured, tmp_db):
        """A broken alert channel must not take down a trading cycle."""
        mock_post.side_effect = Exception("network down")

        assert send_alert("hello", key="test") is False

    @patch("monitoring.notify.requests.post")
    def test_http_error_never_raises(self, mock_post, configured, tmp_db):
        response = MagicMock()
        response.raise_for_status.side_effect = Exception("401 Unauthorized")
        mock_post.return_value = response

        assert send_alert("hello", key="test") is False

    @patch("monitoring.notify.requests.post")
    def test_uses_a_timeout(self, mock_post, configured, tmp_db):
        """No network call may block a cycle indefinitely."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        send_alert("hello", key="test")

        assert mock_post.call_args.kwargs["timeout"] == 5.0


class TestThrottling:
    @patch("monitoring.notify.requests.post")
    def test_repeat_condition_is_throttled(self, mock_post, configured, tmp_db):
        """A condition persisting across cycles alerts once, not every scan."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        assert send_alert("first", key="unprotected:IBP") is True
        assert send_alert("second", key="unprotected:IBP") is False
        assert mock_post.call_count == 1

    @patch("monitoring.notify.requests.post")
    def test_distinct_conditions_throttle_independently(
        self, mock_post, configured, tmp_db,
    ):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        assert send_alert("a", key="unprotected:IBP") is True
        assert send_alert("b", key="unprotected:NVDA") is True
        assert mock_post.call_count == 2

    @patch("monitoring.notify.requests.post")
    def test_failed_send_is_not_throttled(self, mock_post, configured, tmp_db):
        """A failed delivery must be retried, not silently suppressed."""
        mock_post.side_effect = Exception("network down")
        assert send_alert("first", key="unprotected:IBP") is False

        mock_post.side_effect = None
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())
        assert send_alert("retry", key="unprotected:IBP") is True

    @patch("monitoring.notify.requests.post")
    def test_zero_throttle_always_sends(self, mock_post, configured, tmp_db):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        send_alert("a", key="k", throttle_hours=0)
        send_alert("b", key="k", throttle_hours=0)

        assert mock_post.call_count == 2


class TestAlertUnprotected:
    @patch("monitoring.notify.requests.post")
    def test_message_names_ticker_and_uncovered_quantity(
        self, mock_post, configured, tmp_db,
    ):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_unprotected([{
            "ticker": "IBP",
            "position_qty": 65,
            "covered_qty": 0,
            "uncovered_qty": 65,
            "market_value": 14491.10,
        }])

        text = mock_post.call_args.kwargs["json"]["text"]
        assert "IBP" in text
        assert "65" in text
        assert "14,491.10" in text

    @patch("monitoring.notify.requests.post")
    def test_alerts_each_ticker_separately(self, mock_post, configured, tmp_db):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_unprotected([
            {"ticker": "IBP", "position_qty": 65, "covered_qty": 0,
             "uncovered_qty": 65, "market_value": 14491.10},
            {"ticker": "NVDA", "position_qty": 71, "covered_qty": 0,
             "uncovered_qty": 71, "market_value": 14253.25},
        ])

        assert mock_post.call_count == 2

    @patch("monitoring.notify.requests.post")
    def test_empty_list_sends_nothing(self, mock_post, configured, tmp_db):
        alert_unprotected([])

        mock_post.assert_not_called()


class TestAlertStopUnhealthy:
    """CH-050 — this alert exists because five rounds of review put every
    blocking finding in the *advice*, not the facts. These tests pin the
    absence of advice as hard as the presence of facts.
    """

    _DEAD = {
        "ticker": "NVDA",
        "trade_id": 7,
        "stop_order_id": "00000000-0000-4000-8000-000000000001",
        "broker_status": "expired",
        "outcome": "not_protecting",
        "stop_price": 206.8645,
        "hwm": 243.37,
        "expires_at": None,
        "days_left": None,
    }

    def _text(self, mock_post):
        return mock_post.call_args.kwargs["json"]["text"]

    @patch("monitoring.notify.requests.post")
    def test_it_states_what_the_broker_said(self, mock_post, configured, tmp_db):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        assert alert_stop_unhealthy(self._DEAD) == "sent"

        text = self._text(mock_post)
        assert "NVDA" in text
        assert "trade_id=7" in text
        assert self._DEAD["stop_order_id"] in text, "the operator cannot paste a truncation"
        assert "expired" in text
        assert "206.86" in text
        assert "243.37" in text

    @patch("monitoring.notify.requests.post")
    def test_it_carries_no_advice_at_all(self, mock_post, configured, tmp_db):
        """No computed replacement level, no share count, no instruction.

        The expiring alert's instruction was broker-impossible, its advice
        stated the position was unprotected when it was protected, and its
        share arithmetic could print a negative count (CH-050 §3). Facts do
        not have those defects, and this is what keeps them out.
        """
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_stop_unhealthy(self._DEAD)
        text = self._text(mock_post).lower()

        for forbidden in (
            "place_trailing_stop",
            "update_trade_stop",
            "replace it",
            "share",
            "at or above",
            "gives back",
            "unprotected while you wait",
            "free",
            "step 1",
            "$0.85",
        ):
            assert forbidden not in text, f"advice leaked into the push: {forbidden!r}"

    def test_the_alert_computes_nothing(self):
        """`$206.86` legitimately appears above — the broker had ratcheted the
        stop to exactly that. What must not exist is the *computation* of a
        level, which is what `(1 - pct) x hwm` was. So assert the absence
        structurally: this function does no arithmetic, and the record it is
        handed carries no percentage to do arithmetic with.
        """
        import ast
        import inspect

        from execution.position_tracker import _classify_stop_health

        tree = ast.parse(inspect.getsource(alert_stop_unhealthy).lstrip())
        arithmetic = [
            type(n.op).__name__
            for n in ast.walk(tree)
            if isinstance(n, ast.BinOp)
            and isinstance(n.op, (ast.Mult, ast.Sub, ast.Div, ast.Pow))
        ]
        assert arithmetic == [], f"the alert computes: {arithmetic}"

        emitted = _classify_stop_health(
            type("O", (), {"status": None, "stop_price": "1", "hwm": "2",
                           "expires_at": None})(),
            {"ticker": "NVDA", "id": 7, "alpaca_stop_order_id": "x"},
        )
        assert "trailing_stop_pct" not in emitted, (
            "the record carries the percentage a replacement level needs"
        )

    @patch("monitoring.notify.requests.post")
    def test_an_absent_broker_price_is_stated_as_absent_not_guessed(
        self, mock_post, configured, tmp_db
    ):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_stop_unhealthy({**self._DEAD, "stop_price": None, "hwm": None})
        text = self._text(mock_post)

        assert "not stated by the broker" in text
        assert "$0.00" not in text
        assert "None" not in text

    @patch("monitoring.notify.requests.post")
    def test_an_expiry_is_rendered_in_market_time_with_a_countdown(
        self, mock_post, configured, tmp_db
    ):
        """The expiry is a 16:00 ET session close; raw UTC misreads by hours."""
        from datetime import datetime, timezone

        mock_post.return_value = MagicMock(raise_for_status=MagicMock())
        expiry = datetime(2027, 1, 22, 21, 0, tzinfo=timezone.utc)

        alert_stop_unhealthy({
            **self._DEAD,
            "outcome": "expiring",
            "broker_status": "new",
            "expires_at": expiry,
            "days_left": 9.2674,
        })
        text = self._text(mock_post)

        assert "2027-01-22 16:00 ET" in text
        assert "9.3 days" in text
        assert "EXPIRES SOON" in text

    @patch("monitoring.notify.requests.post")
    def test_an_unknown_lifetime_says_so(self, mock_post, configured, tmp_db):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_stop_unhealthy({**self._DEAD, "outcome": "expiry_unknown",
                              "broker_status": "new"})

        assert "did not state a lifetime" in self._text(mock_post)

    @patch("monitoring.notify.requests.post")
    def test_the_throttle_is_twelve_hours_not_the_drifting_default(
        self, mock_post, configured, tmp_db
    ):
        """A 24h window timed from the last send drifts until it skips a day:
        2 pushes across 6 naked cycles in the October incident."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        with patch("monitoring.notify._is_throttled", return_value=False) as throttled:
            alert_stop_unhealthy(self._DEAD)

        assert throttled.call_args[0][1] == 12.0

    @patch("monitoring.notify.requests.post")
    def test_each_outcome_throttles_separately_from_the_others(
        self, mock_post, configured, tmp_db
    ):
        """An expiring stop that then dies must not be silenced by its own
        earlier warning."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())
        keys = []

        with patch("monitoring.notify._is_throttled",
                   side_effect=lambda key, hours: keys.append(key) or False):
            alert_stop_unhealthy(self._DEAD)
            alert_stop_unhealthy({**self._DEAD, "outcome": "expiring",
                                  "days_left": 9.0})

        assert len(set(keys)) == 2, keys
        assert all("00000000-0000-4000-8000-000000000001" in k and "7" in k for k in keys)


class TestAlertStopUnhealthyTellsTheTruthAboutCoverage:
    """Review blocked the previous design for a message that told the operator
    they were unprotected while they were protected. These keep the new one
    from doing the same thing in its headline."""

    _RECORD = {
        "ticker": "NVDA",
        "trade_id": 7,
        "stop_order_id": "00000000-0000-4000-8000-000000000001",
        "broker_status": "expired",
        "outcome": "not_protecting",
        "stop_price": 206.8645,
        "hwm": 243.37,
        "expires_at": None,
        "days_left": None,
    }

    @pytest.mark.parametrize("outcome", ["not_protecting", "expiring",
                                         "expiry_overdue", "expiry_unknown"])
    @patch("monitoring.notify.requests.post")
    def test_no_outcome_claims_the_position_is_unprotected(
        self, mock_post, outcome, configured, tmp_db
    ):
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_stop_unhealthy({**self._RECORD, "outcome": outcome, "days_left": 3.0,
                              "expires_at": None})
        text = mock_post.call_args.kwargs["json"]["text"].lower()

        assert "unprotected" not in text, text
        assert "no stop" not in text
        assert "recorded stop" in text, "the headline must name the record"

    @patch("monitoring.notify.requests.post")
    def test_it_says_the_notice_repeats_while_the_record_is_stale(
        self, mock_post, configured, tmp_db
    ):
        """Nothing in this codebase updates a non-null alpaca_stop_order_id, so
        after a hand repair this alert recurs until the row is corrected. The
        operator is told that rather than left to wonder."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        alert_stop_unhealthy(self._RECORD)

        assert "keep repeating" in mock_post.call_args.kwargs["json"]["text"]

    @patch("monitoring.notify.requests.post")
    def test_a_throttled_push_is_not_reported_as_undelivered(
        self, mock_post, configured, tmp_db
    ):
        """Two cycles a market day against a 12h throttle: collapsing these
        would make half of all durable rows claim the operator was not
        reached."""
        mock_post.return_value = MagicMock(raise_for_status=MagicMock())

        first = alert_stop_unhealthy(self._RECORD)
        second = alert_stop_unhealthy(self._RECORD)

        assert first == "sent"
        assert second == "throttled"
        assert mock_post.call_count == 1

    @patch("monitoring.notify.requests.post")
    def test_an_undeliverable_push_says_undelivered(self, mock_post, monkeypatch, tmp_db):
        monkeypatch.delenv(TOKEN_ENV, raising=False)
        monkeypatch.delenv(CHAT_ID_ENV, raising=False)

        assert alert_stop_unhealthy(self._RECORD) == "undelivered"
        assert mock_post.call_count == 0


class TestAlertUnprotectedThrottle:
    """The loudest alert in the system was on the drifting 24h default — the
    one that actually fired through the October incident, and the one that
    went silent on the final naked day."""

    def test_the_loudest_alert_no_longer_drifts(self, tmp_db):
        with patch("monitoring.notify.send_alert") as send:
            alert_unprotected([{
                "ticker": "NVDA", "position_qty": 71, "covered_qty": 0,
                "uncovered_qty": 71, "market_value": 15129.39,
            }])

        assert send.call_args.kwargs["throttle_hours"] == 12.0
