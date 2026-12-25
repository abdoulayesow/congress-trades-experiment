# SURVEY-002: Trade Table Consumers

## 3.1 The consumer table

| # | `file:line` | Function | Table + the actual `WHERE` clause, quoted | What the result is used for | Verdict |
|---|---|---|---|---|---|
| 1 | `ai/reflection.py:32` | `_hydrate_trade_rows` calling `get_trades_by_ticker` | `trades` + `"WHERE t.ticker = ?"` | Fetching historical context for Claude to read before sizing a new trade. | **CONTAMINATED** |
| 2 | `ai/reflection.py:41` | `_hydrate_trade_rows` calling `get_trades_by_politician` | `trades` + `"WHERE s.politician_name = ?"` | Fetching historical context for a politician. | **SAFE** |
| 3 | `core/pipeline.py:437` | `count_trades_this_week` | `trades` + `"WHERE status != ? AND (opened_at >= ? OR (status = ? AND created_at >= ?))"` | Enforcing `max_trades_per_week` risk cap. | **CONTAMINATED** |
| 4 | `execution/position_tracker.py:464` | `retry_missing_stops` calling `get_trades_missing_stops` | `trades` + `"WHERE status IN (?, ?, ?) AND (alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = '')"` | Placing a trailing stop on open positions missing one. | **CONTAMINATED** |
| 5 | `core/pipeline.py:144` | `count_untraceable_trades` | `trades` + `"WHERE claude_log_id IS NULL AND status IN (?, ?, ?)"` | Asserting every open position has a linked Claude log (Critical Rule 3). | **CONTAMINATED** |
| 6 | `execution/position_tracker.py:369` | `reconcile_unconfirmed_orders` calling `get_unconfirmed_trades` | `trades` + `"WHERE status IN (?, ?) AND alpaca_order_id IS NOT NULL"` | Resolving timed-out broker orders. | **SAFE** |
| 7 | `core/pipeline.py:440` | `calculate_open_position_risks` calling `get_open_trades` | `trades` + `"WHERE status IN (?, ?, ?)"` | Calculating portfolio heat for the risk engine cap. | **CONTAMINATED** |
| 8 | `execution/position_tracker.py:142` | `reconcile_positions` calling `get_open_trades` | `trades` + `"WHERE status IN (?, ?, ?)"` | Comparing DB positions to broker positions for discrepancy alerts. | **SAFE** |
| 9 | `execution/position_tracker.py:216` | `detect_orphan_stops` calling `get_open_trades` | `trades` + `"WHERE status IN (?, ?, ?)"` | Finding broker trailing stops that have no matching DB trade. | **SAFE** |
| 10 | `execution/position_tracker.py:537` | `check_stop_orders` calling `get_open_trades` | `trades` + `"WHERE status IN (?, ?, ?)"` | Checking if stops filled to trigger position closing and reflection. | **SAFE** |
| 11 | `execution/position_tracker.py:593` | `process_closed_positions` calling `get_trade_by_id` | `trades` + `"WHERE id = ?"` | Hydrating trade rows when checking filled stops. | **SAFE** |
| 12 | `ai/post_trade_reflection.py:33` | `generate_post_trade_reflection` calling `get_trade_with_context` | `trades` + `"WHERE t.id = ?"` | Generating a post-trade reflection after a position closes. | **CONTAMINATED** |
| 13 | `ai/weekly_reflection.py:81` | `gather_weekly_data` calling `get_weekly_trades` | `trades` + `"WHERE created_at >= ?"` | Generating the weekly summary string for Claude. | **CONTAMINATED** |
| 14 | `ai/weekly_reflection.py:91` | `gather_weekly_data` calling `get_open_position_count` | `trades` + `"WHERE status IN (?, ?, ?)"` | Sending the number of open positions to Claude's weekly summary. | **CONTAMINATED** |
| 15 | `scripts/push_state.py:110` | `_build_recent_fills` calling `get_trades_since` | `trades` + `"WHERE created_at >= ?"` | Dashboard display of recent fills. | **SAFE** |
| 16 | `scripts/push_state.py:143` | `_build_gate_b` calling `count_completed_cycles` | `trades` + `"WHERE status = 'closed' AND realized_pnl IS NOT NULL"` | Evaluating Gate B condition (target number of completed cycles). | **CONTAMINATED** |

**Note on SAFE verdicts:**
- `get_trades_by_politician` is SAFE because a trend row will not have a `politician_name` that matches a real congressperson.
- `reconcile_unconfirmed_orders`, `reconcile_positions`, `detect_orphan_stops`, `check_stop_orders`, and `process_closed_positions` are SAFE because their logic (resolving unconfirmed trades, finding discrepancies, matching stops, closing trades) applies universally and correctly to any valid trade row, regardless of the originating program.
- `_build_recent_fills` is SAFE because the dashboard is meant to mirror all system state.

## 3.2 Concrete failure, per contaminated consumer

- **`get_trades_by_ticker`**: Claude would read a Trend program SPY trade as historical context for a Congressional SPY signal, hallucinating a false track record for the congress thesis.
- **`count_trades_this_week`**: A trend trade would consume one of the allowed weekly trades, prematurely halting the congress program.
- **`get_trades_missing_stops`**: `retry_missing_stops` would autonomously place a new trailing stop on the trend position, overriding its existing broker-side stop.
- **`count_untraceable_trades`**: Because trend trades skip Claude, they lack a `claude_log_id`, causing the detector to log a Critical Rule 3 breach at ERROR every cycle.
- **`calculate_open_position_risks`**: The trend position's risk would be added to portfolio heat, prematurely blocking new congress entries.
- **`generate_post_trade_reflection`**: A closed trend trade would trigger a post-trade reflection that fails to find Claude reasoning and logs an ERROR.
- **`get_weekly_trades`**: The trend trades would be fed into the Layer 3 Claude prompt, contaminating the weekly meta-reflection with non-congressional data.
- **`get_open_position_count`**: The count of open positions in the Layer 3 Claude prompt would be inflated by trend positions.
- **`count_completed_cycles`**: Addressed in 3.3.

## 3.3 Measurement integrity

- **Location:** `data/database.py:981` (`count_completed_cycles()`).
- **Exact query:** `"SELECT COUNT(*) AS cnt FROM trades WHERE status = 'closed' AND realized_pnl IS NOT NULL"`
- **Would a trend-program position closing increment it?** Yes.
- **What is it used for?** It is used in `scripts/push_state.py:143` to determine if Gate B has been cleared (`completed >= GATE_B_REQUIRED`), which updates the phase label on the dashboard and tracks the condition keeping the service running.
- **Does anything in the benchmark / performance comparison path read the same rows?** Yes, `get_weekly_trades` reads `realized_pnl` to compute the weekly sum fed into the weekly reflection (`ai/weekly_reflection.py:90`), and `get_equity_history` tracks the resulting overall portfolio value.

## 3.4 Broker-truth consumers

- **`detect_unprotected_positions`**: `execution/position_tracker.py:296`
  Proving lines: `execution/position_tracker.py:314` (`positions = client.get_all_positions()`) and `execution/position_tracker.py:319` (`for order in fetch_open_stop_orders(client):`). This function queries the broker directly for both positions and orders, never reading the `trades` table to establish safety coverage.

## 3.5 What you could not determine

No ambiguous consumers were found. All functions querying trade tables were traced to their call sites and definitively classified based on the code's explicit behavior.

---

# LEAD REVIEW — 2026-09-22

The survey above is agy's raw output. It is **not** edited; corrections are
recorded here so the original stays readable as evidence of what a second
model family found independently.

## Confirmed independently

- Row 16 `count_completed_cycles` → `scripts/push_state.py:143`. Re-derived from
  the source by the lead before reading the survey; identical.
- Row 5 `count_untraceable_trades` ERRORs every cycle on a missing
  `claude_log_id`. Matches the CH-036 panel, reached here without sight of it.
- Row 3 `count_trades_this_week`: a trend buy consumes a congressional weekly
  slot.

## Corrections

**C1 — Row 4 is wrong, and wrong usefully.** `get_trades_missing_stops`
(`data/database.py:409`) matches only
`alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = ''`. Under D-B option
(ii) the trend position carries a stop at entry, so a row that records its stop
id never matches and `retry_missing_stops` does not fire. Verdict should be
**DEPENDS**. The dependency is the design constraint: *the trades row must carry
`alpaca_stop_order_id` before the next scan window opens*, or the retry path
places a second stop on a position that already has one. The survey was written
without knowledge of option (ii) — deliberately — so the error is a product of
the blind, not of the reading.

**C2 — §3.5 is false.** "No ambiguous consumers were found" is contradicted by
the survey's own Assumptions section, which records two verdicts decided on
judgement rather than on code. Rows 2 and 4 are both DEPENDS. This is the
`FINAL_RETROSPECTIVE` defect class exactly: a confident summary line the body
does not support.

**C3 — §3.4 is incomplete, in the place it most matters.** It names one
broker-truth consumer and omits `_enforce_stop_coverage`
(`core/pipeline.py:58`), whose docstring states the property outright:
*"Coverage is checked broker-truth against broker-truth (positions vs open
orders), so a wrong DB row cannot hide a naked position."* That function is the
reason D-B option (i) was rejected. A survey about database contamination that
misses it understates the strongest argument in the record.

**C4 — Row 2 rests on an unmade decision.** SAFE assumes a trend row carries no
`politician_name`. No schema decision exists yet. DEPENDS.

## Not a correction

16 call sites here against the CH-037 panel's 13 consumers. The figures are not
comparable — agy counted call sites and two rows are the same function. Nothing
in the panel's map is missing here, and nothing here is missing from the
panel's. That is the point of running a second model family.
