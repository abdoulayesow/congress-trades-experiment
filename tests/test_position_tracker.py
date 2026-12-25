"""Tests for execution/position_tracker.py — position sync, reconciliation, stop detection (S6.3, S6.4, CH-019)."""

import os
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from alpaca.trading.enums import OrderSide, OrderType

from core.models import TradeStatus
from execution.position_tracker import (
    CANCEL_ORPHANS_ENV,
    ORPHAN_AGE_THRESHOLD_MINUTES,
    STOP_EXPIRY_WARNING_DAYS,
    _classify_stop_health,
    check_stop_orders,
    detect_orphan_stops,
    detect_unprotected_positions,
    process_closed_positions,
    reconcile_positions,
    reconcile_unconfirmed_orders,
    retry_missing_stops,
    sync_positions_from_alpaca,
)
from tests.conftest import insert_signal
from data.database import (
    create_trade,
    update_trade_fill,
    update_trade_stop,
    get_trade_by_id,
)


def _make_alpaca_position(symbol="AAPL", qty="100", market_value="15000.00",
                          avg_entry_price="150.00", current_price="150.00",
                          unrealized_pl="0.00"):
    pos = MagicMock()
    pos.symbol = symbol
    pos.qty = qty
    pos.market_value = market_value
    pos.avg_entry_price = avg_entry_price
    pos.current_price = current_price
    pos.unrealized_pl = unrealized_pl
    return pos


def _make_alpaca_order(order_id="stop-123", status_value="filled",
                       filled_avg_price="130.00", filled_at=None):
    from alpaca.trading.enums import OrderStatus

    order = MagicMock()
    order.id = order_id
    order.status = OrderStatus(status_value)
    order.filled_avg_price = filled_avg_price
    order.filled_at = filled_at
    return order


class TestSyncPositions:
    @patch("execution.position_tracker._get_trading_client")
    def test_returns_position_snapshots(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_all_positions.return_value = [
            _make_alpaca_position("AAPL", "100", "15025.00", "150.00", "150.25", "25.00"),
            _make_alpaca_position("MSFT", "50", "20000.00", "400.00", "400.00", "0.00"),
        ]

        snapshots = sync_positions_from_alpaca()
        assert len(snapshots) == 2
        assert snapshots[0].ticker == "AAPL"
        assert snapshots[0].qty == 100
        assert snapshots[1].ticker == "MSFT"

    @patch("execution.position_tracker._get_trading_client")
    def test_returns_empty_on_api_failure(self, mock_get_client):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_all_positions.side_effect = Exception("Connection refused")

        snapshots = sync_positions_from_alpaca()
        assert snapshots == []


class TestReconcilePositions:
    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_no_discrepancies_when_matched(self, mock_sync, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "o1", "2026-04-14 09:30:00")
        update_trade_stop(t1, "stop-1")

        from core.models import PositionSnapshot
        mock_sync.return_value = [
            PositionSnapshot(ticker="AAPL", qty=100, market_value=15000.0,
                             entry_price=150.0, current_price=150.0, unrealized_pnl=0.0)
        ]

        discrepancies = reconcile_positions()
        assert discrepancies == []

    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_detects_db_only_trade(self, mock_sync, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "o1", "2026-04-14 09:30:00")

        mock_sync.return_value = []

        discrepancies = reconcile_positions()
        assert len(discrepancies) == 1
        assert "AAPL" in discrepancies[0]
        assert "not in Alpaca" in discrepancies[0]

    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_detects_alpaca_only_position(self, mock_sync, tmp_db):
        from core.models import PositionSnapshot
        mock_sync.return_value = [
            PositionSnapshot(ticker="TSLA", qty=25, market_value=5000.0,
                             entry_price=200.0, current_price=200.0, unrealized_pnl=0.0)
        ]

        discrepancies = reconcile_positions()
        assert len(discrepancies) == 1
        assert "TSLA" in discrepancies[0]
        assert "not in DB" in discrepancies[0]

    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_detects_quantity_mismatch(self, mock_sync, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "o1", "2026-04-14 09:30:00")

        from core.models import PositionSnapshot
        mock_sync.return_value = [
            PositionSnapshot(ticker="AAPL", qty=75, market_value=11250.0,
                             entry_price=150.0, current_price=150.0, unrealized_pnl=0.0)
        ]

        discrepancies = reconcile_positions()
        assert len(discrepancies) == 1
        assert "mismatch" in discrepancies[0].lower()


class TestReconcilePositionsDuplicateTickers:
    """CH-019: aggregate DB quantities per ticker before comparing with Alpaca.

    Pre-CH-019 bug: per-row iteration over db_trades compared each trade.quantity
    against alpaca_by_ticker[ticker].qty independently, so a 2-leg MRVL position
    (73 + 73 = 146) reported `Alpaca=146, DB=73` twice on every restart.
    """

    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_two_legs_aggregate_to_full_position(self, mock_sync, tmp_db):
        sig_id = insert_signal(ticker="MRVL")
        t1 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        t2 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        update_trade_fill(t1, 169.71, "buy-1", "2026-05-19 13:30:00")
        update_trade_fill(t2, 165.07, "buy-2", "2026-05-19 13:35:00")
        update_trade_stop(t1, "stop-leg1")
        update_trade_stop(t2, "stop-leg2")

        from core.models import PositionSnapshot
        mock_sync.return_value = [
            PositionSnapshot(ticker="MRVL", qty=146, market_value=29242.0,
                             entry_price=167.39, current_price=200.0, unrealized_pnl=4761.0)
        ]

        discrepancies = reconcile_positions()
        assert discrepancies == []

    @patch("execution.position_tracker.sync_positions_from_alpaca")
    def test_two_legs_mismatched_total_reports_once(self, mock_sync, tmp_db):
        sig_id = insert_signal(ticker="MRVL")
        t1 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        t2 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        update_trade_fill(t1, 169.71, "buy-1", "2026-05-19 13:30:00")
        update_trade_fill(t2, 165.07, "buy-2", "2026-05-19 13:35:00")

        from core.models import PositionSnapshot
        mock_sync.return_value = [
            PositionSnapshot(ticker="MRVL", qty=100, market_value=20000.0,
                             entry_price=167.39, current_price=200.0, unrealized_pnl=0.0)
        ]

        discrepancies = reconcile_positions()
        assert len(discrepancies) == 1
        assert "Alpaca=100, DB=146" in discrepancies[0]


def _make_alpaca_trailing_stop(order_id="stop-orphan-1", symbol="GME",
                               qty="10", submitted_minutes_ago=60,
                               side=OrderSide.SELL,
                               order_type=OrderType.TRAILING_STOP):
    order = MagicMock()
    order.id = order_id
    order.symbol = symbol
    order.qty = qty
    order.order_type = order_type
    order.side = side
    order.submitted_at = (
        datetime.now(timezone.utc) - timedelta(minutes=submitted_minutes_ago)
        if submitted_minutes_ago is not None
        else None
    )
    return order


@pytest.fixture(autouse=True)
def _clear_orphan_env(monkeypatch):
    monkeypatch.delenv(CANCEL_ORPHANS_ENV, raising=False)


class TestDetectOrphanStops:
    """CH-019: orphan-stop detection with age-gate + qty-aware classification."""

    @patch("execution.position_tracker._get_trading_client")
    def test_returns_empty_when_no_open_orders(self, mock_get_client, tmp_db):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = []

        assert detect_orphan_stops() == []

    @patch("execution.position_tracker._get_trading_client")
    def test_linked_stop_is_not_orphan(self, mock_get_client, tmp_db):
        sig_id = insert_signal(ticker="MRVL")
        t1 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        update_trade_fill(t1, 169.71, "buy-1", "2026-05-19 13:30:00")
        update_trade_stop(t1, "stop-known")

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(order_id="stop-known", symbol="MRVL", qty="73"),
        ]

        assert detect_orphan_stops() == []
        mock_client.cancel_order_by_id.assert_not_called()

    @patch("execution.position_tracker._get_trading_client")
    def test_recent_stop_below_age_threshold_is_not_orphan(self, mock_get_client, tmp_db):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(
                order_id="stop-fresh",
                symbol="GME",
                submitted_minutes_ago=ORPHAN_AGE_THRESHOLD_MINUTES - 5,
            ),
        ]

        assert detect_orphan_stops() == []
        mock_client.cancel_order_by_id.assert_not_called()

    @patch("execution.position_tracker._get_trading_client")
    def test_unlinked_stop_with_matching_open_position_is_not_orphan(self, mock_get_client, tmp_db):
        sig_id = insert_signal(ticker="MRVL")
        t1 = create_trade(sig_id, None, "MRVL", 73, 167.39, 10.28, 150.16)
        update_trade_fill(t1, 169.71, "buy-1", "2026-05-19 13:30:00")
        update_trade_stop(t1, "stop-DB-linked")

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(order_id="stop-unlinked-other", symbol="MRVL", qty="73"),
        ]

        assert detect_orphan_stops() == []
        mock_client.cancel_order_by_id.assert_not_called()

    @patch("execution.position_tracker._get_trading_client")
    def test_true_orphan_warns_only_by_default(self, mock_get_client, tmp_db):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(order_id="stop-stranded", symbol="GME", qty="10"),
        ]

        orphans = detect_orphan_stops()
        assert len(orphans) == 1
        assert orphans[0]["order_id"] == "stop-stranded"
        assert orphans[0]["cancelled"] is False
        mock_client.cancel_order_by_id.assert_not_called()

    @patch("execution.position_tracker._get_trading_client")
    def test_env_var_enables_cancellation(self, mock_get_client, tmp_db, monkeypatch):
        monkeypatch.setenv(CANCEL_ORPHANS_ENV, "1")
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(order_id="stop-stranded", symbol="GME", qty="10"),
        ]

        orphans = detect_orphan_stops()
        assert len(orphans) == 1
        assert orphans[0]["cancelled"] is True
        mock_client.cancel_order_by_id.assert_called_once_with("stop-stranded")

    @patch("execution.position_tracker._get_trading_client")
    def test_cancel_failure_does_not_block_loop(self, mock_get_client, tmp_db, monkeypatch):
        monkeypatch.setenv(CANCEL_ORPHANS_ENV, "1")
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.return_value = [
            _make_alpaca_trailing_stop(order_id="stop-A", symbol="GME", qty="10"),
            _make_alpaca_trailing_stop(order_id="stop-B", symbol="AMC", qty="5"),
        ]
        mock_client.cancel_order_by_id.side_effect = [
            Exception("Alpaca 500"),
            None,
        ]

        orphans = detect_orphan_stops()
        assert len(orphans) == 2
        cancelled_flags = {o["order_id"]: o["cancelled"] for o in orphans}
        assert cancelled_flags == {"stop-A": False, "stop-B": True}

    @patch("execution.position_tracker._get_trading_client")
    def test_non_trailing_stop_orders_ignored(self, mock_get_client, tmp_db):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        buy_order = _make_alpaca_trailing_stop(order_id="buy-1", symbol="GME", qty="10")
        buy_order.order_type = OrderType.MARKET
        buy_order.side = OrderSide.BUY
        mock_client.get_orders.return_value = [buy_order]

        assert detect_orphan_stops() == []

    @patch("execution.position_tracker._get_trading_client")
    def test_api_failure_returns_empty_safe(self, mock_get_client, tmp_db):
        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_orders.side_effect = Exception("Connection refused")

        assert detect_orphan_stops() == []


class TestCheckStopOrders:
    @patch("execution.position_tracker._get_trading_client")
    def test_detects_filled_stop(self, mock_get_client, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "buy-1", "2026-04-14 09:30:00")
        update_trade_stop(t1, "stop-abc")

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_order_by_id.return_value = _make_alpaca_order(
            "stop-abc", "filled", "130.00"
        )

        filled = check_stop_orders()
        assert len(filled) == 1
        assert filled[0]["trade_id"] == t1
        assert filled[0]["close_price"] == 130.0
        assert filled[0]["trade_row"] is not None

    @patch("execution.position_tracker._get_trading_client")
    def test_ignores_unfilled_stop(self, mock_get_client, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "buy-1", "2026-04-14 09:30:00")
        update_trade_stop(t1, "stop-abc")

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client
        mock_client.get_order_by_id.return_value = _make_alpaca_order(
            "stop-abc", "new", None
        )

        filled = check_stop_orders()
        assert filled == []

    @patch("execution.position_tracker._get_trading_client")
    def test_skips_trades_without_stop_order_id(self, mock_get_client, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "buy-1", "2026-04-14 09:30:00")
        # No stop placed

        mock_client = MagicMock()
        mock_get_client.return_value = mock_client

        filled = check_stop_orders()
        assert filled == []
        mock_client.get_order_by_id.assert_not_called()


class TestProcessClosedPositions:
    def test_updates_trade_and_calculates_pnl(self, tmp_db):
        sig_id = insert_signal(ticker="AAPL")
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.0, "buy-1", "2026-04-14 09:30:00")
        update_trade_stop(t1, "stop-1")

        filled_stops = [
            {"trade_id": t1, "close_price": 130.0, "filled_at": "2026-04-21 14:00:00"},
        ]

        closed = process_closed_positions(filled_stops)
        assert len(closed) == 1
        assert closed[0].status == TradeStatus.CLOSED
        assert closed[0].realized_pnl == pytest.approx(-2000.0)  # (130 - 150) * 100
        assert closed[0].close_price == 130.0

        # Verify DB was updated
        trade = get_trade_by_id(t1)
        assert trade["status"] == "closed"
        assert trade["realized_pnl"] == pytest.approx(-2000.0)

    def test_profitable_trade_pnl(self, tmp_db):
        sig_id = insert_signal(ticker="NVDA")
        t1 = create_trade(sig_id, None, "NVDA", 50, 800.0, 15.0, 680.0)
        update_trade_fill(t1, 805.0, "buy-2", "2026-04-14 09:30:00")
        update_trade_stop(t1, "stop-2")

        filled_stops = [
            {"trade_id": t1, "close_price": 900.0, "filled_at": "2026-04-28 14:00:00"},
        ]

        closed = process_closed_positions(filled_stops)
        assert len(closed) == 1
        # P&L = (900 - 805) * 50 = 4750
        assert closed[0].realized_pnl == pytest.approx(4750.0)

    def test_skips_missing_trade(self, tmp_db):
        filled_stops = [
            {"trade_id": 99999, "close_price": 100.0, "filled_at": "2026-04-21 14:00:00"},
        ]

        closed = process_closed_positions(filled_stops)
        assert closed == []


# ---------------------------------------------------------------------------
# Stop-coverage invariant (Critical Rule 5, strategy review 2026-08-01)
# ---------------------------------------------------------------------------


class TestDetectUnprotectedPositions:
    """The direction that loses money.

    CH-019 shipped detect_orphan_stops (a stop with no position, harmless) and
    deferred this inverse as "nice-to-have". Six weeks later IBP held 65 shares
    with no stop for 18 days and nothing could see it.
    """

    @patch("execution.position_tracker._get_trading_client")
    def test_fully_covered_position_is_not_reported(self, mock_get_client):
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = [
            _make_alpaca_position(symbol="IBP", qty="65")
        ]
        client.get_orders.return_value = [_make_alpaca_trailing_stop(symbol="IBP", qty="65")]

        assert detect_unprotected_positions() == []

    @patch("execution.position_tracker._get_trading_client")
    def test_position_with_no_stop_is_reported(self, mock_get_client):
        """The IBP case exactly."""
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = [
            _make_alpaca_position(symbol="IBP", qty="65", market_value="14491.10")
        ]
        client.get_orders.return_value = []

        unprotected = detect_unprotected_positions()

        assert len(unprotected) == 1
        assert unprotected[0]["ticker"] == "IBP"
        assert unprotected[0]["uncovered_qty"] == 65

    @patch("execution.position_tracker._get_trading_client")
    def test_partial_coverage_is_reported(self, mock_get_client):
        """Coverage is a quantity, not a boolean."""
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = [
            _make_alpaca_position(symbol="NVDA", qty="71")
        ]
        client.get_orders.return_value = [_make_alpaca_trailing_stop(symbol="NVDA", qty="40")]

        unprotected = detect_unprotected_positions()

        assert unprotected[0]["uncovered_qty"] == 31

    @patch("execution.position_tracker._get_trading_client")
    def test_buy_orders_do_not_count_as_protection(self, mock_get_client):
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = [
            _make_alpaca_position(symbol="IBP", qty="65")
        ]
        client.get_orders.return_value = [
            _make_alpaca_trailing_stop(symbol="IBP", qty="65", side=OrderSide.BUY)
        ]

        assert len(detect_unprotected_positions()) == 1

    @patch("execution.position_tracker._get_trading_client")
    def test_uses_broker_truth_only(self, mock_get_client, tmp_db):
        """A DB row saying 'failed' must not conceal a live naked position.

        This is the precise shape of the IBP incident: trades.id=4 said
        'failed' while Alpaca held 65 shares.
        """
        sig_id = insert_signal(ticker="IBP")
        trade_id = create_trade(sig_id, None, "IBP", 65, 230.13, 16.0, 193.31)
        from data.database import update_trade_status
        update_trade_status(trade_id, TradeStatus.FAILED.value)

        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = [
            _make_alpaca_position(symbol="IBP", qty="65")
        ]
        client.get_orders.return_value = []

        assert len(detect_unprotected_positions()) == 1

    @patch("execution.position_tracker._get_trading_client")
    def test_no_positions_is_trivially_covered(self, mock_get_client):
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_all_positions.return_value = []

        assert detect_unprotected_positions() == []


class TestReconcileUnconfirmedOrders:
    """Resolve 'I don't know' against broker truth."""

    def _unconfirmed_trade(self):
        sig_id = insert_signal(ticker="IBP")
        trade_id = create_trade(sig_id, None, "IBP", 65, 222.66, 16.0, 187.03)
        from data.database import update_trade_order_id, update_trade_status
        update_trade_order_id(trade_id, "buy-f0b85e85")
        update_trade_status(trade_id, TradeStatus.UNCONFIRMED.value)
        return trade_id

    def test_no_unconfirmed_trades_is_a_noop(self, tmp_db):
        assert reconcile_unconfirmed_orders() == []

    @patch("execution.broker.place_trailing_stop")
    @patch("execution.position_tracker._get_trading_client")
    def test_filled_order_is_recorded_and_stop_placed(
        self, mock_get_client, mock_place_stop, tmp_db,
    ):
        """The recovery the original timeout path skipped entirely."""
        from core.models import OrderResult

        trade_id = self._unconfirmed_trade()
        client = MagicMock()
        mock_get_client.return_value = client
        order = _make_alpaca_order(order_id="buy-f0b85e85", status_value="filled",
                                   filled_avg_price="230.13")
        order.filled_qty = "65"
        client.get_order_by_id.return_value = order
        mock_place_stop.return_value = OrderResult(success=True, order_id="stop-new")

        outcomes = reconcile_unconfirmed_orders()

        assert outcomes[0]["resolution"] == "filled"
        assert outcomes[0]["stop_placed"] is True
        trade = get_trade_by_id(trade_id)
        assert trade["status"] == TradeStatus.STOP_PLACED.value
        assert trade["fill_price"] == pytest.approx(230.13)
        assert trade["alpaca_stop_order_id"] == "stop-new"

    @patch("execution.broker.place_trailing_stop")
    @patch("execution.position_tracker._get_trading_client")
    def test_filled_but_stop_fails_is_reported(
        self, mock_get_client, mock_place_stop, tmp_db,
    ):
        from core.models import OrderResult

        self._unconfirmed_trade()
        client = MagicMock()
        mock_get_client.return_value = client
        order = _make_alpaca_order(order_id="buy-f0b85e85", status_value="filled",
                                   filled_avg_price="230.13")
        order.filled_qty = "65"
        client.get_order_by_id.return_value = order
        mock_place_stop.return_value = OrderResult(success=False, error="rejected")

        outcomes = reconcile_unconfirmed_orders()

        assert outcomes[0]["stop_placed"] is False

    @patch("execution.position_tracker._get_trading_client")
    def test_cancelled_order_is_marked_failed(self, mock_get_client, tmp_db):
        """Now it is truthfully failed, because the broker said so."""
        trade_id = self._unconfirmed_trade()
        client = MagicMock()
        mock_get_client.return_value = client
        order = _make_alpaca_order(
            order_id="buy-f0b85e85", status_value="canceled",
        )
        order.filled_qty = "0"  # a clean cancel fills nothing
        client.get_order_by_id.return_value = order

        outcomes = reconcile_unconfirmed_orders()

        assert outcomes[0]["resolution"] == "failed"
        assert get_trade_by_id(trade_id)["status"] == TradeStatus.FAILED.value

    @patch("execution.position_tracker._get_trading_client")
    def test_still_open_order_stays_unconfirmed(self, mock_get_client, tmp_db):
        """A stuck order surfaces instead of ageing silently."""
        trade_id = self._unconfirmed_trade()
        client = MagicMock()
        mock_get_client.return_value = client
        order = _make_alpaca_order(order_id="buy-f0b85e85", status_value="new")
        order.filled_qty = "0"
        client.get_order_by_id.return_value = order

        outcomes = reconcile_unconfirmed_orders()

        assert outcomes[0]["resolution"] == "still_open"
        assert get_trade_by_id(trade_id)["status"] == TradeStatus.UNCONFIRMED.value

    @patch("execution.position_tracker._get_trading_client")
    def test_broker_unreachable_leaves_trade_untouched(self, mock_get_client, tmp_db):
        trade_id = self._unconfirmed_trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.side_effect = Exception("network down")

        outcomes = reconcile_unconfirmed_orders()

        assert outcomes[0]["resolution"] == "unreachable"
        assert get_trade_by_id(trade_id)["status"] == TradeStatus.UNCONFIRMED.value


class TestRetryMissingStops:
    """A buy that filled while stop placement failed must be re-attempted.

    Previously the trade row went to 'filled' with a NULL stop id and nothing
    ever revisited it — recovery was manual, which is the failure mode
    [[feedback_full_automation_principle]] argues against.
    """

    def _filled_trade_without_stop(self):
        sig_id = insert_signal(ticker="CCEP")
        trade_id = create_trade(sig_id, None, "CCEP", 144, 106.03, 15.0, 90.13)
        update_trade_fill(trade_id, 105.90, "buy-1", "2026-07-22T17:03:15+00:00")
        return trade_id

    def test_no_trades_missing_stops_is_a_noop(self, tmp_db):
        assert retry_missing_stops() == []

    @patch("execution.broker.place_trailing_stop")
    def test_missing_stop_is_placed_and_recorded(self, mock_place, tmp_db):
        from core.models import OrderResult

        trade_id = self._filled_trade_without_stop()
        mock_place.return_value = OrderResult(success=True, order_id="stop-retry")

        outcomes = retry_missing_stops()

        assert outcomes == [
            {"trade_id": trade_id, "ticker": "CCEP", "stop_placed": True},
        ]
        trade = get_trade_by_id(trade_id)
        assert trade["alpaca_stop_order_id"] == "stop-retry"
        assert trade["status"] == TradeStatus.STOP_PLACED.value

    @patch("execution.broker.place_trailing_stop")
    def test_retry_failure_is_reported_not_raised(self, mock_place, tmp_db):
        from core.models import OrderResult

        self._filled_trade_without_stop()
        mock_place.return_value = OrderResult(success=False, error="rejected")

        outcomes = retry_missing_stops()

        assert outcomes[0]["stop_placed"] is False

    @patch("execution.broker.place_trailing_stop")
    def test_broker_exception_does_not_escape(self, mock_place, tmp_db):
        self._filled_trade_without_stop()
        mock_place.side_effect = Exception("alpaca down")

        outcomes = retry_missing_stops()

        assert outcomes[0]["stop_placed"] is False

    @patch("execution.broker.place_trailing_stop")
    def test_trade_with_a_stop_is_left_alone(self, mock_place, tmp_db):
        trade_id = self._filled_trade_without_stop()
        update_trade_stop(trade_id, "stop-existing")

        assert retry_missing_stops() == []
        mock_place.assert_not_called()


def _make_stop_order(order_id="stop-abc", status_value="new", stop_price="127.50",
                     hwm="150.00", expires_at=None, filled_avg_price=None):
    """A recorded stop as the broker returns it, with its lifetime decorations.

    Separate from `_make_alpaca_order` so the ~900 tests built on that helper
    keep the exact object they were written against.
    """
    from alpaca.trading.enums import OrderStatus

    order = MagicMock()
    order.id = order_id
    order.status = OrderStatus(status_value)
    order.stop_price = stop_price
    order.hwm = hwm
    order.expires_at = expires_at
    order.filled_avg_price = filled_avg_price
    order.filled_at = None
    return order


class TestStopHealthInTheExitLoop:
    """CH-050 — S6.4 said "check status of all open trailing stop orders" and
    the loop checked one of eighteen statuses. These pin the other seventeen.
    """

    def _trade(self, ticker="NVDA", stop_id="stop-abc"):
        sig_id = insert_signal(ticker=ticker)
        tid = create_trade(sig_id, None, ticker, 71, 214.23, 15.0, 182.10)
        update_trade_fill(tid, 214.23, "buy-1", "2026-07-22 09:30:00")
        update_trade_stop(tid, stop_id)
        return tid

    @patch("execution.position_tracker._get_trading_client")
    def test_an_expired_stop_is_reported_instead_of_falling_off_the_loop(
        self, mock_get_client, tmp_db
    ):
        """The October incident: EXPIRED, filled_qty 0, and the loop said nothing."""
        tid = self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.return_value = _make_stop_order(
            status_value="expired", stop_price="206.8645", hwm="243.37"
        )

        health = []
        filled = check_stop_orders(health_out=health)

        assert filled == []
        assert len(health) == 1
        assert health[0]["outcome"] == "not_protecting"
        assert health[0]["trade_id"] == tid
        assert health[0]["stop_price"] == 206.8645
        assert health[0]["hwm"] == 243.37

    @pytest.mark.parametrize("status_value", ["replaced", "suspended", "stopped",
                                              "done_for_day", "canceled", "rejected"])
    @patch("execution.position_tracker._get_trading_client")
    def test_a_status_outside_the_allowlist_is_never_called_healthy(
        self, mock_get_client, status_value, tmp_db
    ):
        """A denylist of dead statuses reported these four as healthy."""
        self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.return_value = _make_stop_order(status_value=status_value)

        health = []
        check_stop_orders(health_out=health)

        assert [h["outcome"] for h in health] == ["not_protecting"]

    @patch("execution.position_tracker._get_trading_client")
    def test_a_filled_stop_is_an_exit_not_a_health_record(self, mock_get_client, tmp_db):
        self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.return_value = _make_stop_order(
            status_value="filled", filled_avg_price="206.86"
        )

        health = []
        filled = check_stop_orders(health_out=health)

        assert len(filled) == 1
        assert health == []

    @patch("execution.position_tracker._get_trading_client")
    def test_a_stop_inside_the_expiry_window_is_reported_before_it_dies(
        self, mock_get_client, tmp_db
    ):
        """The whole prize: the broker populates expires_at at submission."""
        self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        expiry = datetime.now(timezone.utc) + timedelta(days=5)
        client.get_order_by_id.return_value = _make_stop_order(expires_at=expiry)

        health = []
        check_stop_orders(health_out=health)

        assert len(health) == 1
        assert health[0]["outcome"] == "expiring"
        assert 4.5 < health[0]["days_left"] < 5.5

    @patch("execution.position_tracker._get_trading_client")
    def test_a_healthy_stop_far_from_expiry_says_nothing(self, mock_get_client, tmp_db):
        self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.return_value = _make_stop_order(
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=STOP_EXPIRY_WARNING_DAYS + 30)
        )

        health = []
        filled = check_stop_orders(health_out=health)

        assert filled == []
        assert health == []

    @patch("execution.position_tracker._get_trading_client")
    def test_a_live_order_with_no_stated_lifetime_is_reported_not_assumed_healthy(
        self, mock_get_client, tmp_db
    ):
        """Expiry is the failure mode this exists for, so unknown fails closed."""
        self._trade()
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.return_value = _make_stop_order(expires_at=None)

        health = []
        check_stop_orders(health_out=health)

        assert [h["outcome"] for h in health] == ["expiry_unknown"]

    def test_a_naive_broker_timestamp_does_not_raise(self):
        """alpaca-py returns a naive datetime for an offset-free timestamp, and
        subtracting that from an aware now raises TypeError."""
        naive = datetime.now() + timedelta(days=3)
        assert naive.tzinfo is None

        result = _classify_stop_health(
            _make_stop_order(expires_at=naive.replace(tzinfo=None)),
            {"ticker": "NVDA", "id": 7, "alpaca_stop_order_id": "stop-abc"},
        )

        assert result["outcome"] == "expiring"
        assert result["expires_at"].tzinfo is not None

    def test_a_malformed_price_cannot_change_the_outcome(self):
        """Status decides before any decoration is parsed."""
        result = _classify_stop_health(
            _make_stop_order(status_value="expired", stop_price="not-a-number",
                             hwm=""),
            {"ticker": "NVDA", "id": 7, "alpaca_stop_order_id": "stop-abc"},
        )

        assert result["outcome"] == "not_protecting"
        assert result["stop_price"] is None
        assert result["hwm"] is None

    @patch("execution.position_tracker._classify_stop_health")
    @patch("execution.position_tracker._get_trading_client")
    def test_a_health_check_failure_does_not_suppress_fill_detection(
        self, mock_get_client, mock_classify, tmp_db
    ):
        """CH-032 conditions 3 and 4 depend on the fill being recorded."""
        self._trade(ticker="NVDA", stop_id="stop-dead")
        filled_trade = self._trade(ticker="AAPL", stop_id="stop-filled")
        mock_classify.side_effect = RuntimeError("boom")

        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.side_effect = lambda oid: _make_stop_order(
            order_id=oid,
            status_value="filled" if oid == "stop-filled" else "expired",
            filled_avg_price="206.86" if oid == "stop-filled" else None,
        )

        health = []
        filled = check_stop_orders(health_out=health)

        assert [f["trade_id"] for f in filled] == [filled_trade]
        assert health == []

    def test_the_classifier_binds_no_write_primitive(self):
        """Identity, not names.

        A name allowlist over this function was defeated in review by
        `from execution.broker import place_market_buy as info` — the alias was
        on the allowlist, the callee was a live market BUY. Identity cannot be
        fooled by a rename.
        """
        import execution.position_tracker as pt
        from data import database
        from execution import broker

        writers = {}
        for module in (broker, database):
            for name in dir(module):
                obj = getattr(module, name, None)
                if callable(obj) and getattr(obj, "__module__", "") == module.__name__:
                    writers[id(obj)] = f"{module.__name__}.{name}"

        # `_get_trading_client` is defined in position_tracker itself, so the
        # module inventory above excludes it — and a client in hand reaches
        # every forbidden TradingClient method. Name it explicitly.
        writers[id(pt._get_trading_client)] = "position_tracker._get_trading_client"

        assert writers, "the writer inventory is empty — this test proves nothing"

        resolved = {
            name: getattr(pt, name)
            for name in _classify_stop_health.__code__.co_names
            if hasattr(pt, name)
        }
        offenders = {
            name: writers[id(obj)] for name, obj in resolved.items() if id(obj) in writers
        }
        assert not offenders, f"classifier resolves write primitives: {offenders}"

    def test_the_classifier_contains_no_local_import(self):
        """The identity check above reads module globals, so a function-local
        import would slip past it. This closes that door."""
        import ast
        import inspect

        tree = ast.parse(inspect.getsource(_classify_stop_health).lstrip())
        imports = [
            n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
        ]
        # `getattr(order, "stop_price", None)` is the point of the function: a
        # broker object may simply not carry a decoration. What is banned is a
        # *computed* attribute name — `getattr(client, "close_" + "position")`
        # is how a round-4 lens reduced a forbidden call to an unmatched name.
        dynamic = []
        for n in ast.walk(tree):
            if not (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)):
                continue
            if n.func.id in {"__import__", "eval", "exec", "compile"}:
                dynamic.append(n.func.id)
            elif n.func.id == "getattr" and not (
                len(n.args) >= 2 and isinstance(n.args[1], ast.Constant)
            ):
                dynamic.append("getattr with a computed name")

        assert imports == [], f"function-local import: {[a.names[0].name for a in imports]}"
        assert dynamic == [], f"dynamic dispatch: {dynamic}"

    @pytest.mark.parametrize(
        "status_value,expires_in_days",
        [
            ("expired", None),      # not_protecting
            ("new", 5),             # expiring
            ("new", -2),            # expiry_overdue
            ("new", None),          # expiry_unknown
            ("new", 90),            # ok — the quiet path
            ("filled", None),       # the exit path
        ],
    )
    @patch("execution.position_tracker._get_trading_client")
    def test_the_health_path_writes_nothing_on_any_outcome(
        self, mock_get_client, status_value, expires_in_days, tmp_db
    ):
        """The keystone control, and it is behavioural on purpose.

        Three source-reading controls over this path were defeated in review:
        the identity check reads `_classify_stop_health.__code__.co_names`, so
        it misses a default-argument capture (`_audit=update_trade_status`),
        it misses `TradingClient` *methods* entirely (they belong to no
        module inventory), and it does not look at the health block inside
        `check_stop_orders` at all — where `client` and `stop_order_id` are
        already in scope, which is the cheapest place in the diff to put a
        cancel. Watching what the row and the client actually did catches all
        three without anyone having to enumerate the mechanism first.
        """
        tid = self._trade()
        before = dict(get_trade_by_id(tid))
        client = MagicMock()
        mock_get_client.return_value = client
        expires_at = (
            None if expires_in_days is None
            else datetime.now(timezone.utc) + timedelta(days=expires_in_days)
        )
        client.get_order_by_id.return_value = _make_stop_order(
            status_value=status_value,
            expires_at=expires_at,
            filled_avg_price="206.86" if status_value == "filled" else None,
        )

        check_stop_orders(health_out=[])

        assert dict(get_trade_by_id(tid)) == before, "the health path wrote to the row"
        # Two assertions, because one is not enough. The first restricts what
        # is touched *on the client*: exactly one read. The second looks at
        # every segment at any depth, because keying only on
        # `name.split(".")[0]` would let `get_order_by_id().close_position()`
        # read as a plain `get_order_by_id` — review raised that against the
        # earlier version. (Reads chained off the returned order show up here
        # too, which is why the second check names mutations rather than
        # allowlisting reads.)
        on_the_client = {
            name.split(".")[0].replace("()", "")
            for name, _, _ in client.mock_calls
            if name
        }
        assert on_the_client <= {"get_order_by_id"}, sorted(on_the_client)

        touched = {
            segment.replace("()", "")
            for name, _, _ in client.mock_calls
            for segment in name.split(".")
        }
        mutations = {
            "submit_order", "cancel_order_by_id", "cancel_orders",
            "replace_order_by_id", "replace_order",
            "close_position", "close_all_positions",
        }
        assert not touched & mutations, sorted(touched & mutations)

    def test_a_non_finite_broker_number_is_unknown_not_printed(self):
        """"nan" and "1e400" both parse as floats. Neither is a price."""
        result = _classify_stop_health(
            _make_stop_order(status_value="expired", stop_price="nan", hwm="1e400"),
            {"ticker": "NVDA", "id": 7, "alpaca_stop_order_id": "stop-abc"},
        )

        assert result["stop_price"] is None
        assert result["hwm"] is None

    @patch("execution.position_tracker._get_trading_client")
    def test_an_order_missing_status_does_not_abort_the_loop(
        self, mock_get_client, tmp_db
    ):
        """On master `order.status` was read outside the broker guard, so an
        Order without it aborted the loop and dropped fill detection for every
        later trade — the CH-032 condition 3/4 risk."""
        self._trade(ticker="NVDA", stop_id="stop-broken")
        filled_trade = self._trade(ticker="AAPL", stop_id="stop-filled")

        broken = MagicMock(spec=[])          # no `.status` at all
        client = MagicMock()
        mock_get_client.return_value = client
        client.get_order_by_id.side_effect = lambda oid: (
            broken if oid == "stop-broken"
            else _make_stop_order(order_id=oid, status_value="filled",
                                  filled_avg_price="206.86")
        )

        filled = check_stop_orders(health_out=[])

        assert [f["trade_id"] for f in filled] == [filled_trade]

    def test_a_stop_past_its_stated_expiry_is_not_called_expiring(self):
        """A negative countdown under an "expiring" headline is the wrong
        headline for a stop whose stated lifetime has already run out."""
        result = _classify_stop_health(
            _make_stop_order(
                status_value="new",
                expires_at=datetime.now(timezone.utc) - timedelta(days=2),
            ),
            {"ticker": "NVDA", "id": 7, "alpaca_stop_order_id": "stop-abc"},
        )

        assert result["outcome"] == "expiry_overdue"
        assert result["days_left"] < 0

    def test_the_classifier_captures_no_callable_in_a_default(self):
        """A parameter default binds at `def` time, so its name never appears
        in the function's own `co_names` and the identity check below cannot
        see it. This is how `_audit=update_trade_status` got through."""
        defaults = (_classify_stop_health.__defaults__ or ()) + tuple(
            (_classify_stop_health.__kwdefaults__ or {}).values()
        )
        callables = [d for d in defaults if callable(d)]
        assert callables == [], f"callable captured in a default: {callables}"
