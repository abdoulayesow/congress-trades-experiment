# CH-037 — Five independent lens positions, verbatim

Sign-off panel for **CH-037, the Trend Program implementation CH**, run **2026-09-07** on branch `feat/ch-037-trend-implementation` at commit `7aa0aeb`, **before any implementation code existed**.

Five Opus subagents, none with sight of the others, each given the same instruction to verify CH-037's claims against source rather than trust them. Each was told the amendment that preceded this program carried two claims the code contradicts, and that its own predecessor position from CH-036 was on the record but not binding on it.

**Recorded in full rather than summarized.** The CH-036 Reviewer ruled a verdict non-binding *"if the panel's positions are summarized rather than recorded"*, and on 2026-09-06 the orchestrator compressed a quotation from that very file and presented it as verbatim. This file is the authority; the CH-037 entry's synthesis is subordinate to it.

## Result

| lens | verdict | mechanism | flips to DECLINE if… |
|---|---|---|---|
| 🎯 PM | AUTHORIZE WITH CONDITIONS | **B** (DECLINE if A) | mechanism A; code before conditions 1–2 close; `STORY_MAP.md:535` left standing; a widened scan window; a `programs.trend.ticker` key |
| 🏗️ Architect | AUTHORIZE WITH CONDITIONS | **B′** (amended) | the `client_order_id` round-trip fails; congress ships as a bare YAML boolean; trend rows in `trades` with `count_untraceable_trades` muted; any caller-injected exemption |
| 📈 Trading Expert (lead) | AUTHORIZE WITH CONDITIONS | **B** + DB as non-widening corroborator | no same-symbol bite test; condition 4 deferred again; the exit gated on `execution.enabled`; a dividend-adjusted divergence series |
| 💻 Developer | AUTHORIZE WITH CONDITIONS | **B** | the allocation blocker answered by a silent config change or by fractional shares; mechanism A; `fetch_historical_bars` edited in place; thirteen consumers reduced to eight |
| 🔍 Reviewer | AUTHORIZE WITH CONDITIONS | **B**, arithmetic form only | `exempt` implemented as a skip rather than a subtraction; bite test (c) or (d) unachievable and the response is to weaken the test; `place_market_buy` gains a caller-supplied `client_order_id`; condition 6 open at first code |

**5/0 on position. 5/0 on mechanism B**, which is the question CH-036's panel split 3/2 on and left to the operator. Both lenses that were pre-committed against a carve-out (PM, Reviewer) ruled *for* B and said why they moved; neither treats that as reversing their CH-036 position, because B is a mechanism neither had in front of them.

**Not a ratification.** Every lens returned blocking conditions, four returned findings that change the design, and two returned hard blockers that no implementation resolves. The orchestrator's own §2 was found wrong in four separate particulars.

---

## 🎯 PM — returned first

**VERDICT: AUTHORIZE WITH CONDITIONS** — conditional on **mechanism B**, and with conditions 1–4 closed **before the first line of code**, not during it. If the panel or the operator selects **mechanism A**, my vote is **DECLINE** and I ask that CH-037 return to the operator with CH-036 option (ii) on the table, exactly as §2 offers.

**On the CH's factual quality:** unlike the amendment, CH-037's claims check out. I verified every file:line in §3 and §4 — `position_tracker.py:296/449/529/580/129`, `database.py:409/428/549`, `risk_manager.py:96`, `broker.py:67/199` with no sell path, `config.py:193` hashing only four sections, `market.py:44` with `DataFeed.IEX`/no adjustment/`days*1.5`, the `trades` DDL with nullable `signal_id`/`claude_log_id` and no `program` column, and `client_order_id` unused anywhere in the tree. §1's finding — that the obvious implementation of choice (i) makes the detector depend on the DB it was written not to trust — is correct and is the most valuable paragraph in the document. The branch is clean: one docs commit, no `programs:` section, no marker, no S14 file.

### Mechanism ruling: B

**A is refused.** `detect_unprotected_positions` (`execution/position_tracker.py:296`) states its own contract in its docstring — *"Compares Alpaca positions against Alpaca open orders — never against our own DB — so a trade row that wrongly says 'failed' cannot conceal a live naked position"* — and `core/pipeline.py:70-71` repeats it. A `program` column consulted by that function inverts the one property the guard has. A missing insert, a failed migration or a hand-edited row then conceals a naked position, which is the IBP failure restored. My predecessor called this a D3-shaped bypass and the orchestrator concedes the point in §1. I concede nothing further: A is the mechanism I would decline the whole program over.

**B is the only shape that survives.** Attribution is granted by the broker's own order record, not ours. The asymmetry is what matters and it is the right way round: a missing or wrong DB row can only *withhold* the exemption, never grant one, so an unattributed position still halts. Broker-truth is still checked against broker-truth. B also scopes the three risk consumers a DB column cannot reach.

**Say it plainly, because CH-036 turned on exact wording:** B is still program-scoping the detector, and therefore still violates the letter of my predecessor's CH-036 condition 4 (*"may not be weakened, ticker-exempted, made configurable or program-scoped"*). That condition was overridden by the operator on 2026-09-06 with both dissents disclosed, which is the operator's to do and is logged as such. I am ruling inside that override, not reversing it. Absent the override I would decline both A and B and hold for option (ii). What I will not do is let the override be read as licence for the *worse* of the two mechanisms.

### Conditions

1. **Close CH-036 condition 6 before any code.** `programs.congress.enabled` must be specified — by the Architect, in this CH's text, before the branch takes a line of Python — as a CH-033-shape governance control, and the CH must state the count of independent controls standing between the working tree and a congressional order, before and after. Today that count is two (`execution.enabled: false`; absent `.execution_authorized`). This CH's whole point is to flip one of them true. Authorizing code while the sole replacement for a CH-032 closure control is unwritten is the CH-033 defect one level up. **Test:** a bite test neuters `programs.congress.enabled` and the suite goes red, and the neutering is itself shown effective.
2. **Close CH-036 condition 16 before any code — it is already late.** `docs/TREND_PROGRAM_AMENDMENT.md` §7 (lines 245–276) is **unchanged**: P2 still reads *"Any order placed is filled and reconciled"* (conditional) and P3 still reads *"Zero errors attributed to the program"*. Condition 16 required §7 re-specified **before acceptance**; acceptance was recorded 2026-09-06 and the rewrite never happened. CH-037 records this as *"still outstanding"* without noting that a condition's own deadline lapsed. Until this lands, the paper phase this CH is authorized to run is undefined, and **S14.6 is literally unbuildable** — its acceptance criterion is "the amendment's §7 gates".
3. **Correct `STORY_MAP.md` §14 before any code.** Rule 6 says the Story Map is the spec, and the spec still carries the falsified claim. `STORY_MAP.md:535` — S14.2's *"the account-wide drawdown halt applies unchanged"* is the exact sentence CH-036 found false by five independent greps; `VISION.md:84` was corrected and this was not. `STORY_MAP.md:532` — *"orders placed through `execution/broker.py`'s existing market-order path"* is unsatisfiable; `broker.py` has no sell. S14.3 does not encode condition 6, so the story is markable "done" with condition 6 unmet.
4. **The mechanism is settled before conditions 11 and 12 are written.** Broker-enforced `client_order_id` uniqueness is a *better* idempotency primitive than a DB `UNIQUE` month row, so specifying 11 before the mechanism ruling would specify the wrong thing.
5. **Attribution is never resolved by a bounded order scan.** §2's *"one extra `get_orders` call, closed-status, bounded window"* is a defect, not a detail. Attribution must resolve by direct lookup on a deterministically-derivable id, or by re-verifying the prefix on a persisted broker order id. **Test:** a fixture with the buy order older than any plausible scan window still attributes.
6. **`client_order_id` scheme carries side and attempt.** `captrader-trend-<YYYY-MM>` alone collides with condition 14. All attempts share the attribution prefix; each is unique. **Test:** three consecutive sell retries all submit and all attribute.
7. **Attribution failure fails closed.** If the attribution call errors, the exemption is not granted and the detector halts, matching `pipeline.py:130-137`. **Test:** raise from the attribution call, assert `halt is True`.
8. **§3's consumer table is completed.** CH-036 condition 5 says *every* consumer. Seven-plus are missing, and one of them touches CH-032.
9. **The broker-position-driven risk path is scoped.** `pipeline.py:435-445` drives `current_positions`, `exposure_by_ticker` and `calculate_open_position_risks` from `sync_positions_from_alpaca`, not from `get_open_trades`. **Test:** with a trend SPY position held, `current_positions` and portfolio heat are unchanged, and `risk_manager.py:130` emits no warning.
10. **The naked-congressional bite test is the ship gate.** A congressional position with no covering stop must still set `halt=True` with the trend exemption fully live, proven by a test that goes red when the scoping is neutered, with the neutering itself shown effective. Nothing merges without it.

**Not a condition, but recorded:** CH-036 condition 4 (step placement) is deferred in CH-037's table as *"to be specified at implementation"*, against its own explicit wording. I am not making it a pre-code gate because `pipeline.py`'s structure makes the answer forced — Steps 1–5 sit behind `if not trading_halted` (lines 292–299) and Steps 6–7 do not — but the CH must state it in text before code, not discover it in the diff.

### Defects found

1. **§2, mechanism B — "bounded window" breaks the program on a long IN state.** `GetOrdersRequest.model_fields` offers only `status/limit/after/until/direction/nested/side/symbols` — no `client_order_id` filter, so a scan must be time-bounded. The Faber rule's defining behaviour is holding IN for years. Once the originating buy falls outside the window, attribution evaporates, `detect_unprotected_positions` halts, and per `pipeline.py:292` Steps 1–5 are skipped — **including the program's own exit**. It fails safe on risk and fatally on function.
2. **§2's single id format collides with CH-036 condition 14.** Alpaca rejects duplicate `client_order_id`. Condition 14 requires a failed IN→OUT sell to *"retry next cycle and alert until flat"*. Every retry is then a duplicate rejection and the position can never reach flat.
3. **§2 is silent on attribution-call failure.** Every other broker read in `_enforce_stop_coverage` fails closed (`pipeline.py:130-137`).
4. **§3's table scopes the wrong layer for three risk consumers.** `core/pipeline.py:435-445` computes `current_positions`, `calculate_ticker_exposure(positions)` and `calculate_open_position_risks(positions, get_open_trades(), ...)` from **broker** positions. A trend SPY position with no matching row falls to `default_stop_pct` and logs at `risk_manager.py:130` — *"The DB has lost track of a position the broker holds"* — **every cycle** (P3 again), while adding the allocation to portfolio heat and to `max_open_positions`. A `program` column reaches none of this. B does.
5. **§3 omits at least seven consumers; one touches CH-032.** `count_completed_cycles` (`database.py:981` → `scripts/push_state.py:143`) is the **Gate-B count** CH-032 condition 3 is running IBP/NVDA/UBS to take from 5 to 8; a closed trend trade inflates it. Also `count_trades_this_week` (`database.py:317`), `get_open_position_count` (`database.py:905`), `get_weekly_trades` (`database.py:810` — trend trades enter the Layer-3 Claude prompt against D-A), `get_trades_since` (`database.py:963`), `get_trades_by_ticker`/`_query_past_trades` (`database.py:299-317`), and the daily-summary count.
6. **Amendment §7 unamended and condition 16's deadline lapsed.**
7. **`STORY_MAP.md:535` and `:532`** — the spec is wrong in the two places a Developer would read first.
8. **`STORY_MAP.md:518` sets a bar CH-037 does not meet** — *"with all-five sign-off and CH-036's twenty conditions **satisfied**"*, while the coverage table shows eight conditions deferred, open or outstanding.
9. **Minor:** §3's prose says *"Eight consumers, all confirmed present"* above a nine-row table.
10. **Carried forward, unfixed since CH-036:** S14.4 and S14.6 still have no *"As the operator…"* sentence, and S14.6's criterion still ends *"the rest recorded in the CH ledger by hand"*.

### What would flip my vote

**To DECLINE:** mechanism A in any form that lets a row in our database grant an exemption inside `detect_unprotected_positions` — immediate, no argument entertained; code written before conditions 1 or 2 close; `STORY_MAP.md:535` left standing while S14 is built against it; any proposal to satisfy defect 1 by widening the scan window "far enough" rather than by direct lookup — a window is a dial, and a dial that halts the program when it is too small is a dial that will be widened; a `programs.trend.ticker` key.

**To unconditional AUTHORIZE:** conditions 1, 2 and 3 discharged in the record, **and** the naked-congressional bite test demonstrated red-when-neutered on a branch before the rest of the diff lands.

---

## 🏗️ Architect — returned second

**VERDICT: AUTHORIZE WITH CONDITIONS** — for the implementation and paper phase only, and **not on §2/§3 as filed.** The two mechanisms as presented are a false dichotomy; §3's nine-consumer scoping table is the wrong shape and roughly three times more carve-out than the problem needs.

### Mechanism ruling: B, amended (B′). A is refused for the reason §1 gives, which I verified and agree with.

**B is feasible. Every primitive checked against the installed library and the live paper account.**

| Claim in §2 | Verified | Evidence |
|---|---|---|
| `MarketOrderRequest` accepts `client_order_id` | **TRUE** | `alpaca-py 0.43.4`; `OrderRequest.model_fields` includes `client_order_id: Optional[str]`. No client-side length/charset validator. |
| Returned on order objects | **TRUE, and stronger than claimed** | `Order.client_order_id` is `str` — **non-Optional, always populated**. Alpaca auto-generates when not supplied. |
| Queryable | **PARTIALLY FALSE — the CH overstates it** | `GetOrdersRequest` fields are exactly `status, limit, after, until, direction, nested, side, symbols`. **No server-side filter on `client_order_id` and no prefix query.** Attribution must be client-side over a `symbols=[...]`-filtered fetch. `get_order_by_client_id` exists but is *exact-match only* — useful for idempotency, useless for attribution. |
| Namespace is free | **TRUE** | `grep -rn client_order_id` returns zero hits. All 19 orders on the paper account carry Alpaca-generated UUIDs. |
| Cost per cycle | **Measured: one HTTP round trip, 0.144 s cold / 0.048 s warm.** Total account order history is **19 orders**. At 2 scans/day this is free. |
| Duplicate `client_order_id` | **Broker-enforced idempotency — a bonus the CH does not claim.** ≤128 chars, auto-generated if absent, duplicates rejected. `get_order_by_client_id(...)` returns a clean `APIError {"code":40410000,"message":"order not found"}` — a usable pre-check. Strictly better than a DB UNIQUE row. |

**One thing I could not verify and will not assert:** that Alpaca preserves a *supplied* `client_order_id` byte-for-byte on submission. Verifying it requires submitting an order, which this review may not do. It is documented behaviour and there is a known forum thread of unexplained 422s on the field. Condition 1 turns this into a one-share round-trip pre-check rather than an assumption. This is precisely the failure class the project keeps hitting — a binding claim about the broker that nobody exercised.

**Where §2 is wrong:**

**(a) "bounded window" is a defect, not a cost.** A **rolling** window is wrong. Once the program's buy ages out, attribution vanishes, the exemption disappears, and the pipeline halts and alerts **every cycle forever** — the CH-034 pathology CH-036 was convened over. The window must be anchored at a fixed module-level `PROGRAM_EPOCH` constant, with pagination when `len(orders) == limit`.

**(b) "partial exits make the arithmetic non-trivial" understates the hole and states the wrong one.** The arithmetic is easy:

```
program_owned(sym) = Σ filled_qty(prefixed BUY)  −  Σ filled_qty(prefixed SELL)
required_coverage(sym) = max(0, position_qty − program_owned(sym))
halt if covered_stop_qty(sym) < required_coverage(sym)
```

Using `Order.filled_qty` (not `qty`) handles partial fills on both sides. Every error direction is monotone-safe *except one*: **over**-stating `program_owned` widens the exemption. Guard: if the account has **any unprefixed filled BUY** for that symbol in the epoch window, the exemption for that symbol is **zero** and the position halts. Broker data only.

**(c) — decisive — §2 presents A and B as alternatives, and they are not.** Of §3's nine consumers, **six read the DB, not the broker**: `get_open_trades` (`database.py:549`), `get_trades_missing_stops` (`:409`), `count_untraceable_trades` (`:428`), `retry_missing_stops` (`position_tracker.py:449`), `check_stop_orders` (`:529`), `process_closed_positions` (`:580`). **Mechanism B cannot scope any of them.** As filed, §3 silently requires *both* mechanisms: B for the detector and a `program` column for the other six, with nine bite tests.

**The simplest solution that works is to remove the need for six of them.** Trend positions do not go into `trades` at all — they live in their own `trend_decisions` / `trend_positions` tables. Then six DB consumers need **zero changes and zero carve-outs** — they are scoped by construction — and three broker-driven consumers share one function: `detect_unprotected_positions` (`:296`), `reconcile_positions` (`:129`), `calculate_open_position_risks` (`risk_manager.py:96`). Nine carve-outs and nine bite tests become **three consumers, one new function, one bite test on the load-bearing one**.

This is also honest about Critical Rule 3: a trend row in `trades` has NULL `signal_id` and NULL `claude_log_id` by design, so `count_untraceable_trades` — a Rule 3 detector — becomes permanently wrong. The congressional chain *does not exist* for this program; it has its own complete chain. A separate table records that truthfully instead of parking an untraceable row in the traceability detector's own table and then muting the detector.

I record for the PM and Reviewer: B′ adds **no** flag, parameter, env var, config key or ticker key; the exemption cannot be injected by a caller, cannot be widened by editing `config.yaml`, and never reads our database. `detect_unprotected_positions` keeps its stated property verbatim. Its *question* becomes more precise, not weaker.

### Conditions

1. **Prove the prefix round-trips before the guard is trusted.** One 1-share SPY paper order carrying `client_order_id="captrader-selftest-<ts>"`, then `get_order_by_client_id` and `get_orders(symbols=["SPY"])` confirming the string comes back byte-identical; a second submission with the same id confirming rejection. Output pasted into the CH.
2. **B′ as specified.** `execution/program_attribution.py` (new, execution layer, broker-truth only) holds `TREND_ORDER_PREFIX`, `PROGRAM_EPOCH`, and `program_owned_quantities(client)`: fixed epoch (never rolling), `symbols=` filter, pagination when `len == limit`, `filled_qty` arithmetic both sides, **exemption forced to zero for any symbol with an unprefixed filled BUY in the window**, and any exception propagating so `_enforce_stop_coverage` fails closed.
3. **Trend positions never enter `trades`.** Own tables. §3's table is replaced with three touched consumers and six explicitly recorded as untouched-by-construction, each with a test asserting the trend position is absent from its result.
4. **Bite test on the detector.** Neuter `program_owned_quantities` to return the full position qty for every symbol; a test asserting a naked *congressional* position still halts must go red. The neutering must itself be shown effective (CH-033 needed two rounds).
5. **Module tree — no new package.** `strategy/trend.py` (pure rule, no I/O — the S14.1 hand-fixture surface); `execution/program_attribution.py`; `execution/broker.py` gains `place_market_sell` and a `client_order_id` parameter; `data/market.py` gains a **new** month-end bar function; `data/database.py` gains two tables via `SCHEMA` + `CREATE TABLE IF NOT EXISTS`; `core/pipeline.py` gains one step. **No new dependency.**
6. **Do not touch `fetch_historical_bars` (`data/market.py:44`).** Condition 9 applies to a **new, trend-only** function.
7. **Step placement.** A new **Step 0.6 — Trend program**, immediately after `_enforce_stop_coverage` sets `trading_halted` (`core/pipeline.py:283`) and **before** the `if trading_halted:` skip at `:292`, taking `trading_halted` as an explicit argument and branching asymmetrically:
   - **Evaluation:** always runs. Not gated by `trading_halted`, `execution.enabled`, or the marker. Reads bars, writes the decision row, places nothing.
   - **IN→OUT sell:** always runs. Bounded by broker truth: at most `program_owned_quantities()[SPY]` shares, so it can never reach a congressional share. Step 0.6 persists its own fill and close record.
   - **OUT→IN buy:** requires **all** of `not trading_halted`, `config.execution.enabled`, `validate_execution_authorization("trend") == []`, `programs.trend.enabled`.
8. **The exit outlives the switch.** `programs.trend.enabled: false` stops *entries* only. While the program holds shares, evaluation and the IN→OUT sell keep running — otherwise the switch becomes the way to strand a stop-less orphan.
9. **Condition 6, specified.** Scope the existing CH-033 gate rather than adding a second marker file: `validate_execution_authorization(program: str)` with `program` a **required positional** so no call site silently inherits global behaviour; `.execution_authorized` must carry a line `program: <name> — CH-NNN`; `authorizing_change_id()` becomes per-program. **Control count for congress: 3** vs today's 2. Bite test: neuter the per-program scoping; the test asserting a trend-only marker does not authorize congress must go red. **This is also the condition-17 replacement** — `tests/test_phase_gate.py:200` currently calls the no-arg form and breaks; replace it in the same commit with `validate_execution_authorization("congress") != []`, which is **stronger** because it survives the trend marker's creation.
10. **Condition 8, bless path.** `strategy/drawdown.py::bless_config(config, authorizing_ch)`, invoked **only** from `scripts/bless_config.py` by the operator — never from the pipeline. Refuses unless `authorizing_ch` matches `CH-\d{3}` **and appears as a heading in the ledger**; calls `save_clean_config()`; calls `log_config_change(..., hypothesis_entry=authorizing_ch)` — **`config_changes.hypothesis_entry` is NULL on all six existing rows; this is its first real use**; writes a `config_blessed` system event; prints old hash, new hash and the enumerated key diff. **Do `programs` + `execution` + the `programs:` section in ONE commit** — split across two it produces two transitions and two blesses. Record that `execution.enabled` now sits inside the lockout hash, so every future flip trips the advisory: desirable, but it must be chosen, not discovered.
11. **Correct the header's config hash and update STORY_MAP §14 S14.2 in the same PR.**
12. **Define the bar-failure branch.** `fetch_historical_bars` returns `None` on any API error and never raises. The trend evaluation must treat "no data" as **no decision** — write the decision row with an explicit `error` outcome, alert, retry next cycle — never as OUT (which sells) and never as "no transition" (which silently skips an exit for a month).

### Defects found

1. **CH-037 header — the config hash is wrong.** It states `6a44f4aa185a93df`, which is `system_state.clean_config_hash`, the **blessed baseline from 2026-06-01**. The actual current hash is **`d9554cb5118753fd`** — verified two ways. CH-033 and CH-034 both used the correct value. **CH-036's entry repeats the same error.** Condition 8 requires an accurate before/after and the "before" is wrong.
2. **`docs/project/STORY_MAP.md:536`** — S14.2 still reads *"the account-wide drawdown halt applies unchanged"*.
3. **`docs/project/STORY_MAP.md:535`** — S14.2 still specifies the inverted idempotency ordering, which CH-036 condition 11 reverses.
4. **§2 "bounded window"** — a rolling window silently expires attribution and produces a permanent halt-and-alert loop.
5. **Condition 9 would mutate a shared function.** `fetch_historical_bars` is the **only** bar source for congressional Step 3 (`core/pipeline.py:346`) and for `scripts/backfill_politician_win_rate.py:194`. **Measured today:** SPY 2025-07-07 close is **620.99 on IEX vs 620.68 on SIP**. Switching the feed globally silently changes every technical-filter input for a program under `stop` — a strategy change with no CH. (Also confirmed: 430 calendar days returns 295 bars ≈ 14 month-ends; `Adjustment.SPLIT` and `RAW` are byte-identical for SPY.)
6. **`strategy/phase_gate.py:151, 190`** — `_AUTHORIZING_CH.search()` matches only the **first** `CH-\d{3}`, and `validate_execution_authorization()` requires only *one* CH reference anywhere in the file. Condition 7 requires the marker to name CH-036 **and** CH-037; nothing enforces that.
7. **§3 conflates broker-truth and DB-truth consumers.** `check_stop_orders` iterates `get_open_trades()` and keys on `alpaca_stop_order_id` — a DB scan. Mechanism B cannot scope it. Same for four others.
8. **`core/config.py:153–160`** — the `ExecutionConfig.enabled` comment states the gate *"must never become per-signal or per-ticker: a selective execution flag would be a D3 VIP-bypass wearing the opposite costume."* CH-037 never addresses the nearest binding comment to its own condition 6.
9. **CH-037 is silent on `programs.trend.enabled: false` while the program holds shares** — as specified it strands a stop-less position.
10. **`data/market.py:48`** — returns `None` on API error, never raises; the failure branch is unspecified and both plausible defaults are wrong in a different direction.
11. **Informational:** `config_changes.hypothesis_entry` is NULL on all six existing rows — no precedent to copy.

### What would flip my vote

**To DECLINE:** if condition 1 is refused or the round-trip fails — B′ then has no foundation and this returns to the operator with option (ii) on the table, not a 3/2 ship; if condition 9 is rejected and `programs.congress.enabled` ships as a bare YAML boolean — **this is my predecessor's trigger and I am not relaxing it**; if trend positions are written into `trades` and `count_untraceable_trades` is scoped to ignore them — that is not scoping a guard, it is disabling a Critical Rule 3 detector; if the exemption acquires a ticker key, a caller-injected exemption dict, an env var, or a DB read inside `detect_unprotected_positions`.

**To unconditional AUTHORIZE CODE:** conditions 1–12 written into CH-037 §2/§3/§6 *before* the diff, with the round-trip output pasted in, the bite tests shown red under an effective neutering, and the corrected before/after hashes recorded. Today's §2/§3 is not ratifiable, because it specifies a mechanism that does not cover two-thirds of its own consumer list.

---

## 📈 Trading Expert (lead) — returned third

**VERDICT: AUTHORIZE WITH CONDITIONS — contingent, and the contingency is not a formality.**

§1's finding is correct and is real work. Every file:line claim in §§3–4 verifies. The rule in the amendment §1 is Faber's rule, stated correctly, including the inclusive-window convention. But this CH is the artifact that is supposed to be complete *before* code, and **five of CH-036's twenty conditions (4, 6, 11, 12, 16) are marked "open" or "to be specified at implementation."** Condition 4 — which pipeline step the program occupies and what each gate does to each side — is a **design** decision that determines whether the program can exit the stop-less position it opens. Deferring it is the same shape as the Architect's CH-036 flip trigger, one level down. And CH-037 cites `docs/RISK_RESEARCH.md` **nowhere**, despite D-B promising the envelope deviation would be "cited in the implementation CH."

I authorize on the condition that C1–C9 are **written into CH-037's own text and re-circulated to the five lenses before a line of code exists.**

### Mechanism ruling: B, with the DB attribution retained as a *non-widening corroborator*, never the authority

1. Under A the attribution is a mutable DB field; under B it is written **atomically with the order, at the broker**. Decline A on §1's argument, which is right.
2. B preserves broker-truth against broker-truth: `Σ(filled_qty prefixed BUY) − Σ(filled_qty prefixed SELL)`. Exact under partial fills; correct even if a congressional position existed in the same symbol, because it is a per-share quantity, not a per-symbol boolean.
3. **B carries a property CH-037 does not notice, and it is the strongest single argument for it.** Alpaca rejects a duplicate `client_order_id`, so the id is **broker-side idempotency** — stronger than condition 11's DB `UNIQUE`, surviving DB loss, a mid-order kill, a restore from backup, even a second service instance. Correct submit semantics: on a uniqueness rejection, **do not retry — query the existing order by that client id and adopt it.**
4. **B's real cost is one the CH mis-states.** A 90-day window forgets the buy, the exemption silently evaporates, and the pipeline halts every cycle — CH-034, safe in direction but operationally fatal. The window must be anchored to the program's last known flat point and paged until the reconstructed net quantity reconciles against the broker position, with a persisted checkpoint. Budget for this; it is the expensive half of B.
5. **Neither mechanism trips my predecessor's DECLINE trigger literally — but A trips its spirit, and the published bite test does not distinguish them.** The distinction that matters is whether the ticker is the *source of authority* ("SPY is exempt" — a D3 bypass in a costume) or merely the *aggregation key* for a quantity derived from order-level attribution. Under B it is only the aggregation key.

   **But CH-037's bite test as written cannot tell the difference.** §3 says "a naked congressional position must still halt." A symbol-keyed exemption (`if position.symbol == "SPY": skip`) passes that test if the test uses AAPL. **The bite test must be same-symbol**: a naked *congressional* SPY position, held alongside the program's SPY position, must still halt, and the program's shares must remain exempt in the same cycle. That single test is the only thing standing between program attribution and ticker attribution, and it is absent. **If that test is not in the diff, my vote flips to DECLINE.**

6. **My second preference remains CH-036 option (ii).** For the record, and against my predecessor's framing: at 25–30% the "sells at the V-bottom" objection is weaker than at 15–20%. The one historical event where a 30% trailing stop fires while the rule is still IN is 19–20 October 1987, one session before the rule would have gone OUT at month end — roughly 6pp, once in forty years. The honest case for the wide stop was never return; it was that the exit would exist **outside our software**.

### Conditions — design, before any code

**C1. The bar request is specified in full, and it is not `fetch_historical_bars` as it stands.** `feed=DataFeed.SIP`, `adjustment=Adjustment.SPLIT`, and an **explicit `start` ≥ 400 calendar days back** — not the `days` parameter, whose `days × 1.5` multiplier (`data/market.py:54`) is exactly how a window gets silently short. SIP is confirmed available on this key for daily history: `docs/INSIDER_PREDECLARATION.md` §A1 item 1 probed SPY at 2016-01-04 and records that **IEX returned nothing for the same request**. CH-001's SIP denial applies to the live real-time feed, not to history. Alpaca history on this key begins 2016-01-04 — state it.

**C2. SPLIT-only is right, and the CH must say why in both directions.**
- *Splits must be adjusted.* A raw 2:1 split prints as a −50% day and would force OUT instantly and spuriously. SPY has not split since 2005, so this is a declaration rather than a live concern — but `research/data/bars.py` already labels the missing `adjustment=` in `data/market.py` a **live defect**.
- *Dividends must NOT be adjusted, and the reason is reproducibility.* Dividend-adjusted historical closes are **rewritten every time SPY pays a distribution**, so the same March month-end computed in April and in September are different numbers. A rule whose falsification test is "hand-recompute and compare" cannot be built on a series that mutates behind it. Separately, `Adjustment.ALL` would scale the ten closes down by roughly the trailing ~0.6% dividend factor, shifting SMA10 down and biasing toward IN. Price-only sits on the **conservative** side, which is the direction the directional rule requires.
- **Warning to the implementer:** memory `signal_study_finding` says "Alpaca bars need `Adjustment.ALL`"; that is right for **return measurement** and wrong for **this signal**. `research/data/bars.py` states the doctrine: SPLIT for indicators, ALL for returns. Anyone copying the research fetch introduces the dividend bug.
- The trend path may not import `research.data.bars` (`tests/test_research_isolation.py`).

**C3. The exit must survive every gate, and the CH must enumerate them — condition 4, currently "open".** This program creates the first position in the system's history whose **only** exit is a code path inside our own process.

| gate | code | OUT→IN buy | IN→OUT sell |
|---|---|---|---|
| `trading_halted` (20% drawdown, **sticky** — `strategy/drawdown.py:84`) | `pipeline.py:223,292` | blocks | **must not block** |
| `_enforce_stop_coverage` halt | `pipeline.py:58,131` | blocks | **must not block** |
| `config.execution.enabled` | `pipeline.py:391` | blocks | **must not block** |
| `validate_execution_authorization()` | `phase_gate.py:156` | blocks | **must not block** |
| `programs.trend.enabled` | new | blocks | **must not block** |
| Tinker Lockout | `pipeline.py:267` | advisory | advisory |

The `execution.enabled` row is the one nobody has written down and it is the most dangerous: its own docstring (`core/config.py:153-156`) scopes it to *"opening NEW positions… Stop monitoring and reflections keep running so existing positions stay protected."* A stop-less trend position has no server-side protection, so if the exit were gated on it, flipping that flag to `false` — the system's normal, governed pause — would **trap** an unstoppable position. The pause must never become a trap.

**C4. Program gates are conjunctive only.** `ExecutionConfig.enabled`'s docstring forbids per-ticker selectivity; condition 6 offers per-program scoping. Resolve explicitly: **every program switch is an AND with the global gate, never an OR.** A test must assert that with `execution.enabled=false` no program can place an entry, for every value of every `programs.*` key. A per-program gate that can *add* permission is the D3 costume; one that can only subtract is not.

**C5. The RISK_RESEARCH envelope deviations, cited — none of this is in CH-037.** §4 "What is explicitly NOT on the table" contains **"No removing the trailing stop or changing the stop-on-execution semantics."** D-B does exactly that. Quote it and document the deviation, with the counter-argument the envelope supplies: §3.2 records that 15–20% is *already loose for swing* and sits "closer to position-trade / trend-follow territory". Also §2's "Risk per trade 2% — KEEP" (D-C substitutes fixed dollar) and the portfolio-heat entry.

**C6. Portfolio heat: include the trend position at full notional. Do not exclude it.** Leaving it unscoped emits the *"DB has lost track"* warning every cycle (P3 fails) **and** silently reserves heat at a fabricated 16% stop width. Scope it explicitly and count at **100% of notional**, the honest risk of a stop-less holding. Excluding it is defensible only with an argument written down; silence is not.

**C7–C9.** The falsification test made operational (below); `place_market_sell` semantics (below); and the five deferred conditions filled in the CH text, then re-circulated.

### Conditions — implementation

**C10. Exclude the incomplete current month and any bar dated on or after the ET evaluation date.** `data/market.py:52` requests `end = now`, returning today's in-progress bar. On the 1st, a naive `groupby(year, month).last()` manufactures a month-end from a partial intraday print. **CH-030 pathology, third occurrence** — *"two tickers passed only because an in-progress bar had not materialized… that day's single Claude call was manufactured by feed latency."*

**C11. Assert the inputs before deciding; refuse rather than compute on a short series.** ≥12 complete month-ends after the C10 filter; the newest surviving month-end is the last session of the **immediately preceding** calendar month; no gap over ~7 calendar days between consecutive month-ends. (The amendment uses **10 inclusive**; the Architect's CH-036 defect 6 said **eleven**; the CH must state the convention and the fixture must pin it.)

**C12. Convert bar timestamps to ET dates before grouping.** `core/timeutil.ET` already exists.

**C13. `fetch_historical_bars` returning `None` on a decision month must escalate, not skip.** If that happens on a month where the state would have been IN→OUT, the position stays held with no stop and nothing has failed loudly. A data failure must **not** write `last_evaluated_month`, must retry next scan, and must alert after the first missed scan. This is a fail-open on the exit.

**C14. `last_evaluated_month` keyed on ET, consulted at *every* scan.** `core/scheduler.py::is_market_day` uses host-local `date.today()`, and `_NYSE_HOLIDAYS` is hardcoded through **2027** — which expires before the first-anniversary review if the first fill lands in late 2026.

**C15. `price` in `floor(allocation_usd / price)` is the live quote at order time, not the month-end close.** Late-cycle tolerance: if the first scan is missed, execute anyway and log the delay; the rule is monthly and a two-day slip is inside its noise.

**C16. Blocked decisions are recorded, not silently dropped.** A buy blocked by the sticky drawdown halt must record `action=buy, blocked_by=<gate>` and alert — otherwise §5's divergence test fires a **false** falsification against a correctly-functioning governance gate, and the halt is sticky, so that state can persist for months.

**C17. The bite test is same-symbol.** (See mechanism ruling item 5.)

**C18. Attribution lookup failure fails closed.** A partial page must never be read as "no program orders, therefore exempt."

**C19. Order-history reconstruction is anchored, not windowed.** Page from the last known flat point until reconstructed net quantity reconciles against the broker position; persist a checkpoint; alert on non-reconciliation.

**C20. Client-order-id scheme fixed in the CH:** `captrader-trend-<YYYY-MM>-buy` / `-sell`, sell retries as `-sell-<n>` where `n` is derived by counting existing prefixed sell orders **at the broker**, not from a local counter. On a uniqueness rejection, adopt the existing order; never resubmit.

**C21. `allocation_usd` ≤ 5,000 in strict Pydantic, with the bound *justified* rather than asserted.**

**C22. Smoke test on the live paper service before commit, and observe a restart on a decision day not re-firing.**

### The exit — `place_market_sell` semantics

- **Type:** market sell, `qty` = the reconstructed program-owned quantity, **never `close_position`** (which would sell congressional shares in the same symbol too).
- **TIF:** `day`. Never `gtc` — a resting overnight sell is an unmanaged order the monthly rule does not own, and `_wait_for_fill` cannot supervise it.
- **Partial fill:** `_wait_for_fill` (`broker.py:130`) returns `success=True` on a terminal order with `filled_qty > 0` (`:168`) — correct for the buy, **wrong as a completion test for the exit.** Success must be defined as *the broker position reaching the program's target quantity*, re-read from `get_all_positions()`.
- **Market closed:** never submit outside RTH; guard the submit with a market-open check rather than relying on the scheduler, since `_NYSE_HOLIDAYS` expires after 2027.
- **Already flat:** no-op, and not an error. Write `action=sell, result=already_flat` and reconcile — an exit that happened outside the bot is a fact to record, not a failure to alert.
- **Escalation:** an IN→OUT signal not flat within **two scan cycles** retries every cycle and alerts every cycle until flat. **Critical Rule 5's "skip the trade" is fail-open on the exit of a stop-less position and must be explicitly disapplied here — the CH must say that in those words**, because the rule as written in CLAUDE.md points the wrong way for this one path.
- The program writes its own close record; `process_closed_positions` is stop-driven and will never see a market-sell exit.

### Stop-less holding — the actual exposure

Bounded by `allocation_usd`. SPY's 1st-percentile month is roughly −11% to −13%; worst calendar months Oct 1987 (−21.8%) and Oct 2008 (−16.9%); worst peak-to-trough *while the rule was still IN* is Aug/Sep 1987 → 20 Oct 1987, about −33% to −36%; worst two-month pair Sep–Oct 1987 ≈ −30%.

**At $500, a 1-in-100 month costs ~$60 and the 1987-shaped tail ~$170. At $5,000, ~$600 and ~$1,700.** On a six-figure account the $5,000 stop-less allocation's tail loss is smaller than a single congressional risk unit's. **This is not a portfolio-level risk, and it is much smaller than the risk of the guard scoping going wrong.** That asymmetry is the honest justification for the ≤$5,000 cap, and the reason I can rule for (i) despite preferring (ii) on availability grounds.

On the drawdown halt: it is *sticky* (`strategy/drawdown.py:84`), cleared only by hand, so once fired it blocks buys indefinitely — safe, but the program can sit OUT for months while the rule says IN, and that state must be recorded and alerted (C16) or the divergence test fires a false falsification. At $500–$5,000 the program cannot itself cause a 20% account halt; the halt is exogenous and will almost always coincide with the rule going OUT — which is exactly why the exit must sit outside it.

### Falsification — not operational as written

- **Series:** SPY **split-adjusted, dividend-*un*adjusted** daily closes from a source independent of Alpaca. Yahoo Finance's `Close` column (split-adjusted only) — **not** `Adj Close`. Stooq's SPY.US is an acceptable second. Name the source, the retrieval date, and archive the eleven closes in-repo.
- **Tolerance:** month-end closes to **$0.01**; SMA10 to **$0.01** after rounding each input to the cent. The **state** must match **exactly** — no tolerance. If |close − SMA10| < $0.05, record both computations to four decimals and the operator adjudicates before the order.
- **Two failure directions:** (a) states agree, a value differs beyond tolerance → instrument defect, logged, one strike; (b) states **disagree** → the order is **not placed that month**, the position is left as-is, and the program stops pending T8.
- **Artifact:** the hand computation goes into the ledger the same day, before the order where timing permits.

### Defects found

1. **CH-037 §6 rows 4, 6, 11, 12, 16** — five of twenty binding conditions open in the artifact that exists to be signed off before code.
2. **CH-037 entire** — no citation of `docs/RISK_RESEARCH.md`, whose §4 flatly prohibits what D-B does.
3. **`data/market.py:52`** — `end = now` returns today's in-progress bar. CH-030 pathology, third occurrence.
4. **`data/market.py:79-81`** — every exception swallowed, returns `None`; on an IN→OUT month this silently leaves a stop-less position held.
5. **`execution/broker.py:168`** — `_wait_for_fill` treats a terminally-canceled order with `filled_qty > 0` as success; wrong as a completion test for the exit.
6. **§2 "bounded window"** — wrong for a multi-year hold.
7. **§3's bite test is not same-symbol**, so a symbol-keyed exemption passes it.
8. **`config.execution.enabled` appears in no list of gates the exit must survive.**
9. **`core/config.py:158-161` vs condition 6** — unresolved tension; resolve with the monotonicity rule.
10. **Unresolved in the record** — the amendment says **ten inclusive** month-ends; the Architect's CH-036 defect 6 said **eleven**. CH-037 repeats neither. Different answers on a boundary month.
11. **`strategy/drawdown.py:84`** — the halt is sticky; a months-long blocked buy reads as a divergence failure unless C16 is built.
12. **`core/scheduler.py:20`** — `_NYSE_HOLIDAYS` hardcoded through 2027; `is_market_day` uses host-local `date.today()`.
13. **`strategy/risk_manager.py:96`** — the fallback logs *"DB has lost track"* per cycle for any unscoped broker position; CH-037 leaves the decision undecided.
14. **Doctrine collision** — `signal_study_finding`'s "`Adjustment.ALL`" is right for returns and wrong for this signal.

### What would flip my vote

**To DECLINE:** no same-symbol bite test (C17); C3 deferred again to "at implementation" — I will not authorize opening a stop-less position whose exit path has not been traced through every gate in writing; the exit gated on `execution.enabled` or `validate_execution_authorization()`, making the governed pause a trap; mechanism A, or B implemented so a DB row can *widen* the exemption; a dividend-adjusted divergence series, which would generate permanent false divergence and train everyone to ignore the one detector §5 has; a `programs.trend.ticker` key.

**To unconditional AUTHORIZE CODE:** C1–C9 in the CH text and re-circulated; the eleven external month-end closes fetched, archived in-repo with source and retrieval date, and reconciled to the cent against a SIP/SPLIT fetch — **before** the code, not before the first order. That single half-day exercise discharges C1, C2, C10, C11 and C7 at once, and it is the exercise `FINAL_RETROSPECTIVE` §7 demands: *a claim in a binding document is not evidence until someone tries to use it.*

**One thing that would move me back toward option (ii):** if the anchored order-history reconstruction proves unreliable in paper — pagination gaps, retention limits, reconciliation failures. At that point the exemption's foundation is sand, and a 25–30% server-side stop that touches no detector becomes the better engineering answer, whatever it costs at a 1987-shaped bottom.

---

## 💻 Developer — returned fourth

**VERDICT: AUTHORIZE WITH CONDITIONS**

Buildable, and the CH's line citations are accurate for the first time in this program's document set — all nine locations in §3 exist exactly where stated. But the CH is not yet a thing I can build from: two of its six specification slots are handed to me, one (condition 6) is handed to a lens whose answer gates my pipeline work, its §1 argument contains a factual error, and its §3 table both miscounts and omits at least four consumers. Separately I found a blocker that no implementation resolves — **at the authorized Phase-2 allocation the program cannot buy one share.**

### Mechanism ruling: B

**First, §1's argument for B is wrong in a way that matters.** `docs/CHANGE_HYPOTHESIS.md:2155` says under A "a wrong **or missing** row would then conceal a naked position." Missing does not. The exemption under A is `skip if a row says trend`; absence of a row yields no exemption and the position still halts. The IBP failure was a row asserting `failed` against a live position — an *absence* of truth, which under A still halts. A's real failure surface is narrower than stated: an affirmative false `program='trend'` write. **The CH should not be sold to the panel on an overstatement.**

I still rule B, on grounds §2 does not make:

1. Under A the attribution is a mutable DB field. Under B it is written **atomically with the order, at the broker**, and cannot be altered afterward — you cannot `UPDATE` an Alpaca order's `client_order_id` and you cannot reach it from `sqlite3`. The IBP lesson is about our DB *drifting* from broker truth; B has no drift surface, A has one.
2. B is independently auditable: the operator can reproduce any attribution with `get_order_by_client_id`. A is auditable only against the same DB.
3. B discharges condition 11 for free — Alpaca rejects a duplicate `client_order_id`.
4. The detector's docstring (`position_tracker.py:303-306`) states its contract as broker-truth against broker-truth. B keeps that sentence true. A makes it false and the docstring would have to be edited — **which is a fair test of whether an exemption belongs in a guard.**

**Verified API facts** (alpaca-py 0.43.4, this venv): `MarketOrderRequest.client_order_id` exists; `Order.client_order_id` is returned; `GetOrdersRequest` accepts `status/symbols/after/until/limit/direction`; `QueryOrderStatus.ALL` exists; `TradingClient.get_order_by_client_id` exists.

### Per-cycle algorithm

Module `execution/program_attribution.py`, one function, no DB access:

```python
PROGRAM_PREFIX = "captrader-trend-"
PROGRAM_SYMBOL = "SPY"                                # condition 13: module constant
PROGRAM_EPOCH  = datetime(2026, 10, 1, tzinfo=utc)    # fixed at merge, never rolls

def program_owned_qty(client) -> dict[str, int]:
    req = GetOrdersRequest(status=QueryOrderStatus.ALL,
                           symbols=[PROGRAM_SYMBOL],
                           after=PROGRAM_EPOCH,
                           direction=Sort.ASC,
                           limit=_PAGE)               # 500
    orders = client.get_orders(filter=req)            # raises -> caller fails closed
    if len(orders) >= _PAGE:
        raise ProgramAttributionTruncated(...)        # never silently truncate
    net = 0
    for o in orders:
        if not (o.client_order_id or "").startswith(PROGRAM_PREFIX):
            continue                                  # unattributed -> congressional
        filled = int(float(o.filled_qty or 0))        # filled, never qty
        net += filled if o.side is OrderSide.BUY else -filled
    return {PROGRAM_SYMBOL: max(net, 0)}
```

Consumed by the detector as:

```python
owned     = attribution.get(position.symbol, 0)
exempt    = min(owned, position_qty)                  # clamp: never exempt more than exists
uncovered = position_qty - covered_stop_qty - exempt
if uncovered > 0: report and halt
```

**Cost: exactly one extra REST call per cycle**, regardless of program age. Two per day at current `scan_times`. Partial exits and partial entries fall out of the net-of-`filled_qty` arithmetic with no special case.

**Where it breaks, and which way:**

| break | direction |
|---|---|
| a program order submitted without the prefix | under-attributes → halts → **safe**, and bite-testable |
| operator manually sells part of the position | `owned > actual`; the `min()` clamp contains it |
| operator manually buys SPY | unattributed → halts → **correct** |
| >500 SPY orders since epoch | raises `ProgramAttributionTruncated` → halt. ~3.5 orders/yr means ~140 yrs; the assertion is there so the failure is never silent |
| broker error on the history call | raises → existing `except` → halt → **fail closed** |
| a rolling `bounded window` (§2's own words) | **defect in §2.** A Faber position is held for months to years; a rolling window drops the establishing buy and the position silently becomes congressional. Fixed `PROGRAM_EPOCH`, never moves |
| `status=CLOSED` (§2's own words) | **second defect.** A same-cycle buy still open would not appear. Must be `ALL` |
| "filled **buy** orders" (§2's own words) | **third defect.** Buys only, no sells subtracted, means after an IN→OUT exit the program still claims the full quantity and would exempt a later congressional SPY position of the same size. Must be net |

The same `program_owned_qty()` result sizes the IN→OUT sell — the exit quantity comes from broker truth, not a DB row. That is B's second dividend and A cannot offer it.

### Effort — the prior 6–8 days does not hold

| # | Unit | Days |
|---|---|---|
| 1 | Trend bar path — new SIP+SPLIT fetch, `end=now−20min`, raises instead of returning `None`; ten closes hand-validated | 1.0 |
| 2 | `strategy/trend.py` — month-end resample, SMA10, IN/OUT, `et_month_key()`, hand fixture to the cent | 0.5 |
| 3 | Schema + models + DB API — `trades.program` migration, `trend_decisions`, `Program` enum, relaxing three required fields on `TradeRecord` and every construction site | 1.5 |
| 4 | `place_market_sell` + `client_order_id` threading + duplicate-cid handling, all-five reviewed | 1.5 |
| 5 | `program_attribution.py` + wiring into two detectors | 1.5 |
| 6 | **Guard scoping — thirteen consumers — with a bite test each, each neutering run and recorded** | 3.0 |
| 7 | Pipeline placement, asymmetric halt, congress hard-off, `programs` into the hash + bless path | 2.0 |
| 8 | Idempotency state machine + reconcile-on-entry | 1.0 |
| 9 | Telegram per decision day, escalate-until-flat sell, program close record | 1.0 |
| 10 | Condition 17 replacement invariants + repo-root path fix | 0.5 |
| 11 | Config model, `programs:` section, ≤5000 strict bound, SPY constant | 0.5 |
| 12 | Live-service smoke, P4 drill run twice, journalctl evidence | 1.0 |
| | **Total** | **15.0 (range 13–17)** |

**Excluded because they are not mine to cost and both block me:** the Architect's condition-6 governance shape (gates unit 7), and the operator's allocation decision (gates units 2, 8, 9, 12).

What drives the doubling: unit 6 went from 4 consumers to 13; unit 4 grew a duplicate-rejection path; unit 3's `TradeRecord` relaxation ripples through 607 existing tests; and unit 1 stopped being a two-line parameter change once the SIP restriction surfaced.

### The nine consumers — verified, with the bite test each needs

**§3's heading says "Eight consumers." The table has nine rows.** All nine exist at the cited lines.

| Consumer | Verified | Scoping | Bite test — must go red when neutered |
|---|---|---|---|
| `detect_unprotected_positions` | ✅ 296 | `exempt = min(program_owned_qty, position_qty)` subtracted | SPY 1 sh program-prefixed + IBP 100 sh no stop. Assert **IBP reported**. Neuter = return `{}`; red because SPY now also reports. Second neuter = drop the `min()` clamp with `owned=200`; red because IBP-sized SPY over-exempts. **Effectiveness proof:** a third fixture with zero program orders must produce identical output before and after — if not, the scoping is doing something other than exempting |
| `retry_missing_stops` | ✅ 449 | filter at the source | one trend + one congressional row, both NULL stop id. Assert `place_trailing_stop` called **exactly once**. Neuter → count 2; red |
| `get_trades_missing_stops` | ✅ 409 | `AND program = 'congress'` | insert both, assert one row. Neuter = delete clause; red |
| `count_untraceable_trades` | ✅ 428 | `AND program = 'congress'` | trend row with NULL `claude_log_id` + congressional; assert `== 1`. Neuter → 2; red. Plus a pipeline test that `_enforce_stop_coverage` logs no TRACEABILITY ERROR for a trend-only book (P3) |
| `get_open_trades` | ✅ 549 | **unchanged** — the honest "everything open" query; callers filter | test asserts it *does* return trend rows, so a later "helpful" filter here goes red |
| `calculate_open_position_risks` | ✅ 96 | subtract program shares per position; **out** of heat | SPY 6 program sh + IBP 100. Assert heat equals the IBP-only figure **and** no "DB has lost track" warning. Neuter = pass `{}`; red on both — the warning assertion is the one that bites |
| `check_stop_orders` missing-stop path | ✅ 529, path 541-548 | skip ERROR + `continue` for program rows | caplog: exactly one `UNPROTECTED` line. Neuter → two; red |
| `process_closed_positions` | ✅ 580 | correctly not reached — but must be **proved** not reached | feed it a `filled_stops` entry whose row is a trend row; assert it raises rather than silently double-recording a close. Neuter = allow it; red on duplicate `closed_at` |
| `reconcile_positions` | ✅ 129 | trend rows are in `get_open_trades`, so qty already reconciles — **no change, and that is the finding** | test asserts a trend position produces **zero** discrepancies; goes red if someone later filters trend rows out of `get_open_trades` |

### Four consumers §3 omits — one corrupts CH-032's own measurement

- **`count_completed_cycles()` — `data/database.py:981`.** `SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL`. The program writes exactly that on its IN→OUT exit. **Every trend exit increments the completed-cycle count CLAUDE.md describes as going "from 5 to 8" and that CH-032 conditions 3–4 keep the service running to collect.** Needs `AND program = 'congress'` and a bite test asserting a trend close does not move it.
- **`current_positions = len(positions)` — `core/pipeline.py:438` → `check_max_positions`.** Broker-derived, so the trend position consumes one of five congressional slots. D-C says `max_open_positions` does not apply; in code it does.
- **`calculate_ticker_exposure(positions)` — `risk_manager.py:159`.** SPY exposure counts against `max_position_size_pct`.
- **`count_trades_this_week()` — `database.py:317`.** A trend buy consumes one of three weekly congressional trades. D-C is false here too.

Plus two evidence-bearing surfaces: `ai/weekly_reflection.py:88,91` feeds a trend trade with NULL `signal_id`/`claude_log_id` into the Layer-3 meta-reflection, and `scripts/push_state.py:110` publishes it to the dashboard as a congressional trade.

**Thirteen consumers, not eight.** The Architect's CH-036 warning about "an unnoticed sixth consumer" was an undercount by seven.

### Condition 11 — idempotency, specified

**Month key:** `YYYY-MM` from **ET**, via a new `core/timeutil.py::et_month_key()`. Never `date.today()`.

```sql
CREATE TABLE IF NOT EXISTS trend_decisions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    month_key TEXT NOT NULL,
    evaluated_at TEXT NOT NULL DEFAULT (datetime('now')),
    closes_json TEXT NOT NULL,        -- ten (date, close) pairs, as fetched
    sma10 REAL NOT NULL,
    latest_close REAL NOT NULL,
    prev_state TEXT, new_state TEXT NOT NULL,
    action TEXT NOT NULL,             -- buy | sell | none
    intended_qty INTEGER,
    client_order_id TEXT,             -- reserved BEFORE submission
    sell_attempt INTEGER NOT NULL DEFAULT 0,
    alpaca_order_id TEXT, filled_qty INTEGER, fill_price REAL,
    order_status TEXT NOT NULL DEFAULT 'none',  -- none|reserved|submitted|filled|failed
    trade_id INTEGER REFERENCES trades(id),
    UNIQUE(month_key)
);
```

**Ordering — write before submit:** (1) reconcile-on-entry, always first; (2) compute state, no writes; (3) `INSERT` with `action`, `intended_qty`, the deterministic cid, `order_status='reserved'` — `IntegrityError` on the UNIQUE means the month is already claimed, return; **this INSERT is the claim**; (4) submit with that exact cid, `on_submitted` (the existing IBP primitive, `broker.py:99-108`) persists `alpaca_order_id` and flips to `'submitted'` **before** the fill poll; (5) fill poll → `filled_qty`, `fill_price`, `'filled'`, and the `trades` row.

**What leads at decision time: the broker.** The cid is **deterministic from the month key alone**, so the program can probe the broker for both candidate ids **without reading the DB at all**. Order of authority: (1) `get_order_by_client_id` says the month is actioned → stop; (2) the DB row corroborates and carries the audit; (3) Alpaca's duplicate rejection is the backstop. Three layers, one of which is ours.

**Reconcile-on-entry**, every cycle before evaluation: for the current month's row with `order_status in ('reserved','submitted')`, call `get_order_by_client_id(cid)`. Not-found → resume at step 4. Found → adopt broker truth. **The not-found branch must catch `APIError` narrowly on 404 and re-raise everything else** — a network error read as "no order" would resubmit.

**Buy/sell asymmetry, deliberate:** BUY is one attempt per month, cid `-buy`; failure → `'failed'`, alert, no retry, month consumed (a missed entry leaves no position — the conservative direction). SELL is retried every cycle until flat, cid `-sell-{NN}` with `NN = sell_attempt` incremented and persisted **before** each submit, because a rejected order's cid is not reliably freed at Alpaca.

**Restart drill (P4), on the live paper service, twice:** Drill A kills between step 3 and step 4 — expect zero orders at the broker, `order_status='reserved'`, next cycle submits exactly one. Drill B kills between step 4 and step 5 — expect exactly one order, reconcile-on-entry adopts it, **no second order**. **S14.2's stated drill corresponds to Drill B only; Drill A is the one write-before-submit creates and S14.2 does not describe it.**

### Condition 12 — month boundary, specified

**`last_evaluated_month` is derived, not stored:** `SELECT MAX(month_key) FROM trend_decisions`. I will not add a `system_state` key — a second writable copy of a fact the table already holds is a divergence surface, and the UNIQUE constraint is already the authority.

**Consulted at every scan**, not only 09:35: the guard is `et_month_key() not in trend_decisions`, evaluated on every cycle including restart-triggered ones. This is what makes a missed 09:35 recoverable (APScheduler is in-memory; a sleeping machine skips the job outright).

**`price` = the signal's own latest month-end close** (`trend_decisions.latest_close`), because it is the only choice that makes sizing reproducible by hand from logged inputs, which is S14.1's entire acceptance criterion. A live quote adds an API call, a failure mode, and destroys hand-reproducibility. Bound the gap risk with a post-fill assertion `filled_qty × fill_price ≤ allocation_usd × 1.10`, alerting not blocking.

**Late-cycle tolerance:** no upper bound *within* the month — a monthly rebalance on session 4 instead of session 1 is slippage, not a defect, because the signal uses completed month-end closes only. **A month that rolls over entirely un-evaluated is skipped, never backfilled** — `action='none'`, `order_status='skipped_missed_month'`, alert. Backfilling a stale signal is worse than missing it.

**The exit is not gated on the enable switch.** `programs.trend.enabled: false` stops *entries* only, or the operator strands a stop-less position with neither a stop nor its rule. Not stated anywhere in the document set.

### The schema migration, specified

**§4's claim is half true.** `signal_id` and `claude_log_id` are nullable in the DDL ✅. But `create_trade()` (`database.py:356-364`) types `signal_id: int`, `trailing_stop_pct: float`, `stop_price: float` as required, and `core/models.py:229,236-237` types the same three as required on `TradeRecord`. **A trend row is insertable at the DDL level and not at the API level.** Three signatures change, and `TradeRecord`'s relaxation ripples through every construction site — most of unit 3's 1.5 days.

```python
_ensure_column_exists(conn, "trades", "program", "TEXT NOT NULL DEFAULT 'congress'")
conn.execute("CREATE INDEX IF NOT EXISTS idx_trades_program ON trades(program)")
```

SQLite's `ADD COLUMN` with a constant `NOT NULL DEFAULT` populates every existing row in one statement — no backfill script. **Existing rows become `'congress'`, correct by construction.** The default must be the *safe* value: a forgotten call site then produces a congressional row that halts and alerts, never a silently-exempt one. A nullable column would force three-way logic into all thirteen consumers. **No `CHECK` constraint** — SQLite cannot add one via `ALTER TABLE`, and adding it only to `SCHEMA` would make fresh and migrated databases diverge; enforce with a `Program(str, Enum)` matching the existing `TradeStatus` pattern.

### Condition 17 — the replacement invariant

**First, a defect in the test being replaced.** `tests/test_phase_gate.py:200-207` reads `EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")` (`phase_gate.py:148`) — **CWD-relative, not repo-relative.** Demonstrated: run from `/tmp` and it passes with no reference to the repo at all. Its docstring says "the real working tree"; it asserts on the current working directory. **It is already a partly-vacuous assertion.**

Replacement, same commit as the marker, repo-root-resolved (`REPO = Path(__file__).resolve().parent.parent`), **unconditional — no `pytest.skip`**, because a skip is precisely how this class of test goes vacuous:

1. `test_the_real_marker_names_CHs_present_in_the_ledger` — assert it exists, names `CH-036` **and** `CH-037`, and every `CH-\d{3}` it names appears as a `### CH-NNN` heading in the ledger. Strictly stronger than the old invariant.
2. `test_the_real_config_has_congress_hard_off` — assert `programs.congress.enabled is False`. **This inherits the old test's purpose:** before authorization the thing between the tree and an order was the marker; after, it is the congress switch.
3. `test_congress_guard_requires_its_own_authorization` — pairs with condition 6's marker.

Bite tests, run in a worktree and recorded: rewrite the marker to name `CH-999` → (1) red; delete the marker → (1) red; flip `programs.congress.enabled: true` in the real config → (2) red.

### Defects found

1. **`allocation_usd: 500` cannot buy one share. HARD BLOCKER.** SPY SIP split-adjusted close 2026-09-04 = **$770.19**; the August month-end close is **$767.05**. `floor(500 / 767.05) = 0`. And the rule currently reads **IN** (SMA10 = 712.96 < 767.05), so **the first decision the program ever makes is an OUT→IN buy for zero shares.** Alpaca rejects qty=0, so the program's first action is an error — failing P3 by construction, in a second way nobody has named. Not mentioned in the amendment, STORY_MAP §14, CH-036's twenty conditions, or CH-037. Minimum whole-share allocation is $771 today; at $2,000 the program holds 2 shares ($1,534, a 23% tracking error) and at $5,000 it holds 6 ($4,602).
2. **Fractional shares are not an escape hatch.** `position_tracker.py:117` does `qty=int(pos.qty)`, and `int("0.65")` raises `ValueError` **outside** the surrounding try, so a fractional position breaks position sync outright. `broker.py:126` and `position_tracker.py:41` both `int(float(order.filled_qty))` — a 0.65-share fill reads as 0. `detect_unprotected_positions:325` does `abs(int(float(position.qty)))` → 0, so **a fractional position is invisible to the naked-position detector**, "solving" the collision by truncation. `trades.quantity` is `INTEGER NOT NULL`. A cross-cutting change CH-036 never contemplated.
3. **`data/market.py:44` cannot simply be switched to SIP.** Verified live: `feed=DataFeed.SIP` with `end=now` returns `APIError: "subscription does not permit querying recent SIP data"`; `end = now − 16min` succeeds. The function sets `end = now` (`:52`) and wraps everything in `except Exception: return None` (`:85-87`), so an in-place edit would make **every** bar fetch silently return `None` — the congressional technical path included. Condition 9 must be a **new, trend-only** fetch; mutating the shared function would also change congressional indicator inputs, a dial change outside CH-036's authorization and barred by STRATEGY_REVIEW §4.
4. **`docs/CHANGE_HYPOTHESIS.md:2155` overstates A's failure mode** — "wrong **or missing**". A missing row still halts. This is the argument the mechanism choice rests on.
5. **`:2163-2166` mis-specifies B in three ways** — "bounded window", "closed-status", "filled **buy** orders".
6. **§3's heading says eight; the table lists nine**; and it omits four more risk- or measurement-bearing consumers plus two evidence-bearing ones.
7. **`count_completed_cycles()` contaminates CH-032 condition 3's `n`.**
8. **§4's "a trend row is insertable" is true of the DDL and false of the API.**
9. **`tests/test_phase_gate.py:200` asserts on the CWD, not the repo.**
10. **`STORY_MAP.md` §14 contradicts CH-036's accepted conditions, and Critical Rule 6 says the Story Map is the spec.** S14.2 still asserts the halt "applies unchanged" (condition 4 makes it asymmetric) and still specifies the restart drill as "after the order and before the state write" (condition 11 inverts it, making that state unreachable). S14.1 still says "evaluated only on the first cycle of a new month" (condition 12 requires every-scan consultation). Without an amendment, satisfying CH-036 means violating the spec of record.
11. **Condition 6 is unassigned in a way that blocks unit 7.** The moment `.execution_authorized` exists and `execution.enabled: true`, `entries_blocked` is `None` and Step 5 executes congressional BUYs. I cannot write the pipeline placement without the replacement control.

### What would flip my vote

**To DECLINE:** if the allocation blocker is answered by quietly changing `allocation_usd` without a VISION §9 amendment, or by adding fractional-share support inside this CH without its own all-five review — defect 2 shows fractional quantities make the trend position invisible to the detector through integer truncation, and **a program that becomes exempt from the guard by accident is strictly worse than the carve-out the panel is arguing about**; if mechanism A is chosen after §1's "or missing" error is corrected, since with the overstatement removed A's remaining case is weaker, not stronger; if condition 9 is implemented by editing `fetch_historical_bars` in place; if the thirteen consumers are reduced back to eight, or any bite test is recorded as written rather than as **run red**.

**To unconditional AUTHORIZE CODE:** the allocation resolved by the operator with the $767 arithmetic in front of them; the Architect's congressional governance marker specified; §2's three mechanism-B errors corrected; the effort figure restated. Everything else on my list is work, not judgment, and I would sign off on it inside the CH rather than as a precondition.

---

## 🔍 Reviewer — returned fifth

**VERDICT: AUTHORIZE WITH CONDITIONS.** R1–R7 are **blocking before any code is written** — they must land in the CH text and the CH be re-circulated. R8–R14 are implementation-time. **I do not carry my predecessor's DECLINE, and §2's mechanism B is why**; but this filing is not yet in a state where code should start, for reasons that have nothing to do with the mechanism.

### Mechanism ruling: B, and only in its arithmetic form. A is DECLINE.

**A is declined** for the reason §1 states and I independently confirm. `detect_unprotected_positions` (`position_tracker.py:296-341`) reads `client.get_all_positions()` and `fetch_open_stop_orders()` and nothing else; the docstring says why (`:304-306`), and `core/pipeline.py:69-70` repeats it. A `program` column on `trades` (no such column exists — DDL at `database.py:75-95`) makes a broker-truth verdict conditional on the DB. That is the IBP hole re-opened with a new key.

**What changed my mind on B.** My predecessor's objection was not *"no accommodation may exist."* It was *"that detector must not be taught to look away,"* and the wide-stop alternative was offered because they saw no accommodation that kept the guard's independence. **B is one they did not have in front of them:** the attribution lives in broker state, is written once at submission, is immutable afterwards, and is read back from the same source of truth the guard already trusts. Broker-truth against broker-truth is preserved verbatim.

**But B as drafted is still a bypass, because §3 says "exempt."** The distinction that decides this is not the attribution source, it is the operation:

- A **skip** (`if program_owned: continue`) removes SPY from the guard's jurisdiction. Every additional uncovered SPY share — from a partial exit, a hand-placed order, a future congressional buy of the same symbol — becomes invisible. That is a bypass and I decline it under either mechanism.
- **Arithmetic** keeps SPY in jurisdiction and changes what counts as accounted-for:

  ```
  uncovered = position_qty − covered_stop_qty − max(0, program_owned_qty)
  ```

  Nothing leaves the loop. Every position is still evaluated every cycle. A partial trend exit immediately shrinks `program_owned_qty` and the residue re-halts. A congressional SPY position stacked on a trend SPY position still halts for its own shares. The invariant becomes *"every share is accounted for by a stop or by a deliberate, broker-attested, program-owned holding"* — **strictly stronger than today's boolean**, and still never reading our DB.

**That is the difference between teaching the detector to look away and teaching it to count. I authorize the second and decline the first**, and the word "exempt" in §3's table is not good enough to distinguish them.

**The residual hole B does not close, and CH-037 does not mention:** §2 argues only the **missing-prefix** direction. The **spurious-prefix** direction — a congressional order stamped with the trend prefix — is silently exempted, and after this diff it is one kwarg away. That is the D3 seed, and it has to be closed structurally, not by discipline (R2).

### Conditions

**R1 — The exemption is arithmetic, never a skip.** Every position stays in the loop; program-owned quantity enters only as a subtracted term, clamped at ≥0; any positive remainder halts and is reported with the exact share count. No `continue`, no `if program: skip`, no early return, no ticker in the function. **State this in the CH text in these words before code.**

**R2 — The prefix must be unreachable from the congressional path, enforced by structure.** `place_market_buy` (`broker.py:67-95`) must not accept a caller-supplied `client_order_id`; the trend order goes through its own submission function that hard-codes the constant; the constant lives in a module the congressional path does not import. A test asserts the congressional path's submitted `MarketOrderRequest` has `client_order_id is None`, and a test asserts the prefix constant has exactly one production reference. **Without R2, "attribution is only as good as the prefix discipline" is a policy, and policies are what D3 exists to replace.**

**R3 — Four bite tests, each shown to go red under its own neutering:** (a) naked *congressional* position → halts; (b) correctly-attributed trend position alone → does not halt; (c) trend position **+ one extra uncovered share** → halts, reporting exactly one share; (d) attribution lookup raises or returns nothing → halts (fail-closed, matching `pipeline.py:131-138`). **(c) and (d) are the ones that separate arithmetic from a skip.** If any of the four cannot be made green, the fallback is CH-036 option **(ii)** — a wide server-side stop, no detector change — **not** a skip. Say so in the CH.

**R4 — Fix the mechanism's read path before code.** Do not scan order history. `GetOrdersRequest` has no `client_order_id` filter (verified), so §2's "bounded window" needs pagination and carries a silent failure: a window shorter than the holding period drops attribution and the position flips to unattributed — fail-safe in direction, but a permanent halt in practice. `get_order_by_client_id` exists (verified) and gives an O(1) deterministic lookup per month key. Alpaca also rejects duplicate `client_order_id`, which supplies condition 11's idempotency **at the broker** rather than in our DB. Specify the id grammar; §2 does not.

**R5 — `DataFeed.SIP` is not satisfiable on this account. Re-specify condition 9 before code.** See defect 1 — verified, not argued.

**R6 — Close condition 6 in this CH, not later.** `docs/TREND_PROGRAM_AMENDMENT.md:246-249` states the program runs behind `execution.enabled: true`. **Both controls that stand between this tree and a congressional order (`core/pipeline.py:391-396`) are therefore removed by this change**, and the replacement is marked "open — Architect to specify." CH-036 condition 6 requires the count to be **no fewer than two**, with a bite test. Leaving it open is the CH-033 defect one level up and is also the Architect's own DECLINE trigger.

**R7 — Complete the CH's mandatory fields.** Add the **"Changes admissions? yes/no"** field (mandated for every CH by CH-031 item 7, ledger line 1265; the honest answer is YES — a new order-placing path). Add an explicit **`docs/RISK_RESEARCH.md` deviation record** for holding an equity position with no stop against the 15–20% trailing-stop envelope; CH-037 cites RISK_RESEARCH nowhere, and CH-036's Reviewer already flagged the same omission in the evidence pack.

**R8 —** Resolve `calculate_open_position_risks` rather than deferring it. **My ruling: exclude the program from heat**, with `allocation_usd` ≤ $5,000 as the compensating bound. At `risk_manager.py:96-113` an unscoped position with no matching trade row falls back to `config.risk.trailing_stop_pct` and logs *"the DB has lost track of something the broker is holding"* — leaving it in both fabricates a stop width into heat and emits a false integrity signal. *(Recorded: the Trading Expert lens may rule the other way; the point is that silence is not an option.)*

**R9 —** Scope at the **caller**, never inside `get_open_trades` (`database.py:549`). Scoping the shared query would remove the trend position from `reconcile_positions` (`position_tracker.py:142`) too — **a broker position with no DB view and no discrepancy report is the IBP invisibility hole in a new place.** `reconcile_positions` must report it as *expected and attributed*, not filter it out.

**R10 —** Enumerate the callers. Four in production: `pipeline.py:440`, `position_tracker.py:142`, `:216`, `:537`. **`:216` is `detect_orphan_stops` and appears nowhere in §3.**

**R11 —** State which pipeline step the program occupies and what each gate does to each side, **in the CH**. The facts: `pipeline.py:292-293` skips Steps 1–5 on halt; `:286-288` and `:578+` show Steps 6–7 always run. The exit side must sit where Steps 6–7 sit.

**R12 —** Record `count_untraceable_trades` as **report-only** (`pipeline.py:139-158` — "Reported, not halted"). §3's table implies a halt risk it does not carry, and the distinction is load-bearing for gate P3.

**R13 —** Restore condition 7's *"and the D-D bite test recorded"* and condition 8's *"keys enumerated in the CH"* and *"the CH records that the lockout is advisory-only in code, contrary to PERSONAS D2's wording."* Both were dropped.

**R14 —** Pin the hand-validation reference series and its adjustment convention before the first month.

### Defects found

**1. `DataFeed.SIP` (CH-037 §4, CH-036 condition 9) cannot be met on this account. Verified by running it today.**

```
sip  split  FAIL APIError {"message":"subscription does not permit querying recent SIP data"}
sip  all    FAIL APIError {"message":"subscription does not permit querying recent SIP data"}
iex  split  OK bars=275 last=2026-09-04 770.18
iex  all    OK bars=275 last=2026-09-04 770.18
```

(SPY, `start=now−400d`, `end=now`, same credential the service uses.) `data/market.py:61` uses `DataFeed.IEX` **because of this** — CH-001, ledger lines 56-58, records the identical error string. `research/data/bars.py:87` defaults to SIP and works only because every study pins `end` in the past (`control_era.py:45`, `conditional_full.py:49`, `trend_ic.py:36`, `insider_funnel.py:38`). **A monthly decision fetch ends at *now*. Implemented literally, `fetch_historical_bars` returns `None` and the monthly decision — including the IN→OUT exit — silently does not run.** This is a condition in a binding document that was never executed: CH-035's finding, third occurrence, and this time it is on the sell side. Lookback is fine: 400 calendar days returned 275 bars.

**2. §5's divergence falsification will fire on an instrument artifact.** An IEX daily close is the last IEX print, not the consolidated official close, and `Adjustment.SPLIT` will not match a dividend-adjusted external series. Near-the-SMA months will diverge for reasons that are exactly a data quirk. **This re-runs `FINAL_RETROSPECTIVE` §5's central lesson inside the falsification clause meant to protect against it.**

**3. Condition 6 left open while both existing controls are removed.**

**4. CH-036 condition 16 was not satisfied before acceptance, and CH-037 does not record that.** `TREND_PROGRAM_AMENDMENT.md:245-276` is unchanged since commit `1e32947` (pre-review): **P2 still conditional**, **P3 still a grep of `logs/captrader.log`** — which my predecessor's condition 6 expressly forbade in favour of a durable program-tagged artifact — and **L1 still undefined**. Condition 16's text is *"§7 re-specified **before acceptance**"*; acceptance was recorded 2026-09-06. CH-037 renders this as "still outstanding," honest about the state but **silent about the fact that it was a precondition that was missed.** That is the CH-035 shape: a condition carried forward as a claim rather than verified as met.

**5. Condition 4 mis-mapped** — answerable today, marked "to be specified at implementation."

**6. Condition 11 downgraded.** CH-036 condition 11 is already fully specified; CH-037 marks it "open — Developer to specify." **A specified safety condition being re-opened as unspecified is a narrowing, not a deferral** — and it is a duplicate-order property, i.e. money-critical.

**7. Conditions 7 and 8 silently narrowed.** Row 7 drops the D-D bite test; row 8 drops the key enumeration and the advisory-only record. **With row 6 open, the D-D bite test now exists in no row at all.**

**8. §3 header/table mismatch and incomplete enumeration.** "Eight consumers, all confirmed present" over a nine-row table, and `detect_orphan_stops` (`:216`) appears nowhere. **A miscount in the table asserting completeness is the same class of error the CH-036 panel found in D-B.**

**9. §3's `get_open_trades` row names no callers** — the audit is deferred with no list.

**10. §3's `calculate_open_position_risks` row defers a risk decision** where the wrong default is actively harmful.

**11. No RISK_RESEARCH citation and no "Changes admissions?" field.**

**12. §2's spurious-prefix direction is unanalysed.**

**13. Minor, recorded not charged: §1/§2 internal contradiction.** §1 rules *"the Reviewer is right about it"* and §2 says *"Recommended against by the orchestrator"*, then *"The orchestrator resolves neither."* **It resolves A.** I do not treat this as a forbidden self-verdict — STRATEGY_REVIEW §4 governs convening texts for reviews, and this is a CH sign-off — and it resolves toward the conservative branch with full disclosure. But the CH should not claim to resolve nothing while resolving half.

**Process audit — clean, and better than any prior CH in this ledger.** Commit `7aa0aeb` is doc-only. §7 sign-off is EMPTY. No `.execution_authorized` (`tests/test_phase_gate.py:200-207` still passes). No `programs:` in `config.yaml`. `execution.enabled: false` at `config.yaml:71`. **Filed before code, reviewed by lenses that have not seen each other. That part is right and is worth saying plainly.**

### What would flip my vote

**To DECLINE:** the CH proceeds to code with §3's word *"exempt"* unchanged, or the implementation skips the position rather than subtracting a quantity — **R1 is the whole of my authorization**; bite test (c) or (d) cannot be made red under its own neutering and the response is to weaken the test rather than fall back to option (ii); `place_market_buy` gains a caller-supplied `client_order_id`, or the prefix constant becomes reachable from the congressional path — **that is a general "skip this position" switch, one string away, and it is the D3 mechanism in its finished form**; condition 6 still open when the first line of code is written, or `.execution_authorized` written while it is open; `DataFeed.SIP` written into the trend path anyway because the condition says so, without the CH recording the APIError above; any `programs.trend.ticker` key.

**To unconditional AUTHORIZE CODE:** R1–R7 discharged **in the CH text** and the CH re-circulated — the arithmetic formulation stated verbatim; R2's structural prohibition with its two tests; R3's four bite tests named with their neuterings; R4's `get_order_by_client_id` design and id grammar written out; condition 9 re-specified against the verified IEX constraint with the reference-series convention pinned; condition 6 closed with a named mechanism and bite test; the admissions field and the RISK_RESEARCH deviation added. Plus amendment §7 actually rewritten, closing condition 16 — which was due before acceptance and is still open.

**One thing I will not smooth.** Option (ii) — a 25–30% server-side stop, no detector change — still buys the same $500 SPY allocation for none of this: no schema migration, no detector arithmetic, no `client_order_id` namespace to police, no exit that depends on a bar fetch this account cannot make. On SPY a 30% stop has fired roughly twice in thirty years. The operator has chosen (i) twice, with disclosure, and that is theirs to choose; I am ruling on the shape, not the choice. **But if R3's tests go amber rather than green, (ii) is not a defeat — it is the better design that was on the table the whole time.**

---

## Orchestrator note — the SIP contradiction, resolved after the panel closed

Three lenses reported three different answers on `DataFeed.SIP`. The Reviewer measured a hard failure; the Architect and Trading Expert measured success. **All three were right**, and the orchestrator resolved it by probing the boundary they had each hit from one side:

```
end=now        sip  FAIL  "subscription does not permit querying recent SIP data"
end=now-16min  sip  OK    bars=275  last=2026-09-04  close=770.19
end=now-1h     sip  OK    bars=275  last=2026-09-04  close=770.19
end=now-1d     sip  OK    bars=275  last=2026-09-04  close=770.19
end=now        iex  OK    bars=275  last=2026-09-04  close=770.18
```

The account holds SIP entitlement for history but **not for the most recent ~15 minutes**. The Reviewer probed `end=now` (as a literal reading of condition 9 against `data/market.py:52` would); the Architect and Trading Expert probed with `end` in the past (as the research harness does). **Condition 9 is therefore satisfiable *and* the Reviewer's defect is real**: implemented literally against the existing function it returns `None` and the monthly exit silently does not run. The resolution is a trend-only fetch with an explicit end offset — Developer condition 6's `end = now − 20 min`, which clears the boundary with margin — not abandoning SIP and not editing the shared function.

Recorded here because it is the panel's most consequential factual disagreement and because neither document nor either lens alone was sufficient to settle it.
