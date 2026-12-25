"""Tests for Sprint 3 trade lifecycle, cycle logging, and reflection DB functions."""

from tests.conftest import insert_signal

from data.database import (
    create_reflection,
    create_trade,
    get_daily_stats,
    get_open_trades,
    get_trade_by_alpaca_stop_id,
    get_trade_by_id,
    get_trade_with_context,
    log_claude_call,
    log_cycle_end,
    log_cycle_start,
    update_trade_close,
    update_trade_fill,
    update_trade_status,
    update_trade_stop,
)


class TestCreateTrade:
    def test_creates_trade_with_pending_status(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(
            signal_id=sig_id,
            claude_log_id=None,
            ticker="AAPL",
            quantity=100,
            entry_price=150.0,
            trailing_stop_pct=15.0,
            stop_price=127.50,
        )
        trade = get_trade_by_id(trade_id)
        assert trade is not None
        assert trade["status"] == "pending"
        assert trade["ticker"] == "AAPL"
        assert trade["quantity"] == 100
        assert trade["entry_price"] == 150.0

    def test_creates_trade_with_prompt_version(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(
            signal_id=sig_id,
            claude_log_id=None,
            ticker="MSFT",
            quantity=50,
            entry_price=400.0,
            trailing_stop_pct=15.0,
            stop_price=340.0,
            prompt_version="v1",
        )
        trade = get_trade_by_id(trade_id)
        assert trade["prompt_version"] == "v1"

    def test_returns_incrementing_ids(self, tmp_db):
        sig_id = insert_signal()
        id1 = create_trade(sig_id, None, "AAPL", 10, 100.0, 15.0, 85.0)
        id2 = create_trade(sig_id, None, "MSFT", 10, 200.0, 15.0, 170.0)
        assert id2 > id1


class TestUpdateTradeFill:
    def test_updates_fill_fields_and_status(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)

        update_trade_fill(trade_id, 150.25, "order-abc-123", "2026-04-14 09:30:00")

        trade = get_trade_by_id(trade_id)
        assert trade["fill_price"] == 150.25
        assert trade["alpaca_order_id"] == "order-abc-123"
        assert trade["opened_at"] == "2026-04-14 09:30:00"
        assert trade["status"] == "filled"


class TestUpdateTradeStop:
    def test_updates_stop_order_id_and_status(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(trade_id, 150.25, "order-buy", "2026-04-14 09:30:00")

        update_trade_stop(trade_id, "stop-order-xyz")

        trade = get_trade_by_id(trade_id)
        assert trade["alpaca_stop_order_id"] == "stop-order-xyz"
        assert trade["status"] == "stop_placed"


class TestUpdateTradeClose:
    def test_updates_close_fields_and_status(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(trade_id, 150.25, "order-buy", "2026-04-14 09:30:00")
        update_trade_stop(trade_id, "stop-order-xyz")

        update_trade_close(trade_id, 130.0, -2025.0, "2026-04-21 14:00:00")

        trade = get_trade_by_id(trade_id)
        assert trade["close_price"] == 130.0
        assert trade["realized_pnl"] == -2025.0
        assert trade["closed_at"] == "2026-04-21 14:00:00"
        assert trade["status"] == "closed"


class TestUpdateTradeStatus:
    def test_sets_arbitrary_status(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)

        update_trade_status(trade_id, "failed")

        trade = get_trade_by_id(trade_id)
        assert trade["status"] == "failed"


class TestGetOpenTrades:
    def test_returns_filled_and_stop_placed(self, tmp_db):
        sig_id = insert_signal()
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(t1, 150.25, "o1", "2026-04-14 09:30:00")

        t2 = create_trade(sig_id, None, "MSFT", 50, 400.0, 15.0, 340.0)
        update_trade_fill(t2, 400.50, "o2", "2026-04-14 09:31:00")
        update_trade_stop(t2, "stop-2")

        open_trades = get_open_trades()
        tickers = [t["ticker"] for t in open_trades]
        assert "AAPL" in tickers
        assert "MSFT" in tickers

    def test_excludes_closed_and_pending(self, tmp_db):
        sig_id = insert_signal()
        t1 = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        # Leave as pending

        t2 = create_trade(sig_id, None, "MSFT", 50, 400.0, 15.0, 340.0)
        update_trade_fill(t2, 400.0, "o2", "2026-04-14 09:31:00")
        update_trade_close(t2, 350.0, -2500.0, "2026-04-21 14:00:00")

        open_trades = get_open_trades()
        assert len(open_trades) == 0

    def test_empty_when_no_trades(self, tmp_db):
        assert get_open_trades() == []


class TestGetTradeByAlpacaStopId:
    def test_finds_trade_by_stop_order_id(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)
        update_trade_fill(trade_id, 150.0, "o1", "2026-04-14 09:30:00")
        update_trade_stop(trade_id, "stop-abc-123")

        result = get_trade_by_alpaca_stop_id("stop-abc-123")
        assert result is not None
        assert result["id"] == trade_id

    def test_returns_none_for_unknown_id(self, tmp_db):
        assert get_trade_by_alpaca_stop_id("nonexistent") is None


class TestGetTradeWithContext:
    def test_includes_signal_and_claude_fields(self, tmp_db):
        sig_id = insert_signal(ticker="NVDA", politician="Paul Ryan")
        claude_log_id = log_claude_call(
            signal_id=sig_id,
            prompt_version="v1",
            prompt_text="test prompt",
            response_raw='{"action":"BUY","confidence":0.85,"reasoning":"strong","risk_notes":"none","suggested_stop_pct":15.0}',
            decision=None,
            model="test-model",
            tokens_in=100,
            tokens_out=50,
            latency_ms=500,
        )
        trade_id = create_trade(sig_id, claude_log_id, "NVDA", 75, 800.0, 15.0, 680.0)

        ctx = get_trade_with_context(trade_id)
        assert ctx is not None
        # Trade fields
        assert ctx["ticker"] == "NVDA"
        assert ctx["quantity"] == 75
        # Signal fields
        assert ctx["politician_name"] == "Paul Ryan"
        # Claude log fields
        assert ctx["claude_prompt_version"] == "v1"

    def test_returns_none_for_unknown_trade(self, tmp_db):
        assert get_trade_with_context(99999) is None

    def test_works_without_claude_log(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)

        ctx = get_trade_with_context(trade_id)
        assert ctx is not None
        assert ctx["claude_action"] is None


class TestCycleLogging:
    def test_log_cycle_start_and_end(self, tmp_db):
        log_cycle_start("cycle-2026-04-14-0800")
        log_cycle_end("cycle-2026-04-14-0800", signals_processed=5, trades_executed=1, status="completed")

        from data.database import get_db

        with get_db() as conn:
            events = conn.execute(
                "SELECT * FROM system_events WHERE event_type LIKE 'cycle%' ORDER BY id"
            ).fetchall()
            assert len(events) == 2
            assert "cycle_start" == events[0]["event_type"]
            assert "cycle_end" == events[1]["event_type"]
            assert "signals=5" in events[1]["details"]
            assert "trades=1" in events[1]["details"]


class TestGetDailyStats:
    def test_counts_signals_and_trades_for_date(self, tmp_db):
        from data.database import get_db

        # Insert a signal with a specific date
        with get_db() as conn:
            conn.execute(
                "INSERT INTO signals (ticker, politician_name, transaction_type, created_at) "
                "VALUES (?, ?, ?, ?)",
                ("AAPL", "Nancy Pelosi", "Purchase", "2026-04-14 10:00:00"),
            )
            conn.execute(
                "INSERT INTO signals (ticker, politician_name, transaction_type, created_at) "
                "VALUES (?, ?, ?, ?)",
                ("MSFT", "Paul Ryan", "Purchase", "2026-04-14 11:00:00"),
            )

        stats = get_daily_stats("2026-04-14")
        assert stats["signals_processed"] == 2

    def test_empty_date_returns_zeros(self, tmp_db):
        stats = get_daily_stats("2026-01-01")
        assert stats["signals_processed"] == 0
        assert stats["trades_executed"] == 0


class TestCreateReflection:
    def test_creates_reflection_record(self, tmp_db):
        sig_id = insert_signal()
        trade_id = create_trade(sig_id, None, "AAPL", 100, 150.0, 15.0, 127.50)

        ref_id = create_reflection(
            trade_id=trade_id,
            reflection_type="post_trade",
            content="The trade was stopped out after a sector rotation.",
            prompt_version="v1",
        )
        assert ref_id is not None

        from data.database import get_db

        with get_db() as conn:
            row = conn.execute(
                "SELECT * FROM reflections WHERE id = ?", (ref_id,)
            ).fetchone()
            assert row is not None
            assert row["trade_id"] == trade_id
            assert row["reflection_type"] == "post_trade"
            assert "stopped out" in row["content"]
