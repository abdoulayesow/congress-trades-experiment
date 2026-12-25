"""Tests for core/pipeline.py — pipeline orchestrator (S7.1)."""

import logging
import sqlite3
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.config import CapTraderConfig
from core.models import CongressSignal, PoliticianRecord
from core.pipeline import run_pipeline_cycle
from data.database import get_db


# Patches target the source modules since pipeline.py uses deferred imports.
# Every entry here is auto-patched by the `pipe` fixture below; adding a new
# pipeline dependency means one new entry, not a signature change in 7 tests.
#
# Deliberately absent: strategy.screener.apply_convergence_gate, which runs for
# real. Note these tests build CapTraderConfig() directly, so they get the
# Pydantic defaults (enforce_convergence=True, convergence_threshold=2) — NOT
# config.yaml, where CH-022 set enforce_convergence=false. A test signal needs
# convergence_count >= 2 to reach the technical stage.
_PATCHES = {
    "congress_fetch": "data.congress.fetch_congress_signals",
    "congress_store": "data.congress.store_signals",
    "filter": "strategy.screener.filter_signals",
    "convergence": "strategy.screener.label_convergence",
    "quality_gate": "strategy.screener.apply_politician_quality_gate",
    "politician": "strategy.screener.get_politician_record",
    "bars": "data.market.fetch_historical_bars",
    "tech": "strategy.technical.run_all_filters",
    "claude": "ai.claude_engine.evaluate_signal",
    "risk": "strategy.risk_manager.evaluate_trade",
    "sync": "execution.position_tracker.sync_positions_from_alpaca",
    "equity": "execution.broker.get_account_equity",
    "exec": "execution.broker.execute_trade",
    "check_stops": "execution.position_tracker.check_stop_orders",
    "proc_closed": "execution.position_tracker.process_closed_positions",
    "unprotected": "execution.position_tracker.detect_unprotected_positions",
    "unconfirmed": "execution.position_tracker.reconcile_unconfirmed_orders",
    "stop_retry": "execution.position_tracker.retry_missing_stops",
    "cycle_start": "data.database.log_cycle_start",
    "cycle_end": "data.database.log_cycle_end",
}

# Defaults that make a cycle run end-to-end with no signals and no trades.
# A test overrides only the mocks it actually cares about.
_DEFAULT_RETURNS = {
    "congress_fetch": [],
    "congress_store": [],
    "filter": [],
    "convergence": [],
    "claude": None,
    "sync": [],
    "equity": 100_000.0,
    "check_stops": [],
    "proc_closed": [],
    "unprotected": [],
    "unconfirmed": [],
    "stop_retry": [],
}


@pytest.fixture
def pipe():
    """Patch every external boundary `run_pipeline_cycle` touches.

    Yields a namespace of mocks keyed by the short names in `_PATCHES`:

        def test_x(self, pipe, tmp_db):
            pipe.filter.return_value = [signal]
            ...
            assert pipe.bars.call_count == 1
    """
    with ExitStack() as stack:
        mocks = SimpleNamespace(
            **{
                name: stack.enter_context(patch(target))
                for name, target in _PATCHES.items()
            }
        )
        for name, value in _DEFAULT_RETURNS.items():
            getattr(mocks, name).return_value = value
        # The quality gate is inert by default (CH-022 min_win_rate=0.0); model
        # that as a pass-through so signals reach the technical stage.
        mocks.quality_gate.side_effect = lambda signals, **kwargs: signals
        yield mocks


class TestRunPipelineCycle:
    def test_full_cycle_with_no_signals(self, pipe, tmp_db):
        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        assert result.status == "completed"
        assert result.signals_processed == 0
        assert result.trades_executed == 0
        pipe.cycle_start.assert_called_once()
        pipe.cycle_end.assert_called_once()

    def test_congress_fetch_failure_continues_pipeline(self, pipe, tmp_db):
        pipe.congress_fetch.side_effect = Exception("Quiver API down")

        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        assert any("congress_fetch" in e for e in result.errors)
        pipe.cycle_end.assert_called_once()

    def test_stop_detection_failure_logged(self, pipe, tmp_db):
        pipe.check_stops.side_effect = Exception("Alpaca connection lost")

        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        assert any("stop_detection" in e for e in result.errors)

    def test_convergence_count_persisted_to_db(self, pipe, tmp_db):
        """Pipeline writes computed convergence_count back to the signals row."""
        from tests.conftest import insert_signal

        sig_id = insert_signal(ticker="MSFT")
        labeled_signal = CongressSignal(
            ticker="MSFT",
            politician_name="Nancy Pelosi",
            transaction_type="Purchase",
            convergence_count=3,
        )
        labeled_signal.signal_id = sig_id

        pipe.filter.return_value = [labeled_signal]
        pipe.convergence.return_value = [labeled_signal]
        pipe.bars.return_value = None

        config = CapTraderConfig()
        run_pipeline_cycle(config, paper=True)

        conn = sqlite3.connect(str(tmp_db))
        row = conn.execute(
            "SELECT convergence_count FROM signals WHERE id = ?", (sig_id,),
        ).fetchone()
        conn.close()
        assert row[0] == 3, f"expected DB convergence_count=3, got {row[0]}"

    def test_politician_quality_gate_called_with_config_values(self, pipe, tmp_db):
        """CH-022 Architect refinement #3: confirm the new gate wires up.

        Pipeline must call apply_politician_quality_gate between label_convergence
        and the convergence gate, passing through the configured min_win_rate and
        min_sample_purchases. This is the end-to-end wiring proof the unit-only
        screener tests don't cover.
        """
        signal = CongressSignal(
            ticker="MSFT", politician_name="Test", transaction_type="Purchase",
        )
        pipe.filter.return_value = [signal]
        pipe.convergence.return_value = [signal]
        pipe.bars.return_value = None

        config = CapTraderConfig()
        run_pipeline_cycle(config, paper=True)

        pipe.quality_gate.assert_called_once()
        kwargs = pipe.quality_gate.call_args.kwargs
        assert kwargs["min_win_rate"] == config.congress.politician_min_win_rate
        assert (
            kwargs["min_sample_purchases"]
            == config.congress.politician_min_sample_purchases
        )

    def test_same_ticker_signals_collapsed_to_one_evaluation(self, pipe, tmp_db):
        """CH-015: two MRVL signals from two politicians → one downstream eval.

        Mirrors the 2026-05-19 MRVL incident (Donalds + Salazar both
        Purchase). Without collapse_per_ticker, bars would be fetched
        twice for MRVL; with collapse, exactly once.
        """
        from tests.conftest import insert_signal

        sig_a = insert_signal(ticker="MRVL", politician="Donalds")
        sig_b = insert_signal(ticker="MRVL", politician="Salazar")

        signal_a = CongressSignal(
            ticker="MRVL", politician_name="Donalds",
            transaction_type="Purchase",
            amount_range="$1,001 - $15,000",
            disclosure_date="2026-05-13",
            convergence_count=2,
        )
        signal_a.signal_id = sig_a
        signal_b = CongressSignal(
            ticker="MRVL", politician_name="Salazar",
            transaction_type="Purchase",
            amount_range="$15,001 - $50,000",
            disclosure_date="2026-05-08",
            convergence_count=2,
        )
        signal_b.signal_id = sig_b

        pipe.filter.return_value = [signal_a, signal_b]
        pipe.convergence.return_value = [signal_a, signal_b]
        # CH-022: label_politician_records calls get_politician_record per signal;
        # gate then reads .total_trades_tracked. Default MagicMock breaks the int compare.
        pipe.politician.return_value = PoliticianRecord(name="Test")
        pipe.bars.return_value = None  # short-circuit technical step

        config = CapTraderConfig()
        run_pipeline_cycle(config, paper=True)

        assert pipe.bars.call_count == 1, (
            f"expected 1 bars fetch after collapse, got {pipe.bars.call_count}"
        )
        assert pipe.bars.call_args_list[0][0][0] == "MRVL"

    def test_cycle_result_has_timestamps(self, pipe, tmp_db):
        config = CapTraderConfig()
        result = run_pipeline_cycle(config, paper=True)

        assert result.cycle_id.startswith("cycle-")
        assert result.started_at is not None
        assert result.ended_at is not None


class TestStopCoverageInvariant:
    """Step 0.5: every position must be protected, checked every cycle.

    reconcile_positions used to run only at process startup, so during the 18
    days IBP sat unprotected the one detector that could have seen it executed
    zero times (Critical Rule 5).
    """

    UNPROTECTED = [{
        "ticker": "IBP",
        "position_qty": 65,
        "covered_qty": 0,
        "uncovered_qty": 65,
        "market_value": 14491.10,
    }]

    def test_unprotected_position_halts_new_entries(self, pipe, tmp_db):
        pipe.unprotected.return_value = self.UNPROTECTED

        result = run_pipeline_cycle(CapTraderConfig(), paper=True)

        pipe.exec.assert_not_called()
        assert any("unprotected_positions" in e for e in result.errors)

    def test_unprotected_position_still_monitors_stops(self, pipe, tmp_db):
        """Halting entries must not stop watching what we already hold."""
        pipe.unprotected.return_value = self.UNPROTECTED

        run_pipeline_cycle(CapTraderConfig(), paper=True)

        pipe.check_stops.assert_called_once()

    def test_coverage_check_failure_fails_closed(self, pipe, tmp_db):
        """If coverage cannot be established, do not open more risk."""
        pipe.unprotected.side_effect = Exception("Alpaca unreachable")

        result = run_pipeline_cycle(CapTraderConfig(), paper=True)

        pipe.exec.assert_not_called()
        assert any("stop_coverage" in e for e in result.errors)

    def test_covered_positions_do_not_halt(self, pipe, tmp_db, execution_authorized):
        pipe.unprotected.return_value = []

        result = run_pipeline_cycle(CapTraderConfig(), paper=True)

        assert not any("unprotected" in e for e in result.errors)
        pipe.sync.assert_called_once()

    def test_untraceable_live_trade_is_reported_every_cycle(self, pipe, tmp_db):
        """Critical Rule 3 is asserted per cycle, not only at position close.

        Post-trade reflection was the only detector, and it fires when a trade
        exits — 4 times in 4 months. That latency is why claude_log_id stayed
        NULL from 2026-04-14 to 2026-08-01 unnoticed.
        """
        from data.database import create_trade, update_trade_fill
        from tests.conftest import insert_signal

        sig_id = insert_signal(ticker="IBP")
        trade_id = create_trade(sig_id, None, "IBP", 65, 230.13, 16.0, 193.31)
        update_trade_fill(trade_id, 230.13, "buy-1", "2026-07-14T13:37:06+00:00")

        run_pipeline_cycle(CapTraderConfig(), paper=True)

        with get_db() as conn:
            events = [
                r["event_type"] for r in conn.execute(
                    "SELECT event_type FROM system_events "
                    "WHERE event_type = 'untraceable_trades'",
                )
            ]
        assert events, "expected an untraceable_trades system event"

    def test_traceable_trades_produce_no_warning(self, pipe, tmp_db):
        run_pipeline_cycle(CapTraderConfig(), paper=True)

        with get_db() as conn:
            rows = conn.execute(
                "SELECT COUNT(*) AS n FROM system_events "
                "WHERE event_type = 'untraceable_trades'",
            ).fetchone()
        assert rows["n"] == 0

    def test_unconfirmed_orders_reconciled_every_cycle(self, pipe, tmp_db):
        run_pipeline_cycle(CapTraderConfig(), paper=True)

        pipe.unconfirmed.assert_called_once()

    def test_reconciler_failure_does_not_crash_cycle(self, pipe, tmp_db):
        pipe.unconfirmed.side_effect = Exception("broker error")

        result = run_pipeline_cycle(CapTraderConfig(), paper=True)

        assert result.status in ("completed", "completed_with_errors")
        assert any("unconfirmed_reconcile" in e for e in result.errors)


class TestExecutionKillSwitch:
    """execution.enabled gates Steps 1-5 (CH-048); monitoring continues.

    Step 4 joined Step 5 under this gate in CH-040; before that the Claude call
    was paid for and its verdict then discarded. CH-048 then took Steps 1-3
    under it too, so with the flag off nothing but Steps 6-7 runs. Steps 1-3
    are still ungated in the OTHER blocked state — flag on, authorization
    marker absent — where screening runs and only entries stop.

    (This sentence read "Steps 1-3 and 6-7 are ungated" until 2026-10-19, two
    gate moves after it was true, and was corrected once before by CH-040's
    own review. Steps 6-7 are the part that is never gated.)

    The switch exists so the operator can stop opening new positions without
    stopping the pipeline (strategy review 2026-08-01). It is deliberately one
    global gate: a per-signal variant would be a D3 VIP-bypass in reverse.
    """

    @staticmethod
    def _config(*, enabled: bool) -> CapTraderConfig:
        config = CapTraderConfig()
        config.execution.enabled = enabled
        return config

    def test_execution_disabled_skips_order_placement(self, pipe, tmp_db):
        run_pipeline_cycle(self._config(enabled=False), paper=True)

        pipe.exec.assert_not_called()
        pipe.risk.assert_not_called()

    def test_execution_disabled_still_monitors_stops_and_reflections(
        self, pipe, tmp_db,
    ):
        """Existing positions must stay protected while entries are paused."""
        result = run_pipeline_cycle(self._config(enabled=False), paper=True)

        pipe.check_stops.assert_called_once()
        pipe.proc_closed.assert_called_once()
        assert result.status == "completed"
        assert result.errors == []

    def test_execution_disabled_stops_screening_entirely(self, pipe, tmp_db):
        """CH-048 REVERSES what this test used to assert, deliberately.

        It read "Steps 1-3 keep producing data — only Step 4 and placement
        stop", on the reasoning that a continuous signal series is what CH-032
        condition 6 protects and a future strategy review would want no hole
        in it.

        That reasoning was retired by the operator on 2026-10-17. Conditions 6
        and 8 protect the archive that **exists** — 115,207 rows, 2015-2026,
        verified under CH-039 — and neither requires the series to keep
        growing. What the old behaviour actually bought was 142 signals stored
        in October 2026 alone, screened with Quiver and Alpaca quota, for a
        program closed on 2026-09-02 and tradeable by nothing.

        The series ends here by decision, not by accident. Steps 6-7 still run
        (the next test), because the remaining position's stop detection and
        its Layer 2 reflection are CH-032 conditions 3 and 4.

        Neuter: change `scanning` back to `not trading_halted`.
        -> this test goes red.
        """
        signal = CongressSignal(
            ticker="MSFT",
            politician_name="Test",
            transaction_type="Purchase",
            # Clears the convergence gate, which runs for real at its Pydantic
            # default (enforce_convergence=True, min_count=2).
            convergence_count=2,
        )
        pipe.filter.return_value = [signal]
        pipe.convergence.return_value = [signal]
        pipe.bars.return_value = None

        run_pipeline_cycle(self._config(enabled=False), paper=True)

        pipe.congress_fetch.assert_not_called()   # Step 1
        pipe.quality_gate.assert_not_called()     # Step 2
        pipe.congress_store.assert_not_called()   # Step 2's write
        pipe.bars.assert_not_called()             # Step 3

    @staticmethod
    def _signal_through_to_step_4(pipe):
        """Wire the mocks so one candidate reaches the Claude stage."""
        signal = CongressSignal(
            ticker="MSFT",
            politician_name="Test",
            transaction_type="Purchase",
            convergence_count=2,
        )
        pipe.filter.return_value = [signal]
        pipe.convergence.return_value = [signal]
        pipe.bars.return_value = SimpleNamespace(empty=False)
        pipe.tech.return_value = SimpleNamespace(all_passed=True, ticker="MSFT")

    def test_blocked_entries_do_not_reach_claude(self, pipe, tmp_db):
        """CH-040. The closed program must not pay to form opinions.

        The gate used to be evaluated in Step 5, *after* Step 4 had already
        spent the calls. Measured on the live DB: 53 Opus calls between
        2026-09-03 and 2026-10-16, 17 of them returning BUY, every one
        discarded by Step 5 — on a program CH-032 closed on 09-02.

        **Retargeted by CH-048 onto the one state where it still bites.**
        With `enabled=false` the whole scan now stops, so Claude is unreachable
        for a reason that has nothing to do with CH-040's gate and this test
        would have passed vacuously. The state that still exercises the gate is
        `enabled=true` with **no authorization marker** — a misconfigured
        program rather than a closed one, where Steps 1-3 deliberately still
        run and Step 4 must not.

        Neuter: move the `entries_blocked` block back below Step 4 and restore
        `if scanning:` on Step 4.  -> this test goes red.
        """
        self._signal_through_to_step_4(pipe)

        # enabled=true, and the `execution_authorized` fixture is NOT used.
        run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.tech.assert_called_once()      # Step 3 ran: the signal qualified
        pipe.claude.assert_not_called()     # Step 4 did not

    def test_missing_anthropic_key_places_no_order(
        self, pipe, tmp_db, execution_authorized,
    ):
        """CH-049's fail-safe claim, tested rather than asserted.

        The ledger first claimed `anthropic.Anthropic()` raises when the key is
        absent. It does not — measured: it constructs fine and raises
        `TypeError` from header validation at *request* time. That `TypeError`
        is not in `call_claude`'s `except` tuple, so it propagates out of
        `evaluate_signal` and is caught by Step 4's `except Exception`. The
        conclusion (zero orders) held; the stated mechanism did not, so the
        route is pinned here.

        Note the real side effects of this path, which the `None` story hid:
        no `claude_logs` row is written, and the exception ends the whole
        candidate loop rather than skipping one candidate.

        Neuter: narrow Step 4's `except Exception` to `except ValueError`
        -> the TypeError escapes and this test goes red.
        """
        self._signal_through_to_step_4(pipe)
        pipe.claude.side_effect = TypeError(
            "Could not resolve authentication method. Expected api_key to be set."
        )

        result = run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.exec.assert_not_called()
        assert any("claude_eval" in e for e in result.errors)

    def test_invalid_anthropic_key_places_no_order(
        self, pipe, tmp_db, execution_authorized,
    ):
        """The other Anthropic failure: key present but rejected.

        A 401 is an `APIStatusError`, which `call_claude` *does* catch, so
        `evaluate_signal` returns `None` and the pipeline appends nothing to
        `buy_decisions`. Different route from the missing-key case above, same
        outcome, and both are now pinned because CH-049 conflated them.
        """
        self._signal_through_to_step_4(pipe)
        pipe.claude.return_value = None

        run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.claude.assert_called_once()
        pipe.exec.assert_not_called()

    def test_enabled_and_authorized_still_reaches_claude(
        self, pipe, tmp_db, execution_authorized,
    ):
        """The other direction. A gate nothing can pass is as broken as one
        nothing can fail, and CH-040 must not become an off switch for the
        Claude call itself."""
        self._signal_through_to_step_4(pipe)

        run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.claude.assert_called_once()

    def test_blocked_entries_still_monitor_stops(self, pipe, tmp_db):
        """CH-032 conditions 3 and 4: the open position must still be tracked.

        Skipping Step 4 must not touch Steps 6-7. NVDA's fill, `closed_at`,
        `realized_pnl` and the Layer-2 reflection all depend on these running
        every cycle while the program winds down.
        """
        self._signal_through_to_step_4(pipe)

        result = run_pipeline_cycle(self._config(enabled=False), paper=True)

        pipe.claude.assert_not_called()
        pipe.check_stops.assert_called_once()
        pipe.proc_closed.assert_called_once()
        assert result.status == "completed"
        assert result.errors == []

    def test_enabled_and_authorized_reaches_risk_layer(
        self, pipe, tmp_db, execution_authorized,
    ):
        """Guard against the gate silently defaulting closed.

        CH-033 added a second condition; this asserts it is satisfiable, not
        merely restrictive. A gate nothing can pass is as broken as one nothing
        can fail.
        """
        assert CapTraderConfig().execution.enabled is True

        run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.sync.assert_called_once()

    def test_enabled_but_unauthorized_does_not_execute(self, pipe, tmp_db):
        """CH-033: the config flag alone is not sufficient.

        This is the defect `ENFORCEMENT_AND_MEASUREMENT_AUDIT.md` finding 1
        recorded — a bare YAML edit resumed order placement with no review and
        no audit trail, while VISION §7 and CH-032 condition 5 both describe
        this as a governed state. No `execution_authorized` fixture here, so
        the marker is absent exactly as it is in production.
        """
        run_pipeline_cycle(self._config(enabled=True), paper=True)

        # `sync` is the first call inside the execution branch, so it is the
        # assertion that actually bites. Asserting only on `exec`/`risk` would
        # pass vacuously here — the default fixture produces no BUY decisions,
        # so those are uncalled whether the gate holds or not.
        pipe.sync.assert_not_called()
        pipe.exec.assert_not_called()
        pipe.risk.assert_not_called()

    def test_unauthorized_still_monitors_stops(self, pipe, tmp_db):
        """Blocking entries must never strand open positions.

        CH-032 condition 4 requires the service to keep running until the open
        positions close, so the failure mode is "entries off, monitoring on" —
        never a crash and never a silent stop.
        """
        result = run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.check_stops.assert_called_once()
        assert result.status == "completed"

    def test_marker_without_a_change_id_is_rejected(
        self, pipe, tmp_db, execution_authorized,
    ):
        """An unattributed marker is not an audit trail.

        A bare touch-file would reproduce the defect this closes: a state
        anyone can create with no record of who decided it or on what basis.
        """
        execution_authorized.write_text("ok\n")

        run_pipeline_cycle(self._config(enabled=True), paper=True)

        pipe.sync.assert_not_called()
        pipe.exec.assert_not_called()

    # --------------------------------------------------------------
    # What the gate SAYS, not only what it does (2026-10-19).
    #
    # CH-048 hoisted the gate above Step 1 and left the log text where
    # CH-040 had put it. The first production cycles under the new gate
    # printed three lines for one condition, the middle one asserting
    # "Screening and storage (Steps 1-3) ran normally" directly beneath
    # a line saying Steps 1-5 were skipped. Nothing asserted on any of
    # these strings, which is why a false sentence survived a merge.
    #
    # The UNAUTHORIZED branch was already exercised here (see
    # `test_blocked_entries_do_not_reach_claude`) — what was missing was
    # any assertion on its output, where that sentence is true.
    # --------------------------------------------------------------

    @staticmethod
    def _captrader_records(caplog):
        return [r for r in caplog.records if r.name == "captrader"]

    def test_closed_program_never_claims_screening_ran(
        self, pipe, tmp_db, caplog,
    ):
        """The log must not contradict itself two lines apart.

        With the flag off, `scanning` is false and Steps 1-3 never execute,
        so any claim that screening and storage "ran normally" is false. It
        is kept for the UNAUTHORIZED state, where it is true (next test).

        Neuter: drop the `startswith("UNAUTHORIZED")` guard on Step 4's
        skip message, restoring it unconditionally.  -> this test goes red.
        """
        self._signal_through_to_step_4(pipe)

        with caplog.at_level(logging.DEBUG, logger="captrader"):
            run_pipeline_cycle(self._config(enabled=False), paper=True)

        messages = [r.getMessage() for r in self._captrader_records(caplog)]
        assert not [m for m in messages if "ran normally" in m]
        hoisted = [m for m in messages if "Steps 1-5 SKIPPED" in m]
        assert len(hoisted) == 1
        assert "execution.enabled=false" in hoisted[0]

        # Nothing may claim Step 4 happened either. This is what catches the
        # obvious `/simplify` of the gate — collapsing Step 4's outer `if`
        # into one condition sends a closed program into the Claude branch,
        # which logs "Step 4: 0 BUY decisions from Claude".
        assert not [m for m in messages if "Step 4" in m]

    def test_closed_program_logs_the_pause_once(self, pipe, tmp_db, caplog):
        """One standing condition, one line per cycle.

        Steps 1-5, Step 4 and Step 5 each announced the same pause, twice a
        day, two of them with counts that were zero only because nothing
        ran. The hoisted line carries it at WARNING now, so the level does
        not drop when the duplicates go.

        Counted at EVERY level, not just WARNING-and-above: a duplicate
        re-added at INFO is still the same condition announced twice, and a
        `levelno >= WARNING` filter would not see it.

        The level is asserted exactly, not as a floor. Escalating a standing
        condition to ERROR would put it in every error-level sweep, which is
        as wrong as demoting it out of sight.

        Neuter: re-add Step 5's plain-pause `logger.warning`, at any level.
        -> the count becomes 2 and this test goes red.
        """
        self._signal_through_to_step_4(pipe)

        with caplog.at_level(logging.DEBUG, logger="captrader"):
            run_pipeline_cycle(self._config(enabled=False), paper=True)

        pause = [
            r
            for r in self._captrader_records(caplog)
            if "execution.enabled=false" in r.getMessage()
        ]
        assert len(pause) == 1, [r.getMessage() for r in pause]
        assert pause[0].levelno == logging.WARNING
        assert "Steps 1-5 SKIPPED" in pause[0].getMessage()

        # The body carries the reasoning an operator reads, so it is pinned
        # too — gutting the message to its header alone used to stay green.
        message = pause[0].getMessage()
        assert "No Quiver or Alpaca quota is spent" in message
        assert "Steps 6-7 still run" in message

    def test_unauthorized_entries_keep_the_loud_path(
        self, pipe, tmp_db, caplog,
    ):
        """A misconfigured program is not a closed one.

        `enabled=true` with no authorization marker means Steps 1-3 really
        did run and the funnel is real, so the Step 4 line keeps its
        "ran normally" sentence and Step 5 keeps its per-cycle ERROR. This
        state should stay noisy until someone fixes it.

        Neuter: extend the closed-program silencing to this branch — gate
        Step 4's message on nothing, or drop the Step 5 ERROR.
        -> this test goes red.
        """
        self._signal_through_to_step_4(pipe)

        # No `execution_authorized` fixture: the marker is absent, exactly as
        # it is in production.
        with caplog.at_level(logging.DEBUG, logger="captrader"):
            run_pipeline_cycle(self._config(enabled=True), paper=True)

        records = self._captrader_records(caplog)
        step4 = [r for r in records if "Step 4 SKIPPED" in r.getMessage()]
        assert len(step4) == 1
        assert "ran normally" in step4[0].getMessage()
        assert "UNAUTHORIZED" in step4[0].getMessage()

        blocked = [r for r in records if "Step 5 BLOCKED" in r.getMessage()]
        assert len(blocked) == 1
        assert blocked[0].levelno == logging.ERROR

        # The sentence is only true because screening actually happened.
        pipe.congress_fetch.assert_called_once()
        # `sync` is the first call inside the execution branch, so it is the
        # assertion that bites here. `exec`/`risk` would pass vacuously — the
        # default fixture produces no BUY decisions, so they are uncalled
        # whether the gate holds or not (see
        # `test_enabled_but_unauthorized_does_not_execute`).
        pipe.sync.assert_not_called()

    def test_an_unrecognised_block_reason_is_never_silent(
        self, pipe, tmp_db, caplog, monkeypatch,
    ):
        """Entries blocked and nobody told is the one outcome worth a line.

        The hoisted `Steps 1-5 SKIPPED` line fires only for `ENTRIES_OFF`,
        and Steps 4/5 decide from the same named constants. A reason a future
        gate adds and forgets to name must therefore fall through to being
        **logged**, not to silence — the direction a missing case has to fail
        in. Before this, Step 5's `else:` arm was that catch-all and the
        first version of this change deleted it.

        Simulated by handing `_entry_block_reason` a value this module has
        no constant for — which is why that gate is a function.

        Neuter: delete Step 5's `elif entries_blocked != ENTRIES_OFF` arm.
        -> this test goes red.
        """
        monkeypatch.setattr(
            "core.pipeline._entry_block_reason",
            lambda config: "KILL_SWITCH=engaged",
        )
        self._signal_through_to_step_4(pipe)

        with caplog.at_level(logging.DEBUG, logger="captrader"):
            run_pipeline_cycle(self._config(enabled=True), paper=True)

        spoken = [
            r
            for r in self._captrader_records(caplog)
            if "KILL_SWITCH=engaged" in r.getMessage()
            and r.levelno >= logging.WARNING
        ]
        assert spoken, [r.getMessage() for r in self._captrader_records(caplog)]

        # Still blocked, and still blocked for the right reason.
        pipe.sync.assert_not_called()
        pipe.exec.assert_not_called()

    def test_the_gate_flip_is_recorded_in_system_events(
        self, pipe, tmp_db, execution_authorized,
    ):
        """The only durable record that the entry gate moved.

        `_log_execution_pause_transition()` writes `execution_paused` /
        `execution_resumed` on change only, and it sits directly below the
        block this change rewrote. Two neuterings of it — deleting the call,
        or slipping it one level deeper into the UNAUTHORIZED branch — used
        to walk through the whole suite green, because nothing read the row
        it writes. Critical Rule 3: every step logged.

        Three cycles: a closed program records the baseline silently, a
        second closed cycle writes nothing (the state, not the scan), and a
        flip to authorized entries writes exactly one `execution_resumed`.

        Neuter: delete `_log_execution_pause_transition(paused=True)`, or
        move it inside the UNAUTHORIZED branch.  -> this test goes red,
        because the baseline is never recorded and the flip reads as one.
        """
        run_pipeline_cycle(self._config(enabled=False), paper=True)
        run_pipeline_cycle(self._config(enabled=False), paper=True)

        with get_db() as conn:
            rows = [
                r["event_type"] for r in conn.execute(
                    "SELECT event_type FROM system_events "
                    "WHERE event_type IN ('execution_paused', 'execution_resumed')",
                )
            ]
        assert rows == [], f"baseline must be silent, got {rows}"

        run_pipeline_cycle(self._config(enabled=True), paper=True)

        with get_db() as conn:
            rows = [
                r["event_type"] for r in conn.execute(
                    "SELECT event_type FROM system_events "
                    "WHERE event_type IN ('execution_paused', 'execution_resumed')",
                )
            ]
        assert rows == ["execution_resumed"], rows


class TestStopHealthReportingInStepSix:
    """CH-050 — the health record read at Step 6 has to reach the operator and
    the event log, and one undeliverable push must not drop the rest."""

    _RECORD = {
        "ticker": "NVDA",
        "trade_id": 7,
        "stop_order_id": "00000000-0000-4000-8000-000000000001",
        "broker_status": "OrderStatus.EXPIRED",
        "outcome": "not_protecting",
        "stop_price": 206.8645,
        "hwm": 243.37,
        "expires_at": None,
        "days_left": None,
    }

    def _emit(self, *records):
        """Model check_stop_orders filling the out-parameter it was handed."""

        def side_effect(paper, health_out=None):
            if health_out is not None:
                health_out.extend(records)
            return []

        return side_effect

    def _events(self, event_type="stop_health_reported"):
        with get_db() as conn:
            rows = conn.execute(
                "SELECT details FROM system_events WHERE event_type = ?",
                (event_type,),
            ).fetchall()
        return [r["details"] for r in rows]

    def test_a_health_record_reaches_the_operator_and_the_event_log(self, pipe, tmp_db):
        pipe.check_stops.side_effect = self._emit(self._RECORD)

        with patch("monitoring.notify.alert_stop_unhealthy", return_value="sent") as push:
            run_pipeline_cycle(CapTraderConfig(), paper=True)

        assert push.call_count == 1
        assert push.call_args[0][0]["trade_id"] == 7
        events = self._events()
        assert len(events) == 1
        assert "trade_id=7" in events[0]
        assert "not_protecting" in events[0]
        assert "push sent" in events[0]

    @pytest.mark.parametrize("delivery", ["throttled", "undelivered"])
    def test_the_row_distinguishes_throttled_from_undelivered(
        self, pipe, tmp_db, delivery
    ):
        """Two cycles a market day against a 12h throttle: a bool would make
        half of all rows in a sustained condition claim the operator was never
        reached."""
        pipe.check_stops.side_effect = self._emit(self._RECORD)

        with patch("monitoring.notify.alert_stop_unhealthy", return_value=delivery):
            run_pipeline_cycle(CapTraderConfig(), paper=True)

        assert f"push {delivery}" in self._events()[0]

    def test_one_failing_push_does_not_drop_the_rest(self, pipe, tmp_db):
        second = {**self._RECORD, "trade_id": 8, "ticker": "MRVL"}
        pipe.check_stops.side_effect = self._emit(self._RECORD, second)

        with patch(
            "monitoring.notify.alert_stop_unhealthy",
            side_effect=[RuntimeError("telegram down"), "sent"],
        ) as push:
            result = run_pipeline_cycle(CapTraderConfig(), paper=True)

        assert push.call_count == 2
        events = self._events()
        assert len(events) == 2, events
        assert any("trade_id=8" in e for e in events)
        assert any("stop_health_alert" in e for e in result.errors)

    def test_the_durable_row_survives_a_raising_pusher(self, pipe, tmp_db):
        """The push runs first, so the row must be written outside its guard."""
        pipe.check_stops.side_effect = self._emit(self._RECORD)

        with patch(
            "monitoring.notify.alert_stop_unhealthy",
            side_effect=RuntimeError("formatting bug"),
        ):
            run_pipeline_cycle(CapTraderConfig(), paper=True)

        events = self._events()
        assert len(events) == 1
        assert "push alert raised" in events[0]

    def test_the_step_states_the_count_even_when_everything_is_healthy(
        self, pipe, tmp_db, caplog
    ):
        """Silence on the healthy path leaves no evidence the check ran."""
        with caplog.at_level(logging.INFO, logger="captrader"):
            run_pipeline_cycle(CapTraderConfig(), paper=True)

        step6 = [r.getMessage() for r in caplog.records if "Step 6:" in r.getMessage()]
        assert step6, "Step 6 produced no line at all"
        assert "stop record(s) needing attention" in step6[0], step6
        assert "0 stop record(s)" in step6[0], step6
        assert self._events() == []
