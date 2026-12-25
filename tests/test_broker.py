"""Tests for execution/broker.py — Alpaca order placement (S6.1, S6.2)."""

from unittest.mock import MagicMock, patch

import pytest

from core.config import ExecutionConfig
from core.models import OrderResult
from execution.broker import (
    execute_trade,
    get_account_equity,
    place_market_buy,
    place_trailing_stop,
    reset_client,
)


@pytest.fixture(autouse=True)
def clear_client():
    """Reset the cached trading client before each test."""
    reset_client()
    yield
    reset_client()


def _make_order(
    order_id="order-123",
    status_value="filled",
    filled_avg_price="150.25",
    filled_qty="100",
    filled_at=None,
):
    """Create a mock Alpaca order object."""
    from alpaca.trading.enums import OrderStatus

    order = MagicMock()
    order.id = order_id
    order.status = OrderStatus(status_value)
    order.filled_avg_price = filled_avg_price
    order.filled_qty = filled_qty
    order.filled_at = filled_at
    return order


@pytest.fixture
def config():
    return ExecutionConfig(default_time_in_force="day", stop_time_in_force="gtc")


class TestPlaceMarketBuy:
    @patch("execution.broker._get_trading_client")
    def test_successful_buy_returns_fill_info(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        submitted = _make_order(status_value="new")
        filled = _make_order()
        mock_client.submit_order.return_value = submitted
        mock_client.get_order_by_id.return_value = filled

        result = place_market_buy("AAPL", 100, config)
        assert result.success is True
        assert result.fill_price == 150.25
        assert result.filled_qty == 100

    @patch("execution.broker._get_trading_client")
    def test_submit_failure_returns_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.side_effect = Exception("API down")

        result = place_market_buy("AAPL", 100, config)
        assert result.success is False
        assert "API down" in result.error

    @patch("execution.broker._get_trading_client")
    def test_rejected_order_returns_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        submitted = _make_order(status_value="new")
        rejected = _make_order(status_value="rejected", filled_qty="0")
        mock_client.submit_order.return_value = submitted
        mock_client.get_order_by_id.return_value = rejected

        result = place_market_buy("AAPL", 100, config)
        assert result.success is False
        assert "rejected" in result.error.lower()

    @patch("execution.broker._FILL_POLL_TIMEOUT", 0.1)
    @patch("execution.broker._FILL_POLL_INTERVAL", 0.05)
    @patch("execution.broker._get_trading_client")
    def test_fill_timeout_returns_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        submitted = _make_order(status_value="new")
        pending = _make_order(status_value="new")
        mock_client.submit_order.return_value = submitted
        mock_client.get_order_by_id.return_value = pending

        result = place_market_buy("AAPL", 100, config)
        assert result.success is False
        assert "timeout" in result.error.lower()

    @patch("execution.broker._FILL_POLL_TIMEOUT", 0.01)
    @patch("execution.broker._get_trading_client")
    def test_timeout_is_flagged_indeterminate_not_failed(self, mock_get_client, config):
        """A timeout means unknown, not failed — the order is still live.

        Writing 'failed' here is what produced the IBP incident: the order
        filled after the poll window, the DB said it had not, and the position
        held with no stop for 18 days (Critical Rule 5).
        """
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.return_value = _make_order(status_value="new")
        mock_client.get_order_by_id.return_value = _make_order(status_value="new")

        result = place_market_buy("AAPL", 100, config)

        assert result.timed_out is True
        # The id must survive so the reconciler can resolve the order later.
        assert result.order_id is not None

    @patch("execution.broker._FILL_POLL_TIMEOUT", 0.01)
    @patch("execution.broker._get_trading_client")
    def test_rejection_is_not_flagged_as_timeout(self, mock_get_client, config):
        """A definite broker rejection stays definite."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.return_value = _make_order(status_value="new")
        mock_client.get_order_by_id.return_value = _make_order(
            status_value="rejected", filled_qty="0",
        )

        result = place_market_buy("AAPL", 100, config)

        assert result.success is False
        assert result.timed_out is False

    @patch("execution.broker._FILL_POLL_TIMEOUT", 0.01)
    @patch("execution.broker._get_trading_client")
    def test_partial_fill_then_cancel_is_treated_as_a_fill(
        self, mock_get_client, config,
    ):
        """A `day` order can partially fill and cancel at the close.

        Reporting that as failure would leave real shares held with no stop —
        the IBP shape. The caller must get success=True so a stop is placed
        for the quantity that actually filled.
        """
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.return_value = _make_order(status_value="new")
        mock_client.get_order_by_id.return_value = _make_order(
            status_value="canceled", filled_qty="30", filled_avg_price="230.13",
        )

        result = place_market_buy("IBP", 65, config)

        assert result.success is True
        assert result.filled_qty == 30
        assert result.fill_price == 230.13

    @patch("execution.broker._get_trading_client")
    def test_execute_trade_stops_the_partially_filled_quantity(
        self, mock_get_client, config,
    ):
        """The stop must cover what filled, not what was requested."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.side_effect = [
            _make_order(status_value="new"),      # the buy
            _make_order(order_id="stop-1"),       # the trailing stop
        ]
        mock_client.get_order_by_id.return_value = _make_order(
            status_value="canceled", filled_qty="30",
        )

        buy_result, stop_result = execute_trade("IBP", 65, 16.0, config)

        assert buy_result.success is True
        assert stop_result.success is True
        stop_request = mock_client.submit_order.call_args_list[1][0][0]
        assert stop_request.qty == 30

    @patch("execution.broker._get_trading_client")
    def test_order_id_persisted_before_fill_poll(self, mock_get_client, config):
        """The id must be durable before we start waiting, not after.

        If it is only persisted on success, a timeout or a crash mid-wait
        leaves a live order with no link back to its trade row.
        """
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.return_value = _make_order(order_id="buy-123")

        seen = []

        def record(order_id):
            # get_order_by_id must not have been called yet — proving the
            # callback fires before polling begins.
            seen.append((order_id, mock_client.get_order_by_id.call_count))

        mock_client.get_order_by_id.return_value = _make_order(
            order_id="buy-123", status_value="filled",
        )
        place_market_buy("AAPL", 100, config, on_submitted=record)

        assert seen == [("buy-123", 0)]

    @patch("execution.broker._get_trading_client")
    def test_bookkeeping_failure_does_not_abandon_a_live_order(
        self, mock_get_client, config,
    ):
        """If persisting the id raises, still resolve the order we submitted."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.return_value = _make_order(order_id="buy-123")
        mock_client.get_order_by_id.return_value = _make_order(
            order_id="buy-123", status_value="filled",
        )

        def boom(order_id):
            raise RuntimeError("db locked")

        result = place_market_buy("AAPL", 100, config, on_submitted=boom)

        assert result.success is True


class TestPlaceTrailingStop:
    @patch("execution.broker._get_trading_client")
    def test_successful_stop_returns_order_id(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        order = _make_order(order_id="stop-456")
        mock_client.submit_order.return_value = order

        result = place_trailing_stop("AAPL", 100, 15.0, config)
        assert result.success is True
        assert result.order_id == "stop-456"

    @patch("execution.broker._get_trading_client")
    def test_failure_returns_error(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.side_effect = Exception("Insufficient qty")

        result = place_trailing_stop("AAPL", 100, 15.0, config)
        assert result.success is False
        assert "Insufficient qty" in result.error


class TestExecuteTrade:
    @patch("execution.broker._get_trading_client")
    def test_buy_and_stop_both_succeed(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        buy_submitted = _make_order(order_id="buy-1", status_value="new")
        buy_filled = _make_order(order_id="buy-1")
        stop_placed = _make_order(order_id="stop-1")

        mock_client.submit_order.side_effect = [buy_submitted, stop_placed]
        mock_client.get_order_by_id.return_value = buy_filled

        buy_result, stop_result = execute_trade("AAPL", 100, 15.0, config)
        assert buy_result.success is True
        assert stop_result is not None
        assert stop_result.success is True

    @patch("execution.broker._get_trading_client")
    def test_buy_fails_no_stop_placed(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.submit_order.side_effect = Exception("Market closed")

        buy_result, stop_result = execute_trade("AAPL", 100, 15.0, config)
        assert buy_result.success is False
        assert stop_result is None

    @patch("execution.broker._get_trading_client")
    def test_buy_succeeds_stop_fails(self, mock_get_client, config):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        buy_submitted = _make_order(order_id="buy-1", status_value="new")
        buy_filled = _make_order(order_id="buy-1")

        call_count = 0

        def submit_side_effect(request):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return buy_submitted
            raise Exception("Stop order rejected")

        mock_client.submit_order.side_effect = submit_side_effect
        mock_client.get_order_by_id.return_value = buy_filled

        buy_result, stop_result = execute_trade("AAPL", 100, 15.0, config)
        assert buy_result.success is True
        assert stop_result is not None
        assert stop_result.success is False


class TestGetAccountEquity:
    @patch("execution.broker._get_trading_client")
    def test_successful_fetch_returns_equity(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_account = MagicMock()
        mock_account.equity = "12345.67"
        mock_client.get_account.return_value = mock_account

        assert get_account_equity() == 12345.67

    @patch("execution.broker._get_trading_client")
    def test_api_failure_raises(self, mock_get_client):
        """Contract: Alpaca outages must propagate, not be swallowed as 0.0.
        A swallowed 0.0 silently triggers 100% drawdown → persistent halt."""
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_account.side_effect = Exception("Alpaca 503")

        with pytest.raises(Exception, match="Alpaca 503"):
            get_account_equity()
