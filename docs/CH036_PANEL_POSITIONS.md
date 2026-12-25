# CH-036 — panel positions, recorded in full

**Review:** strategy review (T5) on whether execution may be authorized for
the Trend Program (VISION Amendment A2) while the congressional entry path
remains off, and under what conditions.
**Convened:** 2026-09-04, on `docs/CH036_EVIDENCE_PACK.md`.
**Panel:** five independent Opus subagents, each reading the repository
without sight of the others (memory rule `feedback_panel_independence`,
honoured for the first time this month). Trading Expert lead.
**Concluded:** 2026-09-04 21:39 CDT, when the last lens returned.

The Reviewer ruled that a verdict is non-binding *"if the panel's positions
are summarized rather than recorded."* They are therefore recorded here
verbatim, in the order they returned. The ledger entry `CH-036` in
`docs/CHANGE_HYPOTHESIS.md` carries the synthesis and points here.

---

## 🏗️ Architect — returned first

### 1. POSITION
**AUTHORIZE WITH CONDITIONS**

### 2. CONDITIONS
1. The stop-coverage invariant in `core/pipeline.py::_enforce_stop_coverage` → `execution/position_tracker.py::detect_unprotected_positions` must gain an explicit, narrow, bite-tested exemption for trend-program shares before any trend order is placed, and the trend decision must run **outside** the `trading_halted` gate on the sell side.
2. Trend positions must not be written into `trades` as ordinary open rows; either a separate `trend_positions` table or a `program` column on `trades` to which **every** existing consumer (`get_open_trades`, `get_trades_missing_stops`, `count_untraceable_trades`, `reconcile_positions`, `calculate_open_position_risks`) is explicitly scoped, each scoping covered by a test that goes red when the scope is removed.
3. `programs.congress.enabled: true` must require a positive governance authorization of the same shape as CH-033's (`validate_execution_authorization`-style marker naming a CH), not a bare YAML boolean — a hard-off weaker than the gate it replaces is a downgrade of CH-032.
4. `CapTraderConfig.strategy_config_json()` must be extended to cover the `programs` section (and `execution`) so the program switches and `allocation_usd` sit inside the Tinker-Lockout hash and the `config_changes` ledger; today they would not.
5. The month's decision row, with a UNIQUE constraint on the month key, must be written **before** order submission and updated after — S14.2's "restart after the order, before the state write" tests the wrong ordering.
6. `data/market.py::fetch_historical_bars` must be given an explicit `adjustment=` and a lookback sufficient for eleven month-ends (≥ 400 calendar days) before S14.1 is built, and the feed used for SPY closes must be named in the CH and reproduced in the P1 hand computation.
7. This review does **not** authorize the D-E "second systemd unit" branch; `data/database.py::DB_PATH` is a hardcoded constant and marker files are working-directory scoped, so a second instance requires its own CH.
8. `.execution_authorized` must name only the trend implementation CH, and the implementation CH must carry all-five sign-off with the D-D bite test executed and recorded before the marker file is created.

### 3. RATIONALE
**The program fits without a god module, and needs no new dependency.** A `strategy/trend.py` (signal), a thin decision step in `core/pipeline.py`, and reuse of `execution/broker.py::place_market_buy` respects VISION §5's boundaries. Month-end resampling is `pandas`; the bar path exists. The `on_submitted` hook in `place_market_buy` (added after the IBP incident) is exactly the durability primitive idempotency needs. Structurally, this is a small program in an over-built machine.

**But the machine has one global invariant the program violates by construction, and it is load-bearing.** `_enforce_stop_coverage` runs *every* cycle, compares broker positions against broker stop orders, and returns `halt=True` when any position is uncovered. A stopless SPY position (D-B) is uncovered forever. Consequences, all certain: `trading_halted` every cycle, so Steps 1–5 never run again; an ERROR line, a `system_events` row and a `notify.alert_unprotected` Telegram push every cycle, which alone fails P3 ("zero errors"); and — decisively — if the trend decision lives where Step 5 lives, **the program buys SPY and can never sell it**, because its own buy halts the step its sell would run in. That is not a tuning detail; it is a deadlock that endangers the position. VISION §5's new line "the risk engine's account-wide guards apply to it unchanged" is, read literally, the instruction that produces it.

**The second-order collisions are the same shape.** If trend shares are written to `trades`, `retry_missing_stops` will autonomously place a trailing stop on them every cycle — it is deliberately *not* env-gated ("restorative, not destructive") — silently defeating D-B; and `count_untraceable_trades` will report the row as a Critical Rule 3 breach forever, because D-A removes the Claude call the detector requires. If they are *not* written, `reconcile_positions` reports "Position in Alpaca but not in DB: SPY" and `calculate_open_position_risks` falls back to the config stop with "The DB has lost track of a position the broker holds", folding SPY into portfolio heat — so D-C's claim that heat "does not apply to it" is false against the code either way. Program-ownership has to be a first-class column, not a convention.

**The governance asymmetry is the risk I weigh heaviest.** Turning on the trend program means `execution.enabled: true` plus a `.execution_authorized` marker — after which the *only* thing standing between a running tree and revived congressional BUYs is `programs.congress.enabled: false`: a plain YAML boolean, honoured by convention, with no marker, no CH requirement, and (per defect 4) not even visible in the config hash or the `config_changes` audit trail. CH-033 exists precisely because that shape was found to be insufficient once. Re-introducing it for the one switch that could undo CH-032 is the structural error to refuse.

**Estimated structural risk: moderate, and concentrated in the first decision day.** The rule is trivial; the integration is not. Six existing consumers must be scoped, one global invariant exempted, and one idempotency ordering inverted. My honest estimate is three to four days of implementation with a genuine chance of an unnoticed sixth consumer — which is why every scoping in condition 2 needs a neutering test.

### 4. DEFECTS FOUND
1. **`docs/TREND_PROGRAM_AMENDMENT.md` D-H and the evidence pack are factually wrong:** `core/config.py::CapTraderConfig.strategy_config_json()` hashes only `technical`, `risk`, `congress`, `claude`. A new top-level `programs:` section does **not** change `strategy_config_hash()`, so it triggers neither the Tinker Lockout nor `main.py`'s config-change log. This is the FINAL_RETROSPECTIVE §5 pattern exactly — a binding-document claim that fails on first use.
2. **Deadlock (above):** `core/pipeline.py` `_enforce_stop_coverage` + `execution/position_tracker.py::detect_unprotected_positions`. Not mentioned anywhere in the amendment or STORY_MAP §14.
3. **`execution/position_tracker.py::retry_missing_stops`** will place a trailing stop on a trend row, un-gated, defeating D-B; with `trailing_stop_pct` NULL it raises and emits a failure alert every cycle instead.
4. **`data/database.py::count_untraceable_trades`** flags any open trade with NULL `claude_log_id` as a Critical Rule 3 breach — D-A guarantees this fires permanently.
5. **`strategy/risk_manager.py::calculate_open_position_risks`** computes heat from broker positions, so D-C's "heat does not apply" is unimplementable as written.
6. **`data/market.py::fetch_historical_bars`** passes no `adjustment` at all (S14.1 requires `Adjustment.SPLIT`), uses `DataFeed.IEX`, and defaults to `days=200` (~200 trading days ≈ 9.5 months) — insufficient for ten completed month-ends plus the current one, and the wrong tape for reproducing published closes.
7. **S14.2's idempotency criterion tests the wrong ordering** ("restart after the order, before the state write"); the correct design writes the month key first.
8. **D-E's second-instance alternative is unsupported by code:** `data/database.py:18` `DB_PATH` is a module constant with no env override, and `.execution_authorized` / `.live_confirmed` are CWD-relative, so two instances in one tree share both markers and one `equity_hwm`.
9. **`main.py` calls `record_first_live_trade()` at live *startup*, not at the first live order** — §7's L2 silence clock would start early and measure the wrong thing.
10. **`core/scheduler.py::is_market_day` uses `date.today()` (host-local)** while cron runs in ET; the "first cycle of a new calendar month" boundary should use `core/timeutil.et_today_iso()`.

### 5. WHAT WOULD FLIP MY VOTE
A DECLINE if condition 3 is rejected — I will not authorize a state in which the congressional hard-off is a weaker gate than the one CH-033 built. Also DECLINE if conditions 1 and 2 are deferred to "the implementation CH will handle it", since the deadlock in defect 2 is a design decision, not an implementation detail, and it is the one that would place a position the system cannot exit.

---

## 📈 Trading Expert (lead) — returned second

### 1. POSITION
**AUTHORIZE WITH CONDITIONS.**

### 2. CONDITIONS
1. The implementation CH must resolve the stop-coverage collision before any order: a deliberately stop-less program position must be excluded from `detect_unprotected_positions`' halt path by explicit program attribution, not by weakening the detector, and a bite test must prove a genuinely naked congressional position still halts.
2. The drawdown halt must be made asymmetric for this program in code: an active halt (`halt_active=true`) blocks OUT→IN buys and must never block or defer an IN→OUT sell.
3. The trend decision step must be placed outside the `trading_halted` gate that skips Steps 1–5, with a written statement in the CH of exactly which of Steps 0/0.5/1–5/6–7 it sits in and what each gate does to each side of the transition.
4. The SPY ticker must be a module-level constant, never a `config.yaml` key, so the program cannot become a general "buy any ticker with no filter, no Claude, no stop" path.
5. A missed or failed IN→OUT sell must escalate, not silently skip: Critical Rule 5's "skip the trade" is fail-open on the exit of a stop-less position, so the CH must specify retry on the next cycle and an operator alert until the position is flat.
6. §1's `floor(allocation_usd / price)` must name which price (month-end close vs. live quote at order time), and the CH must state the tolerance if the month's first cycle lands later than the first trading day.
7. The Tinker Lockout bless must be *implemented* as an attestation path that records the authorizing CH and updates `clean_config_hash`, because no such mechanism exists today and D-H's claim that this review satisfies it is otherwise a document claim the code does not honour.
8. A non-performance termination criterion must be added to §7: the program stops if executed behaviour diverges from the hand-computed rule, or on a T8 premise invalidation of Faber — a program with gates it can only pass is not governed.
9. The directional rule applies to §7's pre-registration: P1–P4 and L1–L2 may be resolved early only toward `stop`, never toward advancing a phase.
10. Nothing here touches IBP/NVDA/UBS — CH-032 conditions 3 and 4 remain binding, and D-E's live gate stays.

### 3. RATIONALE
**The rule as specified in §1 is the published rule.** Faber's SMA10 compares the current month-end close to the ten-month mean that includes it; the amendment states this correctly, `Adjustment.SPLIT` is the right choice for a signal a contemporaneous trader could see, and the D-F one-session lag is a real but unmeasurable difference. I can find no arithmetic error in §1. The absence of a stop (D-B) is the correct call on the merits: a percentage stop layered on a monthly rule sells at the bottom of a V-recovery the month before re-entry, and RISK_RESEARCH §3.2 already says our 15–20% stops are loose for a *swing* system — they were never specified for a months-held index position. That deviation is honestly declared.

**"Adopt-not-test" is honest framing here, and would not be on any other asset.** VISION §7's four requirements govern a re-entry *bar* — a test of an edge. This program claims no edge, so there is no test to specify. What makes that not a bypass is the asset: SPY, with no selection, no filter and no discretion, has nothing to overfit and nothing a self-run test could add to a century of public data. The same framing applied to a stock-picking rule would be a D3 bypass with a document wrapped around it. That is why condition 4 is a hard condition and not a nicety.

**The absences compound into one unexamined interaction, and it is the reason this is conditional.** No stop plus a shared, broker-truth coverage detector plus a halt gate that skips Steps 1–5 produces a deadlock the amendment never mentions: the moment the program buys SPY, `detect_unprotected_positions` reports it every cycle, `_enforce_stop_coverage` returns `halt=True` every cycle, and if the trend step sits inside that gate the program can never execute its own exit. I verified the three current positions are all in `stop_placed` with live trailing stops, so the detector is clean today — this program is what breaks it. This is the eleventh instrument defect's shape exactly: §5 S14.2's "tracked separately from congressional positions" is a *database* claim, and the detector deliberately compares broker truth to broker truth precisely so a DB row cannot hide a naked position.

**Scale honesty, for the record.** Faber's deliverable is a risk overlay on a market position you already hold; here there is no underlying position, so at $500 the drawdown benefit is on the order of a hundred dollars in a once-a-decade crash. Phase 2 is a test of machinery, not of risk control, and nobody should later read the drawdown claim as the argument for scaling. I repeat the §9 entry: this program is not expected to beat the index, and a year in which it does is not evidence that it will.

### 4. DEFECTS FOUND
1. **Amendment §3 D-B and STORY_MAP S14.2** — asserts "the account-wide drawdown halt applies unchanged" without noticing that `core/pipeline.py`'s halt gate skips Steps 1–5 and would therefore block the program's *exit*, and that `set_halt` persists until manually cleared.
2. **Amendment §1/§5 (all of S14)** — `detect_unprotected_positions` and `_enforce_stop_coverage` are never mentioned; a stop-less position permanently trips the naked-position detector built after IBP sat unprotected 18 days, plus an un-deduped `unprotected_positions` `system_event` per cycle (the CH-034 pathology).
3. **Amendment §3 D-H** — "the strategy review is the authorization the lockout requires" describes a bless mechanism that does not exist; CH-032 item 7 and CH-034 both record that no bless script exists on any ref and `clean_config_hash` stays `6a44f4aa185a93df`.
4. **Amendment §6** — rewrites Critical Rule 5's AI clause but leaves "skip the trade" applying to a program whose only risk control *is* a trade; skipping an exit is fail-open.
5. **Amendment §1** — `floor(allocation_usd / price)` does not define `price`; §1's action table is otherwise specified to the cent.
6. **Amendment §7** — operational gates with no failure condition reachable except by software defect; a bar nobody can fail is the mirror of the VISION §7 bar nobody could clear.
7. **Amendment §3 D-G** — SPY is fixed in prose only; nothing in S14.1–S14.3 makes the ticker a constant.

### 5. WHAT WOULD FLIP MY VOTE
If conditions 1–3 cannot be met without weakening `detect_unprotected_positions` or the drawdown halt for the *congressional* book, I move to DECLINE — a program whose accommodation blinds the one detector that caught the IBP episode is not worth $500 of index exposure. I would also flip if the implementation CH proposes a `programs.trend.ticker` config key.

---

## 💻 Developer — returned third

### 1. POSITION
**AUTHORIZE WITH CONDITIONS**

### 2. CONDITIONS
1. The implementation CH must exempt the trend position from `retry_missing_stops()` (`execution/position_tracker.py:449`), `detect_unprotected_positions()`/`_enforce_stop_coverage()` (`core/pipeline.py:110-140`), `check_stop_orders()`'s missing-stop-id error path (`position_tracker.py:541`) and `count_untraceable_trades()` (`data/database.py:428`), each exemption scoped by an explicit program marker and each covered by a bite test.
2. `data/market.py::fetch_historical_bars` must be given explicit `adjustment=Adjustment.SPLIT` and `feed=DataFeed.SIP` parameters for the trend path, and the ten month-end closes must be validated once, by hand, against an external reference before the first order.
3. A market-**sell** path (`place_market_sell`) does not exist in `execution/broker.py` and must be written, reviewed by all five lenses, and covered by a duplicate-submission test, before P1 is declared started.
4. The trend program must write its own close record (`closed_at`, `close_price`, `realized_pnl`) on the IN→OUT sell, because `process_closed_positions()` is stop-order-driven and will never see a market-sell exit.
5. `programs` must be added to `CapTraderConfig.strategy_config_json()` (`core/config.py:200-206`) so `allocation_usd` and `programs.*.enabled` fall inside the Tinker Lockout hash — as the code stands today D-H's claim is false and those dials are untracked.
6. Idempotency's source of truth must be **broker position + open orders queried at decision time**, with the DB row as corroboration only, and the P4 restart drill must be executed on the live paper service, not simulated in pytest alone.
7. `tests/test_phase_gate.py::test_the_real_working_tree_is_not_authorized` must be re-scoped in the same commit that creates `.execution_authorized`, and replaced with an assertion that the marker names *this* review's CH and that `programs.congress.enabled` is false.
8. The "first cycle of a new calendar month" rule must be implemented as a persisted `last_evaluated_month` marker consulted at **every** scan (not only 09:35), so a missed 09:35 does not silently skip a month.
9. No commit without `systemctl --user restart` + `journalctl` tail on the live service (memory `feedback_smoke_test_live_service`), and the restart must be observed not to re-fire a decision already made that month.

### 3. RATIONALE
**The spec is implementable, and the ambiguity is small.** Month-end closes are trivially robust from daily bars — `groupby(year, month).last()` over a SIP daily series needs no NYSE calendar, because a holiday simply means the last bar of that month is the last *session*, which is exactly what the rule wants. The only real trap is fetch depth: `fetch_historical_bars(days=200)` requests `200*1.5 = 300` calendar days, which yields exactly ten completed month-ends with roughly zero margin. Pass `days≥400`.

**The bar path is the sharpest defect and it is already documented.** `research/data/bars.py:9-17` states in its own docstring that `data/market.py` is defective: it requests `DataFeed.IEX` (3-4% of consolidated volume) and passes no `adjustment=`, so Alpaca returns RAW. The amendment §1 declares `Adjustment.SPLIT`, so the amendment already contradicts the shipped code. For SPY the adjustment is inert (no splits) but the **feed is not** — IEX daily closes are not the consolidated closing print, and S14.1 asks for reproduction "to the cent". SIP is demonstrably available (`research/data/cache/` holds multi-GB SIP fetches).

**The live pipeline will actively fight a stopless position, in one case by defeating D-B silently.** If the trend program writes a `trades` row, `retry_missing_stops()` will call `place_trailing_stop()` on SPY on the next cycle — restoring the exact stop D-B removed, with no operator action. Separately `detect_unprotected_positions()` compares broker positions against broker stop orders and returns `halt=True`, so an authorized trend position would halt entries and Telegram-alert the operator every cycle forever. This is the FINAL_RETROSPECTIVE §5 pattern precisely: D-B is a claim in a binding document that the code contradicts, and it only shows up when someone *uses* it.

**Idempotency is cheap here and the amendment's framing understates the work.** One decision per side per month over one symbol means the safe design is: read broker position for SPY + open orders → compare with the persisted state row for this month → act only if both agree no order exists. Broker truth must lead; a DB row written after submission is by construction the thing that can be missing.

**Effort is understated because the sell path is new broker-perimeter code.** §9's Developer sign-off says 3–4 days and cites idempotency as the money-critical behaviour. Idempotency is the cheap half. `place_market_sell` plus close-recording plus four guard exemptions with bite tests plus a schema migration is the expensive half.

### 4. DEFECTS FOUND
1. **§1 declares `Adjustment.SPLIT`; `data/market.py:57-61` passes no adjustment and `feed=DataFeed.IEX`.** Both must change for the trend path.
2. **§3 D-H is false as code stands.** `core/config.py:200-206` hashes only `technical/risk/congress/claude`; a `programs:` section changes nothing and no lockout fires.
3. **S14.2 says "order placed through `execution/broker.py`'s existing market-order path" — the sell side does not exist.** `broker.py` has `place_market_buy` and `place_trailing_stop` only.
4. **`retry_missing_stops()` will place a trailing stop on the trend position**, silently reversing D-B.
5. **`detect_unprotected_positions()` → `_enforce_stop_coverage()` returns `halt=True`** on any stopless position, plus a throttled Telegram alert per `notify.alert_unprotected`.
6. **`count_untraceable_trades()` will log "Critical Rule 3 breach" at ERROR every cycle** for a trend trade with NULL `claude_log_id` — violating P3 ("zero errors attributed to the program") by construction.
7. **`process_closed_positions()` cannot record the trend exit** — it only fires on filled *stop orders*.
8. **D-F's "first 09:35 scan" is unimplementable as stated across a missed scan.** APScheduler is in-memory (CLAUDE.md, Commands); a machine asleep at 09:35 on the 1st business day skips the month entirely.
9. **`tests/test_phase_gate.py:200-207` goes red on authorization** — it asserts the working tree has no `.execution_authorized`.
10. **`_NYSE_HOLIDAYS` (`core/scheduler.py:20-43`) is hardcoded through 2027** and needs an annual update the program will outlive.

### 5. EFFORT ESTIMATE
**6–8 days**, not 3–4: signal + state machine 1d; sell path + close recording 1.5d; guard exemptions + bite tests 2d; config/schema/hash 0.5d; tests 1.5d; smoke + P4 drill 0.5d. **Riskiest item: `retry_missing_stops()` placing a stop on SPY** — it is restorative-by-design, ungated by any env var, and would defeat D-B without erroring.

### 6. WHAT WOULD FLIP MY VOTE
A refusal to fix the four guard interactions (condition 1) or to write a reviewed market-sell path (condition 3) flips me to DECLINE — running a stopless position through a pipeline whose invariant is "every position has a stop" is the MRVL shape again, and shipping the sell side unreviewed on the buy side's reputation is worse than not shipping.

---

## 🔍 Reviewer — returned fourth

### 1. TRIGGER CLASSIFICATION and INVOCATION RULING
**Trigger: T5 (operator discretion) — correctly identified, and the only available row.** No evidentiary trigger fires: T6 arm (b) needs 30 cycles (we have 5); T7 has not fired (drawdown 3.85% vs 20%); T8 needs a filed EVIDENCE document invalidating a premise. The review is *required* by STRATEGY_REVIEW §4 ("no un-pausing execution outside a strategy review") and VISION §7, but a requirement is not a trigger — T5 is the correct vehicle, exactly as CH-032 reasoned.

**Ruling: DEFECTIVE-BUT-CURABLE. The review is NON-BINDING until cured.**

"OK proceed" is not a T5 invocation. T5's text requires discretion "invoked explicitly in writing"; §5.1 requires the operator to *note the fired trigger* in writing. The words name no trigger, pose no question, and invoke nothing — they are assent to an orchestrator-authored proposal. Three binding texts say the operator writes it: amendment §8 step 3, amendment §9 (Reviewer: "must be written by the operator, not drafted by the orchestrator"), and CLAUDE.md line 19 ("the operator writes the neutral invocation, never the orchestrator"). The CH-032 defect was orchestrator drafting *plus* merits findings; here the merits aggravator is absent but the drafting defect is worse — the orchestrator supplied the trigger classification too, and §2's T8 scope note and CLAUDE.md both hold that **the Reviewer classifies the trigger, never the filing lens**. The orchestrator is the filing lens: it authored the amendment that recommends its own §8 review.

**Cure (exact, C-I):** the operator issues, in their own words and in writing, a text of this form and nothing more —

> *"I invoke T5 to rule on whether execution may be authorized for the Trend Program (VISION Amendment A2) while the congressional entry path remains off, and under what conditions."*

No merits premises, no recommendation. The panel's existing work is retained on re-issue (CH-032 precedent); the §5.6 clock runs from the panel's conclusion *after* the cure.

**Contamination: partial, and curable by striking two items.** The question as put is genuinely neutral and offers the defective-invocation finding. But the pack's "facts the panel should weigh" contains two advocacy items, not facts: **#4** ("the operator's stated goal: a system that invests real money for them") is the motivational premise §4 forbids as a finding ("paper isn't motivating enough" is not a finding), and **#3** ("the machine … is built and idle") is a sunk-cost argument. Both must be struck from the pack or expressly discounted on the record. The remainder (#1, #2, #5) cut against authorization and are properly included.

### 2. POSITION
**AUTHORIZE WITH CONDITIONS.** The review as convened is **NON-BINDING** until the invocation is cured per §1.

I am not softening a DECLINE. The governance question has a legitimate yes: an operator may adopt an untested allocation rule that makes no outperformance claim, and the amendment's honesty about that is exemplary. What I will not do is let authorization travel with three assertions about the running code that are false.

### 3. CONDITIONS (binding if adopted)
1. The invocation is re-issued per §1's cure text before any verdict is recorded, and pack items #3 and #4 are struck.
2. `.execution_authorized` must name **this strategy-review CH**, not the implementation CH — the review authorizes; the implementation does not (CH-033: "the CH that authorized the reversal").
3. The implementation CH must resolve, in code and with bite tests, the collision between D-B (no stop) and `detect_unprotected_positions` / `retry_missing_stops` / `count_untraceable_trades` (defects 1–3 below), and no marker may be written before it merges.
4. `programs.congress.enabled: true` must itself require a governance marker naming a strategy-review CH — or `validate_execution_authorization()` must be scoped per-program — so the CH-033 gate is not defeated by one ungoverned YAML line.
5. `programs.trend.allocation_usd` must be bounded in strict Pydantic to VISION §9's ladder (≤ 5000) and any change to it requires a CH; with no Claude, no D1 prompt friction and no D4 cap, it is otherwise this program's only ungoverned dial.
6. Gate P3 must be re-specified against a durable artifact (a program-tagged `system_events` / error counter), not a grep of a rotating log; gate L1 must define "software-caused loss" and name its detector, or be struck as unfalsifiable.
7. The implementation CH must state that `tests/test_phase_gate.py::test_the_real_working_tree_is_not_authorized` will fail once the marker exists, and must replace it with an equivalent invariant (e.g. the marker must name a CH present in the ledger) rather than deleting it.
8. Paper phase P1–P4 must complete and be recorded before any live step; D-E (live only after IBP/NVDA/UBS close) is reaffirmed as binding, and CH-032 conditions 3 and 4 are untouched by this verdict.

### 4. FORBIDDEN-MOVE FINDINGS
1. **§4 "no convening text that states its own verdict" — breached in the weaker form.** Not by asserting the verdict, but by the orchestrator writing the invocation and classifying the trigger. See §1.
2. **§4 "no live-money escalation as a remedy" — approached, not breached.** The amendment gates live behind paper and D-E, so it is not a remedy for a losing thesis. But pack item #4 imports the forbidden framing into the record, and the amendment moves Phase 2's entry criteria for this program off the phase gate onto a hand-kept ledger, while §4 says those criteria are *owned by the phase gate*. Condition 6 restores the ownership.
3. **§4 "no changes during the review" — not breached.** §4–§6 were applied before convening; config, prompts and code are frozen (config hash unchanged; `programs:` absent; no marker present — verified).
4. **Critical Rule 5's rescoping is within the operator's authority and was raised properly.** CLAUDE.md is not one of the four source-of-truth documents; VISION is, and A2 amends VISION with the operator's confirmation. D-A surfaced the change as a Critical Rule change (amendment §9), quoted the replacement in full, and applied it only after confirmation. That is the "raise it with the operator" clause performed correctly.
5. **D3 — no VIP-bypass in the program itself**, but a bypass *surface* is created: `programs.congress.enabled` gates entries with none of `execution.enabled`'s governance. Condition 4.
6. **D6 — no violation, but no coverage.** A program with no Claude cannot leak Claude into risk (Rule 1 intact). It also means D1/D4/D6 provide this program zero friction. Condition 5.
7. **D-H — no workaround built.** Correct: the lockout is honoured through this review's authority. Rule 7 respected.

### 5. DEFECTS FOUND
1. **`detect_unprotected_positions` will halt the pipeline every cycle, permanently, once the trend position exists** (`core/pipeline.py:283`, `execution/position_tracker.py:296`). It compares broker positions against broker stop orders, deliberately never the DB, and sets `trading_halted = True`, which **skips Steps 1–5** — including the trend program's own monthly SELL. The rule's only exit is disabled by the guard from the moment it buys. It also fires a Telegram alert and a `system_events` row every cycle, re-creating the noise defect CH-034 just closed.
2. **`retry_missing_stops` will place a trailing stop on the SPY position automatically** (`execution/position_tracker.py:449`) — every cycle, on any open trade row with a NULL stop id, on a path explicitly *not* gated behind an opt-in because it is "restorative." D-B is silently reversed by running code.
3. **`count_untraceable_trades` will log a Critical Rule 3 breach at ERROR every cycle** for every trend trade (NULL `claude_log_id`, `data/database.py:428`).
4. **The 20% drawdown auto-halt also skips Steps 1–5**, so D-B's stated compensating control ("the account-wide drawdown halt still applies") does not compensate — it *blocks the exit* precisely when the exit is needed. D-B's risk argument is inverted, and neither the amendment §3 nor STORY_MAP S14.2 notices.
5. **Amendment D-B / S14.2's "the account-wide guards apply unchanged" is false**, on defects 1–4. This is a textbook FINAL_RETROSPECTIVE §5 instance: a claim in a binding document that nobody tried to *use*. It was found in twenty minutes of grep. Resolving it requires per-program carve-outs in the two detectors written *because of* the IBP 18-day unprotected incident — which is a real risk-posture change the panel is being asked to authorize without being told.
6. **Marker attribution (§8 step 4) misassigns authority** — see condition 2.
7. **CH-033's production-invariant test becomes a guaranteed suite failure** once the marker exists; nothing in §8 or S14.5 acknowledges it. Condition 7.
8. **Gates P3 and L1 are not checkable as written**; P1 and P4 are human attestations with no artifact and no recorded failure path. S14.6's "the rest recorded in the CH ledger by hand" is the honest admission that most of §7 is a claim, not a check.
9. **Minor:** the evidence pack omits §5.2's required RISK_RESEARCH envelope table, which is the document D-B deviates from.

### 6. PROCESS REQUIREMENTS BEFORE ACCEPTANCE
- The invocation is cured (§1). Until then no verdict from this panel binds anything.
- All five lenses conclude; the panel's conclusion timestamp is recorded. **Operator accept/reject is invalid before 24 hours after that timestamp** (§5.6) — and, per the cure, after re-issue. Same-day acceptance breaches §5.6, as CH-024 did.
- Nothing ships in the interval: no config edit, no `programs:` section, no S14 code, no marker (§4).
- **Ledger entry (§5.5 variant schema), as `### CH-036:` `type: strategy-review`:** date; type; trigger fired = T5 **with the operator's re-issued written invocation quoted verbatim**; a note recording the first invocation's defect and its cure, as CH-032 did; evidence pack summary with pointers, and the two struck items recorded as struck; all five panel positions including dissent unsmoothed; verdict + rationale; conditions adopted; operator decision dated ≥24h after conclusion; follow-on CHs (the S14 implementation CH with all-five sign-off); and `what changed / prompt version / config hash / observation window: n/a`.
- A verdict here is **non-binding** if: the invocation is not cured; acceptance is dated inside the cool-off; the verdict is recorded anywhere but the ledger; or the panel's positions are summarized rather than recorded.
- The directional rule (VISION §7) does not bar this authorization — it governs early resolution of a *pre-registration*, and the Trend Program's §7 pre-registration is not being resolved early. It does bar shortening the paper phase toward live.

### 7. WHAT WOULD FLIP MY VOTE
To **DECLINE**: if the implementation CH proposes to satisfy defects 1–3 by exempting trend positions from `detect_unprotected_positions` — a per-program carve-out inside the guard that exists because a position sat naked for 18 days is a D3-shaped bypass, and I would rather see the program carry a wide (e.g. 25–30%) server-side stop than see that detector taught to look away. To unconditional **AUTHORIZE**: if conditions 1–4 and 7 are already discharged in the record and gates P3/L1 are re-specified against artifacts before acceptance.

---

## 🎯 PM — returned fifth (21:39 CDT; panel concluded)

### 1. POSITION
**AUTHORIZE WITH CONDITIONS** — implementation and the paper phase only. Live is not authorized by this vote.

### 2. CONDITIONS (each binding if adopted)
1. This authorization covers the S14 implementation CH and the **paper** phase only; the live step requires a second strategy review, not merely the passing of amendment §7's paper gates.
2. D-B must be **re-confirmed by the operator** after being told its actual effect in code, which the amendment nowhere states (see Defect 1).
3. The implementation CH must place the monthly evaluation and the IN→OUT sell **outside** the `trading_halted` region, with a bite test proving the exit still executes while a stopless SPY position is held — the monthly rule is the program's only risk control and may never be suppressed by a guard that exists because a position has no stop.
4. `detect_unprotected_positions` may not be weakened, ticker-exempted, made configurable or program-scoped; if holding stopless SPY requires softening that detector, the program does not ship.
5. §7 **P3** must be re-specified so it does not demand zero errors from a path that emits ERROR by design, and **P2** must become mandatory — at least one order placed, filled and reconciled in paper, with the paper clock running until it happens.
6. Whatever gating design is chosen, the count of independent controls between the working tree and a congressional order must be **no fewer than the two that exist today** (`execution.enabled: false`, absent `.execution_authorized`), proven by a bite test that neuters `programs.congress.enabled` and confirms the tests go red.
7. D-H's bless must be an actual recorded config review of the diff that lands (hash before/after, keys enumerated) inside the implementation CH, and that CH must record that the lockout is **advisory only** in code, contrary to PERSONAS D2's "refuses to use the changed values."
8. The program must carry a written **termination clause** — a dated operator review point and pre-committed switch-off conditions — since it has no performance gate at any phase and therefore no other way to end.
9. The earned-scale step ($2,000–$5,000) requires its own CH with all-five sign-off citing the operational record; it is not an automatic consequence of one exit-and-re-entry cycle.
10. D-E's "second systemd unit with its own database" alternative is **not** authorized here; if IBP/NVDA/UBS are still open when the paper gate is met, the program waits.

### 3. RATIONALE
**Scope is in order; the gates are not.** S14.1–S14.6 exist in STORY_MAP §14, match the §1 spec, add no dependency, and the cut list holds — the trade-simulation engine stays cut and S14.1's hand-computed fixture is the correct substitute for a backtest. Nothing on the face of the amendment reopens CH-032: conditions 3, 4 and 6 are respected, entries for congress are hard-off by their own switch, and the performance-gate exclusion is stated honestly rather than smuggled. The scope work is good. What fails is the pre-registration in §7, and §7 is what this review is being asked to authorize.

**§7 is vacuous before an order and unpassable after one.** P1–P4 can all pass with **zero orders placed** — two IN→IN months satisfy P1, P2 is conditional ("any order placed"), P3 and P4 are satisfied by inaction — after which the program goes live with $500 having never exercised `broker.py` or `position_tracker` for it. Conversely, the first fill makes P3 ("zero errors attributed to the program") unpassable by construction. A gate that measures liveness rather than correctness, and reads as passable while being unclearable, is precisely the defect CH-032 condition 2 struck from VISION §7 and the retrospective §5 warns is trusted by every downstream reader.

**Authorization mechanics thin the congressional defense.** Today two independent controls stand between this tree and a congressional order. This authorization flips one of them true and replaces it with a switch that does not exist yet and will be written by the same CH it authorizes. That is CH-033's defect one level up: three binding documents asserting a property the code does not yet have. Condition 6 states the requirement as an outcome so the Architect can choose the shape.

**Adopt-not-test is not an end-run — but it is the first unfalsifiable component here.** VISION §7's four-part requirement governs a re-entry *bar*; a program that declares no bar does not evade one, and NEXT_THESIS_SCREEN §5.2 expressly leaves this allocation choice to the operator. The directional rule is untouched (nothing resolves toward congressional re-entry). But every CH in this ledger carries a falsification clause; this program carries none at the program level and no performance criterion at any phase, so absent condition 8 it can only ever be ended by discretion.

**Tempo.** Two thesis families stopped and a third program with capital attached proposed inside three days is not F1 by definition — no dial was widened — but it is F1's engine, and the evidence pack's own fact 4 ("the operator's stated goal: a system that invests real money") sits adjacent to STRATEGY_REVIEW §4's bar on live-money escalation as a remedy. Conditions 1 and 5 keep the paper phase from being a formality.

### 4. DEFECTS FOUND
1. **Decisive — D-B was confirmed on an incomplete statement of its effect.** `core/pipeline.py::_enforce_stop_coverage` (lines 116–138) treats *any* position without covering stop qty as UNPROTECTED, logs ERROR, writes a `system_events` row and fires a Telegram alert **every cycle**, and sets `halt = True` → `trading_halted = True` → **Steps 1–5 skipped**. A stopless SPY position therefore saturates the alert channel, reproduces the exact CH-034 harm, and — if the trend step lives in Steps 1–5, as VISION §5's new paragraph implies — **suppresses the program's own monthly exit**, leaving a live position with neither a stop nor its rule. Amendment §3 D-B, §5 S14.2/S14.5 and §7 are all silent on this.
2. **§7 P2 is conditional and P3 is unpassable** (see rationale). §7's failure branches inherit the same defect.
3. **S14.4 and S14.6 are not stories** — no "As the operator…" sentence, and S14.6's acceptance criterion is self-referential ("where they are checkable") with the remainder "recorded in the CH ledger by hand," i.e. an honour-system gate.
4. **No hard paper→live gate exists.** `validate_live_prerequisites()` checks only that config numbers are non-zero; nothing machine-checks P1–P4 before `--live`. Amendment §8 step 5 ("Live per D-E and §7") is the gap through which money moves on operator attestation alone.
5. **D-H rests on a control that does not bite.** `check_tinker_lockout` only alerts; PERSONAS D2's "refuses to use the changed values" is not implemented. "The lockout is honoured, not bypassed" describes a formality.
6. **D-E's second-instance alternative is unstoried and unscoped** — a second service, second DB, shared `config.yaml` — filed as "a CH" when it is a deployment-topology change.
7. **Pre-existing, now load-bearing:** VISION §9 Phase 3 still lists a backtesting engine that STORY_MAP cuts; a trend rule is the obvious pull toward building it.

### 5. WHAT WOULD FLIP MY VOTE
To **DECLINE**: if Defect 1 cannot be resolved without weakening `detect_unprotected_positions`, or if the operator declines to re-confirm D-B knowing its effect. To unconditional **AUTHORIZE**: nothing available today — §7's gates would first have to be re-specified so that neither inaction nor a normal fill can pass them.
