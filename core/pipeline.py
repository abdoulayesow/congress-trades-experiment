"""Pipeline orchestrator — runs the full trading cycle.

Each step calls existing module functions. Steps are isolated:
if one fails, the error is logged and the pipeline continues.
"""

import logging
from datetime import datetime, timezone

from core.config import CapTraderConfig
from core.models import CycleResult, DrawdownLevel, TradeStatus
from strategy.phase_gate import authorizing_change_id, validate_execution_authorization

logger = logging.getLogger("captrader")

# The two reasons the entry gate can produce, named once. Steps 4 and 5 decide
# what to log by comparing against these, so a reason the gate adds later and
# forgets to name here falls through to being **logged**, never to silence —
# which is the direction a missing case has to fail in. Dispatching on a bare
# prefix of display text was how a third reason could have gone unlogged.
ENTRIES_OFF = "execution.enabled=false"
UNAUTHORIZED_PREFIX = "UNAUTHORIZED — "


def _entry_block_reason(config) -> str | None:
    """Why entries are blocked this cycle, or `None` if they are not.

    One global gate, evaluated once per cycle. Never per-signal: a per-signal
    variant would be a D3 VIP-bypass in reverse.

    CH-033: the config flag is necessary but not sufficient. `enabled=true`
    additionally requires a recorded governance authorization, because before
    this a bare YAML edit could resume order placement with no review and no
    audit trail — while VISION §7 and CH-032 condition 5 both describe this as
    a governed state. VISION wins on precedence over `config.yaml`.

    A function rather than inline code so a test can hand the pipeline a
    reason this module does not recognise, and prove such a reason is logged
    rather than silently swallowed.
    """
    if not config.execution.enabled:
        return ENTRIES_OFF
    unauthorized = validate_execution_authorization()
    if unauthorized:
        return UNAUTHORIZED_PREFIX + "; ".join(unauthorized)
    return None


def _generate_cycle_id() -> str:
    """Generate a unique cycle ID from the current UTC timestamp."""
    return datetime.now(timezone.utc).strftime("cycle-%Y%m%d-%H%M%S")


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


_EXECUTION_PAUSED_STATE_KEY = "execution_paused"


def _log_execution_pause_transition(paused: bool) -> None:
    """Write a system_events row only when the entry gate actually flips.

    Turning entries back ON is the risk-adding move and is the one that most
    deserves an audit trail, so both directions are recorded — but only on
    change, never once per scan.
    """
    from data.database import get_system_state, log_system_event, set_system_state

    try:
        previous = get_system_state(_EXECUTION_PAUSED_STATE_KEY)
        current = "1" if paused else "0"
        if previous is None:
            # First observation on a fresh DB — record the baseline silently.
            # Emitting "resumed" here would plant a false "entries were turned
            # back on" line in the audit trail this function exists to keep honest.
            set_system_state(_EXECUTION_PAUSED_STATE_KEY, current)
            return
        if previous == current:
            return
        set_system_state(_EXECUTION_PAUSED_STATE_KEY, current)
        log_system_event(
            "execution_paused" if paused else "execution_resumed",
            "execution.enabled -> " + ("false" if paused else "true"),
        )
    except Exception as e:
        logger.warning("Could not record execution-gate transition: %s", e)


def _enforce_stop_coverage(
    paper: bool,
    config: CapTraderConfig,
    result: CycleResult,
) -> bool:
    """Step 0.5 — resolve unknown orders, then assert every position is protected.

    Runs EVERY cycle, not just at startup. reconcile_positions used to be called
    only from main.py, so during the 18 days IBP sat unprotected the one detector
    that could have seen it executed zero times.

    Coverage is checked broker-truth against broker-truth (positions vs open
    orders), so a wrong DB row cannot hide a naked position.

    Returns True if new entries must be halted for this cycle — a system that
    cannot account for the risk it already carries has no business adding more.
    """
    from data.database import count_untraceable_trades, log_system_event
    from execution.position_tracker import (
        detect_unprotected_positions,
        reconcile_unconfirmed_orders,
        retry_missing_stops,
    )
    from monitoring import notify
    from monitoring.console import alert_unprotected_positions

    halt = False

    try:
        for outcome in reconcile_unconfirmed_orders(paper, config.execution):
            log_system_event(
                "unconfirmed_resolved",
                f"{outcome['ticker']} trade_id={outcome['trade_id']}: "
                f"{outcome['resolution']} — {outcome['detail']}",
            )
            if outcome["resolution"] in ("still_open", "unreachable"):
                notify.alert_unconfirmed_unresolved(outcome)
            elif outcome["resolution"] == "filled" and not outcome["stop_placed"]:
                notify.alert_stop_placement_failed(
                    outcome["ticker"], outcome["trade_id"],
                )
    except Exception as e:
        logger.error("Step 0.5 (unconfirmed reconciliation) failed: %s", e)
        result.errors.append(f"unconfirmed_reconcile: {e}")

    try:
        for retry in retry_missing_stops(paper, config.execution):
            log_system_event(
                "stop_retry",
                f"{retry['ticker']} trade_id={retry['trade_id']}: "
                f"stop_placed={retry['stop_placed']}",
            )
            if not retry["stop_placed"]:
                notify.alert_stop_placement_failed(retry["ticker"], retry["trade_id"])
    except Exception as e:
        logger.error("Step 0.5 (stop retry) failed: %s", e)
        result.errors.append(f"stop_retry: {e}")

    try:
        unprotected = detect_unprotected_positions(paper)
        if unprotected:
            detail = ", ".join(
                f"{u['ticker']} ({u['uncovered_qty']} of {u['position_qty']} sh)"
                for u in unprotected
            )
            logger.error(
                "HALTING NEW ENTRIES — %d unprotected position(s): %s",
                len(unprotected), detail,
            )
            log_system_event("unprotected_positions", detail)
            alert_unprotected_positions(unprotected)
            notify.alert_unprotected(unprotected)
            result.errors.append(f"unprotected_positions: {detail}")
            halt = True
    except Exception as e:
        # Fail closed: if coverage cannot be established, do not open more risk.
        logger.error(
            "Step 0.5 (stop coverage) failed — halting new entries (fail-safe): %s", e,
        )
        result.errors.append(f"stop_coverage: {e}")
        halt = True

    # Traceability is asserted here rather than only at position close, which
    # fires a handful of times a year. Reported, not halted: a broken decision
    # chain corrupts the evidence, it does not endanger capital.
    try:
        untraceable = count_untraceable_trades()
        if untraceable:
            logger.error(
                "TRACEABILITY: %d live trade(s) have no linked Claude decision "
                "(claude_log_id IS NULL) — Critical Rule 3 breach.",
                untraceable,
            )
            log_system_event(
                "untraceable_trades", f"{untraceable} live trade(s) with NULL claude_log_id",
            )
    except Exception as e:
        logger.warning("Traceability check failed: %s", e)

    return halt


def run_pipeline_cycle(config: CapTraderConfig, paper: bool = True) -> CycleResult:
    """Execute one full pipeline cycle.

    Steps run in order. Each step is wrapped in try/except so a failure
    in one step does not prevent subsequent steps from running.
    The pipeline never crashes the scheduler.

    Step 0 checks drawdown level and halts if threshold exceeded.
    Steps 6-7 (stop detection, reflections) always run even during halt.
    """
    from data.congress import fetch_congress_signals, store_signals
    from data.database import (
        count_trades_this_week,
        create_trade,
        get_open_trades,
        log_cycle_end,
        log_cycle_start,
        log_risk_rejection,
        log_system_event,
        update_signal_convergence,
        update_trade_fill,
        update_trade_order_id,
        update_trade_stop,
        update_trade_status,
    )
    from data.market import fetch_historical_bars
    from strategy.screener import (
        apply_convergence_gate,
        apply_politician_quality_gate,
        collapse_per_ticker,
        filter_signals,
        get_politician_record,
        label_convergence,
        label_politician_records,
    )
    from strategy.technical import run_all_filters
    from ai.claude_engine import evaluate_signal
    from strategy.risk_manager import evaluate_trade
    from execution.broker import execute_trade
    from execution.position_tracker import check_stop_orders, process_closed_positions
    from strategy.drawdown import check_drawdown_level, check_tinker_lockout
    from execution.broker import get_account_equity
    from monitoring.console import (
        alert_drawdown_warning,
        alert_drawdown_critical,
        alert_drawdown_halt,
        alert_tinker_lockout,
    )
    # Imported as a module so the delivery channel is visible at each call site:
    # console.* draws a terminal panel, notify.* pushes to the operator's phone.
    from monitoring import notify

    cycle_id = _generate_cycle_id()
    result = CycleResult(cycle_id=cycle_id, started_at=_utc_now_iso())
    log_cycle_start(cycle_id)

    logger.info("Pipeline cycle %s started", cycle_id)

    # ------------------------------------------------------------------
    # Step 0: Drawdown check — halt gate (S9.1)
    # Fail-safe: default to halted. Only allow trading after a successful
    # drawdown check returns a non-halted state (Critical Rule 5).
    # ------------------------------------------------------------------
    trading_halted = True
    equity = None
    try:
        equity = get_account_equity(paper)
        drawdown_status = check_drawdown_level(equity, config.risk)

        if drawdown_status.is_halted:
            alert_drawdown_halt(
                drawdown_status.equity,
                drawdown_status.high_water_mark,
                drawdown_status.drawdown_pct,
            )
            logger.warning(
                "Step 0: Trading HALTED — drawdown %.1f%% (threshold %.1f%%)",
                drawdown_status.drawdown_pct, config.risk.drawdown_halt_pct,
            )
        elif drawdown_status.level == DrawdownLevel.CRITICAL:
            alert_drawdown_critical(
                drawdown_status.equity,
                drawdown_status.high_water_mark,
                drawdown_status.drawdown_pct,
            )
            trading_halted = False
            logger.warning(
                "Step 0: Drawdown CRITICAL at %.1f%%",
                drawdown_status.drawdown_pct,
            )
        elif drawdown_status.level == DrawdownLevel.WARNING:
            alert_drawdown_warning(
                drawdown_status.equity,
                drawdown_status.high_water_mark,
                drawdown_status.drawdown_pct,
            )
            trading_halted = False
            logger.info(
                "Step 0: Drawdown warning at %.1f%%",
                drawdown_status.drawdown_pct,
            )
        else:
            trading_halted = False
            logger.info("Step 0: Drawdown OK (%.1f%%)", drawdown_status.drawdown_pct)
    except Exception as e:
        logger.error("Step 0 (drawdown check) failed — trading halted (fail-safe): %s", e)
        result.errors.append(f"drawdown_check: {e}")

    # Tinker lockout check (reuse equity from drawdown check if available)
    try:
        lockout_equity = equity if equity is not None else get_account_equity(paper)
        lockout = check_tinker_lockout(
            equity=lockout_equity,
            config=config,
        )
        if lockout.is_locked:
            alert_tinker_lockout(lockout.reason, lockout.override_active)
        elif lockout.override_active:
            alert_tinker_lockout(lockout.reason, override_active=True)
    except Exception as e:
        logger.error("Step 0 (tinker lockout) failed: %s", e)
        result.errors.append(f"tinker_lockout: {e}")

    if _enforce_stop_coverage(paper, config, result):
        trading_halted = True

    # ------------------------------------------------------------------
    # The execution gate, hoisted above Step 1 (CH-048; above Step 4 in CH-040)
    # ------------------------------------------------------------------
    # Single global execution gate, evaluated once per cycle. Never per-signal.
    #
    # CH-033: the config flag is necessary but not sufficient. `enabled=true`
    # additionally requires a recorded governance authorization, because before
    # this a bare YAML edit could resume order placement with no review and no
    # audit trail — while VISION §7 and CH-032 condition 5 both describe this as
    # a governed state. VISION wins on precedence over config.yaml.
    entries_blocked = _entry_block_reason(config)

    # CH-048. CH-040 moved this gate above Step 4 so a closed program stopped
    # paying Claude. It left Steps 1-3 running, and recorded why: the signal
    # series is what CH-032 condition 6 protects. Six weeks later that reads
    # differently — conditions 6 and 8 protect the archive that EXISTS
    # (115,207 rows, 2015-2026, verified under CH-039); neither requires the
    # series to keep growing. Meanwhile each cycle spent Quiver and Alpaca
    # quota screening candidates for a program closed on 2026-09-02: 142
    # signals stored in October alone, none of them tradeable by anything.
    #
    # The operator's CH-040 residual said this stays "until the operator
    # decides otherwise". They decided otherwise on 2026-10-17.
    #
    # Steps 6-7 are NOT gated and must never be: the remaining position's
    # stop detection and its Layer 2 reflection are CH-032 conditions 3 and 4,
    # and they are the only reason this service is still up.

    # ------------------------------------------------------------------
    # CORRECTION (2026-10-19). This read "Steps 1-5 are skipped when trading
    # is halted OR entries are blocked", which CH-048 made false in one of the
    # two blocked states: with `enabled: true` and no authorization marker,
    # entries are blocked and Steps 1-3 still run. Steps 1-5 are skipped when
    # trading is halted or the program is switched OFF — see `scanning` below.
    #
    # Steps 6-7 (stop detection, reflections) always run — existing positions
    # and stops remain active per S9.1 acceptance criteria.
    # ------------------------------------------------------------------

    # Gated on the FLAG alone, deliberately — not on `entries_blocked`.
    # `enabled=true` with no authorization marker is a MISCONFIGURED program,
    # not a closed one: entries are correctly blocked and that state should
    # stay noisy, with the funnel still visible in the log, until someone
    # fixes it. A program switched off is the only thing that stops scanning.
    scanning = not trading_halted and config.execution.enabled

    if trading_halted:
        logger.info("Steps 1-5 skipped — trading halted")
    elif entries_blocked == ENTRIES_OFF:
        # Keyed off the same value Steps 4 and 5 compare against, not off the
        # flag directly: when this line and those two decide from different
        # predicates, a reason exists that one of them handles and the others
        # drop in silence.
        #
        # WARNING, not INFO: in this state it is the one line per cycle that
        # says entries are off. Step 5's plain-pause warning used to carry
        # that level and was dropped as a duplicate, so the level moved here
        # with the role.
        logger.warning(
            "Steps 1-5 SKIPPED — %s. No Quiver or Alpaca quota is spent "
            "screening for a program that cannot place an order. The stored "
            "signal series ends here; the archive it protects is unchanged "
            "(CH-032 conditions 6 and 8, verified under CH-039). Steps 6-7 "
            "still run.", entries_blocked,
        )

    # ------------------------------------------------------------------
    # Step 1: Fetch and store congress signals
    # ------------------------------------------------------------------
    raw_signals = []
    if scanning:
        try:
            raw_signals = fetch_congress_signals()
            raw_signals = store_signals(raw_signals)
            result.signals_processed = len(raw_signals)
            logger.info("Step 1: fetched %d congress signals", len(raw_signals))
        except Exception as e:
            logger.error("Step 1 (congress fetch) failed: %s", e)
            result.errors.append(f"congress_fetch: {e}")

    # ------------------------------------------------------------------
    # Step 2: Screen signals (filter + convergence)
    # ------------------------------------------------------------------
    candidates = []
    if scanning:
        try:
            filtered = filter_signals(raw_signals, config.congress)
            candidates = label_convergence(filtered, config.congress.convergence_threshold)
            try:
                for s in candidates:
                    if s.signal_id is not None:
                        update_signal_convergence(s.signal_id, s.convergence_count)
            except Exception as persist_err:
                logger.warning("Failed to persist convergence_count: %s", persist_err)
            candidates = label_politician_records(candidates)
            candidates = apply_politician_quality_gate(
                candidates,
                min_win_rate=config.congress.politician_min_win_rate,
                min_sample_purchases=config.congress.politician_min_sample_purchases,
            )
            if config.congress.enforce_convergence:
                candidates = apply_convergence_gate(
                    candidates, min_count=config.congress.convergence_threshold,
                )
            candidates = collapse_per_ticker(candidates)
            logger.info("Step 2: %d candidates after screening", len(candidates))
        except Exception as e:
            logger.error("Step 2 (screening) failed: %s", e)
            result.errors.append(f"screening: {e}")

    # ------------------------------------------------------------------
    # Step 3: Technical analysis on each candidate
    # ------------------------------------------------------------------
    passed_summaries = []
    if scanning:
        try:
            for signal in candidates:
                df = fetch_historical_bars(signal.ticker)
                if df is None or df.empty:
                    logger.warning("No market data for %s — skipping", signal.ticker)
                    continue

                politician = signal.politician_record or get_politician_record(signal.politician_name)
                summary = run_all_filters(signal, df, config.technical, politician)

                if summary.all_passed:
                    passed_summaries.append(summary)
                else:
                    logger.info("Technical filters rejected %s", signal.ticker)

            logger.info("Step 3: %d signals passed technical filters", len(passed_summaries))
        except Exception as e:
            logger.error("Step 3 (technical) failed: %s", e)
            result.errors.append(f"technical: {e}")


    # ------------------------------------------------------------------
    # Step 4: Claude evaluation on passed signals
    # ------------------------------------------------------------------
    # CH-040: gated on `entries_blocked`, which used to be computed below in
    # Step 5 — after the calls had already been paid for. The congressional
    # program closed 2026-09-02 and nothing it decides can be acted on, yet
    # between 09-03 and 10-16 this step made 53 Opus calls and returned 17
    # BUY verdicts that Step 5 discarded. Asking a closed program's question
    # is not free, and forming a judgment nobody may act on is worse than not
    # forming it: it is the discretion the closure removed, still running.
    #
    # CORRECTION (2026-10-19). This comment used to end "Steps 1-3 are
    # deliberately NOT gated. The screening record stays continuous, so the
    # signal series has no hole in it if the question is ever reopened by a
    # strategy review." That was CH-040's position and CH-048 reversed it the
    # same day: `scanning` above gates Steps 1-3 too, so with the flag off
    # nothing reaches this step at all. The text outlived the gate it
    # described, and so did the log line below it.
    #
    # Silence is for exactly one reason, named: `ENTRIES_OFF`, a CLOSED
    # program, whose single line is already logged above and whose count here
    # is zero because nothing ran. Every other reason is logged — UNAUTHORIZED
    # (a MISCONFIGURED program, flag on and marker absent, where scanning
    # really did run and the funnel is real) and anything a later gate adds.
    #
    # The outer `if` must stay even when its body logs nothing: it is what
    # keeps a closed program out of the `elif` below. Collapsing the two
    # conditions into one would send it into the Claude branch, where an empty
    # `passed_summaries` is the only thing that would stop a call — the gate
    # degrading from the flag to an accident. A test pins that.
    buy_decisions = []
    if not trading_halted and entries_blocked is not None:
        if entries_blocked != ENTRIES_OFF:
            logger.info(
                "Step 4 SKIPPED — %s. %d signal(s) passed technicals and were "
                "not sent to Claude. Screening and storage (Steps 1-3) ran "
                "normally.",
                entries_blocked, len(passed_summaries),
            )
    elif not trading_halted:
        try:
            for summary in passed_summaries:
                evaluation = evaluate_signal(summary, config.claude)
                if evaluation is not None:
                    buy_decisions.append((summary, evaluation))

            logger.info("Step 4: %d BUY decisions from Claude", len(buy_decisions))
        except Exception as e:
            logger.error("Step 4 (Claude evaluation) failed: %s", e)
            result.errors.append(f"claude_eval: {e}")

    # ------------------------------------------------------------------
    # Step 5: Risk check + execution for each BUY
    # ------------------------------------------------------------------
    if not trading_halted and entries_blocked is not None:
        if entries_blocked.startswith(UNAUTHORIZED_PREFIX):
            # Config says trade, governance says no. That disagreement is a
            # real event every time it occurs, not a standing condition, so it
            # is logged at ERROR on every cycle rather than only on transition.
            logger.error(
                "Step 5 BLOCKED — %s. %d candidate(s) not evaluated or executed.",
                entries_blocked, len(passed_summaries),
            )
        elif entries_blocked != ENTRIES_OFF:
            # A reason this code does not recognise. It is not silenced: the
            # hoisted line above only fires for `ENTRIES_OFF`, so without this
            # arm a future gate reason would block entries and say nothing
            # anywhere in the log. Entries are off and no one is told is the
            # one outcome worth a line nobody planned.
            logger.warning(
                "Step 5 SKIPPED — %s. %d candidate(s) not evaluated or "
                "executed. Stop monitoring and reflections continue.",
                entries_blocked, len(passed_summaries),
            )
        # A closed program logs nothing here. The hoisted `Steps 1-5 SKIPPED`
        # line above carries this at WARNING already, and it names the real
        # reason; this line only ever added a candidate count that is zero
        # because the scan it counts never ran.
        #
        # Record the transition, not the state: this branch runs on every cycle
        # for as long as entries are paused, and a system_events row per scan
        # would bury real events under a standing condition.
        _log_execution_pause_transition(paused=True)
    elif not trading_halted:
        logger.warning(
            "Entries are ENABLED and authorized by %s", authorizing_change_id()
        )
        _log_execution_pause_transition(paused=False)
        try:
            # Fetch portfolio state once before the loop
            from execution.position_tracker import sync_positions_from_alpaca
            from strategy.risk_manager import (
                calculate_open_position_risks,
                calculate_portfolio_heat,
                calculate_ticker_exposure,
                resolve_stop_pct,
            )

            # Deliberately re-fetches positions rather than reusing Step 0.5's
            # snapshot: Steps 1-4 run N Claude calls in between, so that
            # snapshot is minutes stale by the time it would size a trade.
            positions = sync_positions_from_alpaca(paper)
            equity_for_risk = equity  # reuse from Step 0 (always set when not halted)
            trades_this_week = count_trades_this_week()
            current_positions = len(positions)
            open_risks = calculate_open_position_risks(
                positions, get_open_trades(), config.risk.trailing_stop_pct,
            )
            current_heat = calculate_portfolio_heat(open_risks, equity_for_risk)
            # Dollar exposure already held per ticker, so the position cap is
            # enforced against the whole holding rather than one order at a time.
            exposure_by_ticker = calculate_ticker_exposure(positions)

            def _consume_capacity() -> None:
                """Advance every in-loop risk counter for one submitted trade.

                Defined once so a filled buy and an unconfirmed one cannot
                account differently. Before this, a batch of trades each
                cleared against pre-cycle heat: on 2026-07-22 the engine
                believed post-trade heat would be 5.90% when the true figure
                was 9.89%, passing the 10% cap by 0.11pp on luck.
                """
                nonlocal current_positions, trades_this_week, current_heat
                current_positions += 1
                trades_this_week += 1
                if equity_for_risk > 0:
                    current_heat += (verdict.risk_amount / equity_for_risk) * 100
                exposure_by_ticker[signal.ticker] = (
                    exposure_by_ticker.get(signal.ticker, 0.0)
                    + verdict.shares * entry_price
                )

            for summary, evaluation in buy_decisions:
                decision = evaluation.decision
                signal = summary.signal
                tech = summary.technical

                entry_price = tech.current_price if tech else 0.0
                if entry_price <= 0:
                    logger.warning("No entry price for %s — skipping execution", signal.ticker)
                    continue

                # Claude proposes; deterministic Python decides what is used.
                stop_pct = resolve_stop_pct(decision.suggested_stop_pct)

                verdict = evaluate_trade(
                    equity=equity_for_risk,
                    entry_price=entry_price,
                    stop_pct=stop_pct,
                    current_positions=current_positions,
                    current_heat_pct=current_heat,
                    trades_this_week=trades_this_week,
                    config=config.risk,
                    existing_ticker_value=exposure_by_ticker.get(signal.ticker, 0.0),
                )

                if not verdict.approved:
                    logger.info(
                        "Risk rejected %s: %s — %s",
                        signal.ticker, verdict.rejection_reason, verdict.rejection_detail,
                    )
                    reason_str = verdict.rejection_reason.value if verdict.rejection_reason else "unknown"
                    log_risk_rejection(
                        signal_id=signal.signal_id,
                        ticker=signal.ticker,
                        rejection_reason=reason_str,
                        rule_violated=reason_str,
                        current_value=verdict.rejection_detail.split("(")[0].strip() if verdict.rejection_detail else "",
                        limit_value=verdict.rejection_detail,
                        details=verdict.rejection_detail,
                    )
                    continue

                # Create trade record before execution
                trade_id = create_trade(
                    signal_id=signal.signal_id,
                    claude_log_id=evaluation.claude_log_id,
                    ticker=signal.ticker,
                    quantity=verdict.shares,
                    entry_price=entry_price,
                    trailing_stop_pct=stop_pct,
                    stop_price=verdict.stop_price,
                    prompt_version=config.claude.decision_prompt_version,
                )

                # Execute via Alpaca. The order id is persisted the instant the
                # order is accepted — before the fill poll — so a timeout leaves
                # a recoverable row rather than an orphaned live order.
                buy_result, stop_result = execute_trade(
                    signal.ticker, verdict.shares, stop_pct, config.execution, paper,
                    on_submitted=lambda order_id, tid=trade_id: update_trade_order_id(
                        tid, order_id,
                    ),
                )

                if buy_result.success:
                    update_trade_fill(
                        trade_id,
                        buy_result.fill_price or entry_price,
                        buy_result.order_id or "",
                        _utc_now_iso(),
                    )
                    result.trades_executed += 1
                    _consume_capacity()

                    if stop_result and stop_result.success:
                        update_trade_stop(trade_id, stop_result.order_id or "")
                    elif stop_result:
                        logger.error(
                            "CRITICAL: Trailing stop FAILED for %s (trade_id=%d). "
                            "Operator must set stop manually!",
                            signal.ticker, trade_id,
                        )
                        log_system_event(
                            "stop_placement_failed",
                            f"{signal.ticker} trade_id={trade_id}: {stop_result.error}",
                        )
                        notify.alert_stop_placement_failed(signal.ticker, trade_id)
                elif buy_result.timed_out:
                    # The order is still live. Do not claim it failed — the
                    # reconciler resolves it against the broker next cycle.
                    # It consumes the SAME capacity as a fill: an order of
                    # unknown outcome may well be live, and letting a timeout
                    # free up heat, a position slot or ticker exposure would
                    # make the timeout a way around the caps.
                    update_trade_status(trade_id, TradeStatus.UNCONFIRMED.value)
                    _consume_capacity()
                    logger.error(
                        "UNCONFIRMED buy for %s (trade_id=%d, order_id=%s): %s. "
                        "Reconciler will resolve against Alpaca.",
                        signal.ticker, trade_id, buy_result.order_id, buy_result.error,
                    )
                else:
                    update_trade_status(trade_id, TradeStatus.FAILED.value)
                    logger.warning(
                        "Buy failed for %s: %s", signal.ticker, buy_result.error,
                    )

            logger.info("Step 5: %d trades executed", result.trades_executed)
        except Exception as e:
            logger.error("Step 5 (execution) failed: %s", e)
            result.errors.append(f"execution: {e}")

    # ------------------------------------------------------------------
    # Step 6: Check for triggered stops
    # ------------------------------------------------------------------
    closed_trades = []
    stop_health: list[dict] = []
    try:
        filled_stops = check_stop_orders(paper, health_out=stop_health)
        closed_trades = process_closed_positions(filled_stops)
        logger.info(
            "Step 6: %d stops triggered, %d stop record(s) needing attention",
            len(closed_trades), len(stop_health),
        )
    except Exception as e:
        logger.error("Step 6 (stop detection) failed: %s", e)
        result.errors.append(f"stop_detection: {e}")

    # CH-050: report what the broker said about each recorded stop that is not
    # protecting. Each record is guarded on its own — one undeliverable push
    # must not drop the rest — and the durable row is written whether or not
    # the push landed. "throttled" and "undelivered" are recorded as the
    # different things they are: with two cycles a market day against a 12h
    # throttle, collapsing them into one bool would make half of all rows in a
    # sustained condition claim the operator was never reached.
    for health in stop_health:
        delivery = "alert raised"
        try:
            delivery = notify.alert_stop_unhealthy(health)
        except Exception as e:
            logger.error(
                "Stop health alert failed for trade_id=%s: %s",
                health.get("trade_id"), e,
            )
            result.errors.append(f"stop_health_alert: {e}")
        try:
            log_system_event(
                "stop_health_reported",
                f"{health.get('ticker')} trade_id={health.get('trade_id')} "
                f"stop={health.get('stop_order_id')}: {health.get('outcome')} "
                f"(broker status {health.get('broker_status')}) "
                f"[push {delivery}]",
            )
        except Exception as e:
            logger.error("Could not record stop health event: %s", e)

    # ------------------------------------------------------------------
    # Step 7: Generate reflections for closed positions
    # ------------------------------------------------------------------
    try:
        if closed_trades:
            from ai.post_trade_reflection import generate_post_trade_reflection
            for trade in closed_trades:
                generate_post_trade_reflection(trade, config.claude)
            logger.info("Step 7: %d reflections generated", len(closed_trades))
        else:
            logger.info("Step 7: no closed positions to reflect on")
    except Exception as e:
        logger.error("Step 7 (reflections) failed: %s", e)
        result.errors.append(f"reflections: {e}")

    # ------------------------------------------------------------------
    # Finalize
    # ------------------------------------------------------------------
    result.ended_at = _utc_now_iso()
    result.status = "completed" if not result.errors else "completed_with_errors"

    log_cycle_end(cycle_id, result.signals_processed, result.trades_executed, result.status)
    logger.info(
        "Pipeline cycle %s finished: %d signals, %d trades, %d errors",
        cycle_id, result.signals_processed, result.trades_executed, len(result.errors),
    )

    # CH-020 — daily equity snapshot + dashboard push. Both run strictly AFTER
    # cycle persistence so any failure here cannot un-do a trade decision.
    # `equity` was fetched at Step 0; reuse it to avoid a second Alpaca round-trip.
    from core.timeutil import et_today_iso
    from data.database import record_equity_snapshot
    from scripts.push_state import push_state_safe
    if equity is not None:
        try:
            record_equity_snapshot(et_today_iso(), equity)
        except Exception:
            logger.warning("equity snapshot failed", exc_info=True)
    push_state_safe(config, reason="cycle_end", equity_override=equity)

    return result


