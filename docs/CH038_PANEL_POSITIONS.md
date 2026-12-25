# CH-038 — panel positions, recorded in full

**This file holds two panels.** The first, below, ruled on CH-038 as originally
filed. The second — *"SECOND PANEL — on the revision"*, further down — ruled on
the revision that answered it. Both are recorded verbatim and unsmoothed, and
**this file governs** where it and the ledger synthesis differ.

---

**Convened** 2026-09-22 by the orchestrator, as lead, on **CH-038: Trend Program
implementation under D-B option (ii)** (`docs/CHANGE_HYPOTHESIS.md`, from the
CH-038 heading).

**Five independent Opus subagents, none with sight of the others.** Each was
given its lens, the CH, the survey, the CH-036 conditions, and the instruction
to verify every claim against the code rather than accept it. Each was told
that a 5/0 was the expected outcome and was therefore worthless as a signal,
that the value of its position lay in its conditions and in what it found
wrong, and that it must state **what would change its mind** in terms that
would be quoted verbatim.

**This file governs.** The ledger entry is a synthesis; where the two differ,
this file is the record. It exists because CH-036's Reviewer listed, among the
conditions that make a verdict non-binding, that *"the panel's positions are
summarized rather than recorded"* (`docs/CH036_PANEL_POSITIONS.md:206`).

## Result

| Lens | Verdict | Blocking conditions |
|---|---|---|
| 🎯 PM | AUTHORIZE WITH CONDITIONS | 10 (B1–B10) |
| 🏗️ Architect | AUTHORIZE WITH CONDITIONS | 9 (B1–B9) |
| 📈 Trading Expert (lead) | AUTHORIZE WITH CONDITIONS | 10 (B1–B10) |
| 💻 Developer | AUTHORIZE WITH CONDITIONS | 10 (C1–C10) |
| 🔍 Reviewer | AUTHORIZE WITH CONDITIONS | 14 (R1–R14) |

**5/0 AUTHORIZE WITH CONDITIONS on position. Read the conditions, not the
count.** The CH-036 panel split 3/2 on mechanism with the PM and the Reviewer
pre-committed against option (i); CH-038 implements the branch those two
argued for, so unanimity here was predicted in the CH's own §11 before the
panel was convened.

**Effort ruling (binding, Developer lens governs per CH-036): 13–16 days,
point estimate 14.5.** The lead's advisory 8–11 was an understatement of five
to six days. The saving against option (i)'s 13–17 is **half a day to a day
and a half**, not seven.

## What the panel found that the lead had not

Recorded here because it is the reason the panel exists.

1. **The cost figure that justified the (i)→(ii) reversal is wrong in three
   ways.** The Trading Expert re-derived it from the monthly closes rather than
   accepting a number attributed to its own lens: the 1987 stop fires 19 Oct
   against a 30 Oct month-end — **nine sessions, not one**; the "~6pp" prices a
   30% stop (8–12pp) and not the band, since 25% costs 0–4pp; and n = 1 gives a
   Poisson 95% interval of once per 1,800 years to **once per 8 years**.
2. **Three risk-engine inputs are derived from broker positions, not database
   rows**, so no `program` column can scope them (Architect, Reviewer,
   Developer, independently). The lead's governing rule assumed measurements
   read the database.
3. **`TradeRecord.signal_id` is a required `int`**, so a trend close raises
   inside `process_closed_positions` and abandons every congressional row later
   in the same batch (Architect, Trading Expert, Developer, independently).
4. **The exit sequence cannot execute at the broker.** Measured on the live
   paper account: `qty_available = 0` on both open positions.
5. **A second, unscoped implementation of the measurement §5 protects** lives in
   `research/studies/benchmark_comparison.py:70` and generates the scorecard.
6. **Putting $5,000 of SPY into the account whose return is compared to SPY**
   does not corrupt a count; it dissolves the comparison (Reviewer).

---

# 🎯 PM lens — verbatim

## VERDICT

**AUTHORIZE WITH CONDITIONS**

The *design* is in scope and is the branch I am on record wanting: option (ii) is inside CH-036's own three-way authorization, it touches no guard, and it does not exceed "implementation CH + PAPER phase only." Nothing in CH-038 requests live, a marker, or an `execution.enabled` flip.

The *document* is not yet an implementation CH. It addresses **6 of CH-036's 20 conditions** and enumerates code for **2 of the 6 S14 stories** while titling itself `(S14.1–S14.6)`. Its superseded predecessor, CH-037, carried a header schema, a falsification section, and a full 20-row condition-coverage table (`docs/CHANGE_HYPOTHESIS.md:2238-2260`). CH-038 carries none of those. That regression, in a CH filed *after* the one it replaces, is my central finding. My conditions are not polish; they are the difference between a design note and a document code can be written against.

## BLOCKING conditions

**B1 — §6's `trading_halted` rule contradicts CH-036 condition 4 and STORY_MAP S14.2. Strike it and replace with the asymmetry.**
CH-038 §6 says the trend step is *"skipped whenever `trading_halted` is set."* CH-036 condition 4 says: *"The trend evaluation and the IN→OUT sell sit outside the `trading_halted` gate; the drawdown halt is asymmetric in code (blocks OUT→IN buys, never blocks or defers a sell)."* STORY_MAP `docs/project/STORY_MAP.md:540` says the same. Condition 4 was never withdrawn — CH-036's revision note softens *condition 5* to "measurement separation"; it does not repeal 4.

This is not academic. `trading_halted` is set True by `_enforce_stop_coverage` returning True (`core/pipeline.py:280`), which fires on *any* uncovered position — including a congressional one — and also on a **broker API exception**, which fails closed (`core/pipeline.py:132-138`). Under CH-038's rule, a transient Alpaca error or a naked IBP/NVDA/UBS share at the month boundary suppresses the trend exit; S14.1 says a month that rolls over un-evaluated is *"skipped, never backfilled."* The 25–30% stop means this is no longer unsurvivable, but it converts a drawdown-control program into buy-and-hold-with-a-27%-stop precisely during a drawdown. Steps 6–7 already run outside the halt gate (`core/pipeline.py:577-601`); that is the region condition 4 points at.
Condition 4 also requires *"the CH states which step the program occupies and what each gate does to each side."* CH-038 names no step number and gives one blanket rule for both sides. Both must be in the text.

**B2 — §7 bite test 1 is vacuous as written. It cannot go red.**
`scripts/push_state.py:46` sets `GATE_B_REQUIRED = 1`, and `:145` computes `passed = completed >= GATE_B_REQUIRED`. The live DB currently returns **completed = 6**. A contaminating trend close takes 6→7; `passed` stays `True`. *"A closed trend row must make the Gate-B assertion fail"* is unachievable — the assertion is already satisfied and monotonic. This is exactly the failure `feedback_verify_tests_bite` names: an assertion that passes vacuously because nothing reaches it. The bite test must assert on `count_completed_cycles()`'s **integer**, not on `_build_gate_b()["passed"]`. Relatedly, §5's claim that this is *"the count that says the observation reached n = 8 and is complete"* attributes to the code a semantic it does not have: nothing in the repo compares against 8. The n=8 target is a ledger fact, not a code assertion. Correct the sentence.

**B3 — a condition-coverage table for all twenty CH-036 conditions, in the CH text, before the first line of code.** CH-037 had one; CH-038 dropped it. Unaddressed, by number: **4** (see B1 — contradicted, not merely absent), **6** (deferred as Q4 — see B4), **7** (`.execution_authorized` naming CH-036 *and* CH-038), **10** in part (no duplicate-submission test; **no "the program writes its own close record"** — see B6), **11** in part (no `UNIQUE` month key; drills not stated to run on the live paper service), **12** (`last_evaluated_month` persisted, consulted at every scan, ET date; `price` in `floor(allocation/price)` defined; late-cycle tolerance — **entirely absent**), **13** (SPY as a module-level constant, no ticker key — **absent, and it is the Trading Expert's stated DECLINE trigger**), **14** (failed/missed IN→OUT sell escalates until flat — absent), **16** (amendment §7 re-spec: P2 mandatory, P3 durable program-tagged artifact, L1 defined or struck, termination clause, non-performance stop criterion — absent; CH-038 has **no falsification section at all**), **17** (`test_the_real_working_tree_is_not_authorized` replaced in the same commit, never deleted — absent), **19** (smoke test on the live service; restart observed not to re-fire a decision — absent), **20** (CH-032 conditions 3–4 untouched, D-E reaffirmed — absent). Condition **8** is addressed only partially — see B5. Each must be marked *addressed here* / *deferred to the live CH with reason* / *struck with reason*. "Deferred to the live CH" is acceptable for 18; it is not acceptable for 12, 13 or 14.

**B4 — §10 Q4 is not an open question. It is a binding condition being re-litigated, and it must be struck from §10 and answered in the text.**
CH-036 condition 6 already settled it: *"`programs.congress.enabled: true` requires a CH-033-shape governance marker naming a strategy-review CH (or `validate_execution_authorization()` scoped per program); the count of independent controls between the tree and a congressional order is no fewer than today's two; a bite test neuters the switch and goes red."* S14.3 (`docs/project/STORY_MAP.md:546-550`) already specifies the answer in detail, including `program` as a **required positional**. CH-037's PM/Architect/Reviewer made this blocking independently (`docs/CHANGE_HYPOTHESIS.md:2320`). Putting it back to the panel as a question is a governed decision masquerading as an implementation detail, and it is the single item in CH-038 that most exceeds "implementation." Today `validate_execution_authorization()` takes no argument (`strategy/phase_gate.py:156`); CH-038 §6 does not list `strategy/phase_gate.py` as touched at all.

**B5 — §6 drops `execution` from the hash and omits the bless entirely.**
CH-036 condition 8: *"`programs` (and `execution`) enter `strategy_config_json()`… the D-H bless is **implemented** as an attestation path recording the authorizing CH and updating `clean_config_hash`, with hash before/after and keys enumerated in the CH; the CH records that the lockout is advisory-only in code."* CH-038 §6 says only *"`programs` added to `strategy_config_json()`."* Verified: `core/config.py:200-205` hashes `technical`, `risk`, `congress`, `claude` — `execution` is absent, so CH-038's D-H-is-false claim is correct but its remedy is half the condition. And the lockout's advisory nature is real and must be recorded: `strategy/drawdown.py:238-250` **auto-adopts a changed hash as the new clean snapshot whenever equity ≥ HWM**, with no attestation and no operator in the loop. Adding `programs` would therefore silently re-baseline. Hash before/after and the enumerated keys go in the CH text.

**B6 — the trend close record is unspecified, and the existing close path cannot produce it.**
Condition 10 requires *"the program writes its own close record."* CH-038 omits it, and §3.2 compounds the omission by leaving `check_stop_orders` and `process_closed_positions` unscoped as though they will handle the exit. They cannot: `check_stop_orders` iterates `get_open_trades()` and only closes a row when its **stop order** reads FILLED (`execution/position_tracker.py:537-576`). A market-sell exit never sets that. Consequences, all cycle-repeating: the trend row stays `open` forever with `closed_at`/`realized_pnl` NULL; `reconcile_positions` logs *"Trade in DB but not in Alpaca: SPY"* every cycle (`execution/position_tracker.py:150-153`); and once the row *is* closed, its now-unlinked stop id makes the outstanding stop an orphan under `detect_orphan_stops` (`execution/position_tracker.py:216-241`). The CH must specify who writes the close record, and the sell→cancel ordering and its failure branch (§2 says *"then cancel the outstanding stop"* — a live sell-stop against zero shares is not a benign residue in a long-only account).

**B7 — the consumer table is incomplete, and it drops the two rows its own LEAD REVIEW flagged.**
§3.1 + §3.2 disposition 14 of the survey's 16 rows. Missing: row 12 `ai/post_trade_reflection.py:33` (punted to Q2 — see below) and **row 2 `get_trades_by_politician`**, which LEAD REVIEW **C4** explicitly downgraded to DEPENDS because its SAFE verdict *"assumes a trend row carries no `politician_name`. No schema decision exists yet."* CH-038 never mentions it. The lead wrote C2 — *"a confident summary line the body does not support"* — and then the body reproduced the defect. Every one of the 16 rows gets an explicit disposition in §3.

**B8 — condition 5 says "every consumer… with a bite test each." Five of the seven scoped consumers have none.**
§7 covers `count_completed_cycles` and `count_trades_this_week`. `calculate_open_position_risks`, `count_untraceable_trades`, `get_trades_by_ticker`, `get_weekly_trades`, `get_open_position_count` get scoped with no test that goes red when the scoping is neutered. Separately: CH-038 declines to scope five of the eight consumers condition 5 names by hand (`get_trades_missing_stops`, `reconcile_positions`, `check_stop_orders`' missing-stop path, `process_closed_positions`, and `get_open_trades` at its safety call sites). I **agree with that substitution on the merits** — CH-036's revision note reduced condition 5 to measurement separation, and §3.2's argument on `get_trades_missing_stops` is correct (`data/database.py:421` matches only a NULL/empty stop id, so a row recording its stop never matches; scoping it would blind the path to a trend position that *lost* its stop). But the substitution must be declared as a deviation from the condition's enumerated list, with that reasoning, not performed silently.

**B9 — §6 omits S14.1's `trend_decisions` table and all of S14.3, S14.4, S14.5 and S14.6.**
The title claims S14.1–S14.6. S14.1 requires *"State persisted in a `trend_decisions` table with the ten closes, the mean, the price and the timestamp"* and *"a unit test reproduces a hand-computed fixture to the cent"* — neither is in §6 or §7. §4's *"the database row is written before the order is submitted"* conflates the trades row with condition 11's decision row. S14.3 (program switches) is absent. S14.4 (a row on every evaluation including no-action; a Telegram message on every decision day) is absent. S14.6 (operational gates in `phase_gate.py`) is absent. Either §6 covers them or the title is narrowed to the stories it actually implements and a follow-on CH is named.

**B10 — restore the template header and a falsification section.** CH-038 is a `type: implementation` CH, not a strategy review, so the ledger's template fields apply (`docs/CHANGE_HYPOTHESIS.md:27-39`; the §5.5 variant exemption at `:16-19` covers strategy reviews only). Missing: Type, Authorized by, Prompt version, Config hash before/after, Hypothesis, **Falsification criterion**, Observation window. CH-037 carried all of them at `:2191-2195` and `:2238-2246`.

## NON-BLOCKING observations

1. **The `program` column is not scope creep.** CH-036 condition 5 authorizes it in terms — *"Program-owned shares are first-class (a `program` column or table)"* — and S14.2 (`docs/project/STORY_MAP.md:538`) restates it. Confirmed absent from the live schema (`trades` has 19 columns, no `program`). I raise no objection to it or to caller-side scoping as a category.
2. §3's framing rule — *"The guards see every position. The measurements see only their own program"* — is the right rule and is the strongest thing in the document. It is what I asked for at CH-036 and it is worth preserving verbatim into the implementation.
3. §8's advisory 8–11 days with effort explicitly governed by the Developer lens is correct process and a direct answer to what went wrong at CH-037.
4. §11's refusal to treat a 5/0 as evidence is correct and should stay in the merged text.
5. STORY_MAP §14 has already been corrected for the reversal (`:516`, `:532-542`) — CH-037's blocking item 4 is discharged. CH-038 should say so rather than leaving it ambiguous.

## WHAT WOULD CHANGE MY MIND

*I authorize with conditions. I flip to **DECLINE** if the CH is revised in any of these three ways:*

**(a) If B1 is resolved by amending STORY_MAP S14.2 or CH-036 condition 4 to match the code, rather than amending the code to match the spec.** Condition 4 was written by a panel; Critical Rule 6 makes the Story Map the spec. Changing the spec to ratify a convenient implementation placement is the inversion this project has recorded eleven times, and I will not sign it.

**(b) If any of B3's missing conditions — specifically 12, 13, 14 or 16 — is marked "to be specified at implementation" or "open — <lens> to specify."** CH-037 used exactly those phrases for conditions 4, 6, 11 and 12 (`docs/CHANGE_HYPOTHESIS.md:2255-2259`) and its own panel made that blocking. A condition deferred past the CH text is a condition the code will define.

**(c) If a `programs.trend.ticker` key appears, or if any scoping — of any kind, for any reason — is proposed inside `detect_unprotected_positions`, `_enforce_stop_coverage`, the drawdown halt, or the Tinker Lockout.** My CH-036 condition 4 stands unchanged: *"`detect_unprotected_positions` may not be weakened, ticker-exempted, made configurable or program-scoped."* The entire value of option (ii) is that it never needs to.

## ANSWERS TO §10's OPEN QUESTIONS

**Q1 — stop width 25% or 30%.** Properly the Trading Expert's call; I take no position on the number. **My condition is procedural:** the CH text must name **one** figure before the first line of code, with the `RISK_RESEARCH.md` §3.2 deviation recorded against that figure and not against a band. §9 currently reasons about "25–30%", and an implementation CH that ships a range is a dial the operator can turn later without a CH.

**Q2 — post-trade reflection on a trend close.** *This is a scope decision the CH should have settled, not deferred.* S8.2 is a shipped MVP story whose acceptance criterion is a reflection on **every** position close; suppressing it for one program changes an MVP acceptance criterion, and Critical Rule 6 says new scope updates the doc first. My position: **suppress, at the caller in `core/pipeline.py:594-596`, and add the suppression as an explicit S14.2 acceptance criterion via a STORY_MAP edit in the same commit.** Note the question is partly moot until B6 is answered — the trend exit never reaches Step 7 today, because Step 7 consumes `process_closed_positions`' output and that path is stop-fill-driven. Note also the survey's stated failure mode for this row is wrong: `generate_post_trade_reflection` logs a **WARNING** and returns `None` on missing context (`ai/post_trade_reflection.py:34-37`), not an ERROR.

**Q3 — backfill value and `NOT NULL`.** *Also not deferrable, and the answer is forced.* **`NOT NULL DEFAULT 'congress'`, with every existing row backfilled to `'congress'` in the same migration.** If the column is nullable, a row with `program IS NULL` is matched by neither `= 'congress'` nor `= 'trend'`, so every scoped consumer in §3.1 silently **under**-counts — including `count_completed_cycles`, which would under-report CH-032 condition 3's n. §5 argues correctly that over-counting that number is the most consequential defect in the CH; a nullable column creates the same corruption in the other direction, and silently, which is the property §5 itself identifies as the recurring failure mode. Q3 also determines whether the survey's row-2 SAFE verdict survives (LEAD REVIEW C4) — settle it and B7 resolves with it.

**Q4 — a governance marker for `programs.congress.enabled`.** **Already answered, and not the panel's to reopen.** CH-036 condition 6 and S14.3 both specify it: `validate_execution_authorization(program)` with `program` a required positional, a `program: <name> — CH-NNN` line in `.execution_authorized`, a stated control count of no fewer than today's two (S14.3 says three), and a bite test that neuters the per-program scoping and goes red. `execution.enabled` does **not** already cover it: it is a single account-wide boolean, and the whole point of S14.3 is that enabling one program cannot enable the other. See B4.

## ERRORS FOUND IN CH-038

1. **§6, the `trading_halted` clause — contradicts binding condition 4 and STORY_MAP S14.2.** `core/pipeline.py:280`, `core/pipeline.py:577-601`, `docs/CHANGE_HYPOTHESIS.md:2144` (condition 4 in the CH-036 verdict list), `docs/project/STORY_MAP.md:540`. See B1.
2. **§7 test 1 — the specified assertion cannot fail.** `scripts/push_state.py:46` (`GATE_B_REQUIRED = 1`), `scripts/push_state.py:145`; live DB `completed = 6`. See B2.
3. **§5 — "the count that says the observation reached n = 8".** No code compares against 8; `_build_gate_b` compares against 1 (`scripts/push_state.py:145-147`). The n=8 target exists only in the ledger and CLAUDE.md. As written, the sentence asserts a code property the code does not have.
4. **§6 config row — drops `execution` from the required hash change.** Condition 8 requires both; `core/config.py:200-205` confirms both are currently absent. See B5.
5. **§3.2 — listing `check_stop_orders` and `process_closed_positions` as consumers that "must continue to see every row" implies they will handle the trend exit. They cannot.** `execution/position_tracker.py:537-576` closes a row only on a FILLED **stop** order. See B6.
6. **§3 — two of the survey's sixteen rows are silently dropped**, including row 2, which the CH's own LEAD REVIEW C4 downgraded to DEPENDS (`docs/worknotes/SURVEY-002-trade-consumers.md`, C4). See B7.
7. **§3.1 citation, minor** — `ai/weekly_reflection.py:81` is the *import* of `get_weekly_trades`; the call site is `ai/weekly_reflection.py:88`. (`:91` for `get_open_position_count` is correct; `core/pipeline.py:440` for `calculate_open_position_risks` is the argument line, the call opens at `:439`.) Cosmetic, but this ledger has twice turned on exact citation.
8. **§3.2 citation, minor** — `data/database.py:409` is the `def` line; the `WHERE` clause quoted is at `data/database.py:421`. The substantive claim is **correct and I verified it**: the predicate is `alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = ''`, so the survey's row-4 CONTAMINATED verdict is wrong and correction C1 stands.

**Verified and found accurate:** `data/database.py:981` (query quoted exactly), `scripts/push_state.py:143` is the only in-repo caller of `count_completed_cycles`, `core/pipeline.py:58` and its docstring quotation (verbatim), `execution/position_tracker.py:296` and its broker-truth-against-broker-truth behaviour, `core/pipeline.py:144`, `core/pipeline.py:437`, `ai/reflection.py:32`, `scripts/push_state.py:110`, the absence of `place_market_sell` from `execution/broker.py` (only `place_market_buy`, `place_trailing_stop`, `execute_trade`), `data/market.py:44-62` using `DataFeed.IEX` with no adjustment, and the absence of any `programs` section from `core/config.py` and `config.yaml`.

---

# 🏗️ Architect lens — verbatim

## VERDICT

**AUTHORIZE WITH CONDITIONS**

The branch choice is right and the layering is mostly right. But CH-038's governing rule is **not sufficient**, and I found three places where the code contradicts what the CH asserts — one of which takes down congressional position-closing, not just trend measurement. It also silently drops a CH-036 condition that its own predecessor panel had already specified and made blocking.

## BLOCKING conditions

**B1 — `TradeRecord` cannot represent a trend row, and the failure is not confined to the trend program.**
`core/models.py:229` declares `signal_id: int` — required, non-nullable. `execution/position_tracker.py:602-620` constructs a `TradeRecord` for **every** filled stop returned by `check_stop_orders`. CH-038 §3.2 correctly says `check_stop_orders` and `process_closed_positions` must see every row — so when the 25–30% backstop fires, `process_closed_positions` builds a `TradeRecord` from a row whose `signal_id` is NULL and raises `ValidationError`. That raise is caught by the **single** try/except wrapping all of Step 6 (`core/pipeline.py:566-573`), so `closed_trades` comes back empty and **every other filled stop in that batch is never processed at all**: `update_trade_close` never runs, the DB says open, the broker says sold. IBP/NVDA/UBS are exactly the rows in that batch.

Required: `signal_id: int | None` on `TradeRecord` (or an explicit trend-shaped record type), with a test that `process_closed_positions` processes a congressional stop fill **and** a trend stop fill in the same list and closes both. `core/models.py` appears nowhere in §6's "new code required" table.

**B2 — the three risk inputs that matter are derived from broker positions, and no `program` column can scope them.**
CH-038 §3.1 says scoping `calculate_open_position_risks` fixes "trend risk enters portfolio heat". It does not. The function iterates **`positions`** (`strategy/risk_manager.py:125`), which is `sync_positions_from_alpaca(paper)` — broker truth (`core/pipeline.py:435`). Scoping the `open_trades` argument to `program='congress'` leaves SPY in `positions`, finds no matching leg, falls through to `stop_pct = default_stop_pct` at `risk_manager.py:131`, logs *"The DB has lost track of a position the broker holds"* every cycle forever (`:132-136`), **and still adds SPY's risk to heat** (`:137`). The proposed fix makes the diagnostic worse and the number no better.

Two more, in neither the survey nor CH-038 — SURVEY-002 surveyed the `trades` table by construction and structurally could not see them, and CH-038 inherited the blind spot while asserting *"the two maps agree"*:
- `current_positions = len(positions)` (`core/pipeline.py:438`) → a trend SPY holding consumes one of the **max 5 position slots**.
- `calculate_ticker_exposure(positions)` (`core/pipeline.py:445`, `risk_manager.py:164`) → trend SPY counts against the per-ticker concentration cap for a congressional SPY buy.

This is the lead's own correction C3 repeated: a trades-table survey missing the broker-truth consumers. Required: either ticker→program attribution at the position level (which §8 declares dead), or — my preferred, far simpler answer — **a Pydantic model-validator in `core/config.py` that rejects a config where `programs.congress.enabled` and `programs.trend.enabled` are both true**. Five lines, fails at load, makes the two populations disjoint in time so "measurements see only their own program" becomes true by construction rather than by 7 hand-placed `WHERE` clauses. Relaxing it is then a CH of its own. Either way the CH must stop claiming DB scoping fixes heat.

**B3 — the trend step must be split in two. As specified in §6 it cannot exit in the case the exit exists for.**
§6 places one step "after the guards… skipped whenever `trading_halted` is set". `trading_halted` is set by the drawdown check (`core/pipeline.py:255-276`) and by `_enforce_stop_coverage` (`core/pipeline.py:279-280`). A 20% drawdown is precisely when the 10-month rule reads OUT; gating the exit on it means the program rides down to the 25–30% trailing stop. That **converts the backstop into the exit**, contradicting §2's own words: *"A **backstop**, never the exit."* Worse, `_enforce_stop_coverage` returns `halt=True` for a naked **congressional** position — so IBP losing its stop suppresses the trend program's exit. That is the exact shape of option (i)'s rejected failure mode, relocated.

Exact required placement:
- **Trend EXIT** — immediately after `_enforce_stop_coverage` (`core/pipeline.py:279`), in the same always-runs tier as Steps 6–7, ungated by `trading_halted` and ungated by `entries_blocked`. Not after Step 7: reflections make Claude calls that take minutes and can raise.
- **Trend ENTRY** — same point, gated on `not trading_halted` and on its own authorization (B4). It must **not** live inside Step 5's `elif not trading_halted:` block (`core/pipeline.py:398+`), which shares the `_consume_capacity` closure and `equity_for_risk`.
- **Neither before `_enforce_stop_coverage`**: opening a position after the cycle has already asserted coverage creates a naked window inside a cycle that declared itself clean.

**B4 — CH-036 condition 6 is demoted to an open question (§10 Q4). It was a specified, blocking condition.**
`strategy/phase_gate.py:156` `validate_execution_authorization()` takes **no program argument** and accepts **any** `CH-NNN` match (`:181`). Today two independent controls stand between this working tree and a congressional order (`core/pipeline.py:391-396`): `execution.enabled=false` and the absent marker. Writing `.execution_authorized` naming CH-038 removes one of them for **both** programs. `docs/project/VISION.md:86` binds the outcome: *"Each program has its own switch…; enabling one cannot enable the other."* CH-037's Architect already specified the fix (per-program `validate_execution_authorization(program)`, a `program: <name> — CH-NNN` line in the marker, control count 3) and CH-037 made it consolidated blocking condition #2 — *"written into this CH before the first line of code."* §8 enumerates what dies with option (i); condition 6's specification is **not** on that list, so its disappearance is unexplained. It must land in CH-038's text, with its bite test, before any code.

**B5 — §4's idempotency rule is not achievable with the current API, and bite test 4 cannot pass.**
"The database row is written **before** the order is submitted" is achievable for the buy leg — `place_market_buy` has `on_submitted` (`execution/broker.py:73-77, 107-115`). It is **structurally impossible** for the stop leg: `place_trailing_stop` (`execution/broker.py:194-224`) has no such hook and the id is only knowable after submit. So the §7 test-4 drill (kill between buy fill and stop ack, restart) converges to **two** stops, not one: the row's stop id is NULL → `get_trades_missing_stops` matches (`data/database.py:409`) → `retry_missing_stops` places a second stop → 2× sell coverage on a 1× position, and `detect_orphan_stops` will not clean it up (WARN-only by default, `position_tracker.py:200-203, 262-267`, and the `symbol in db_tickers` branch at `:245` explicitly declines to classify it as an orphan).

Minimal new primitive, and it is available: a deterministic `client_order_id` per `(program, month, leg)` written to the row before submit, resolved on restart with `TradingClient.get_order_by_client_id` — **verified present in the installed alpaca-py 0.43.4**, and `client_order_id` is accepted on both `MarketOrderRequest` and `TrailingStopOrderRequest`. §8 killed the reserved namespace as a casualty of option (i); the *attribution* use died with (i), the *idempotency* use did not. Nothing branches on the id, so CH-037's Reviewer's structural objection ("attribution is only as good as prefix discipline") does not apply — state that explicitly.

Also: CH-036 condition 11 required a decision row **UNIQUE on the month key**. §4 replaces it with prose and no mechanism. With neither a month key nor a client id, a crash after the row write and before submit re-buys on restart.

**B6 — §2's exit sequence is backwards, and the cancel primitive it needs does not exist.**
§2: *"a new `place_market_sell`, then cancel the outstanding stop."* The open trailing stop is a SELL for the full position quantity; Alpaca holds those shares against it, so a second full-size sell is rejected for insufficient available quantity. The order must be **cancel → confirm cancelled → sell**, or be proven otherwise on a paper round-trip before it is written down as the mechanism.

That reversal creates a naked window, and `retry_missing_stops` will **not** repair it: the row still carries the old stop id, so `get_trades_missing_stops` never matches (`data/database.py:409`). `detect_unprotected_positions` will catch it and set `halt=True` — which, under §6's placement, suppresses the trend step and the program can never retry its own exit (see B3).

And the cancel itself: the **only** cancel in this codebase is `position_tracker.py:271`, gated behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS=1` per the destructive-defaults rule. The trend exit needs an **un-gated destructive broker call on every IN→OUT** — the first in this system. §6 lists only `place_market_sell` as new broker code; the cancel appears in no new-code table, no bite test, and no risk-envelope paragraph. `execution/broker.py` needs **two** new functions, both on the all-five perimeter.

**B7 — the bar fetch: extract, do not duplicate. `data/market.py` is not protected and the "must not be edited" premise is a diff-size argument, not an architectural one.**
`fetch_historical_bars` (`data/market.py:44-86`) differs from what the trend path needs only in **argument values**: `feed=DataFeed.IEX` (`:61`), `end = datetime.now(timezone.utc)` (`:52`), `days=200` with `start = end - days*1.5` (`:53`), no `adjustment` kwarg at all. The only genuine semantic difference is error policy — `:84-86` swallows every exception and returns `None`, which is right for "skip one ticker" and catastrophically wrong for "the monthly decision, including the exit, silently did not run" (CH-037's Reviewer found exactly this).

Required shape: one private `_fetch_daily_bars(symbol, *, start, end, feed, adjustment)` that **raises**; `fetch_historical_bars` becomes a thin wrapper keeping its try/except and its current kwargs **byte-identical**, proven by a characterization test asserting the constructed `StockBarsRequest` fields equal today's; the trend wrapper passes SIP, `Adjustment.SPLIT`, `end = now − 20min`, lookback ≥ 400 days, and propagates the exception.

Why not a parallel copy: CH-001 is this repo's own proof. It changed the feed in one place because there was one place. With two bodies, the next CH-001 silently fixes one of them. And the CH's stated reason — *"is the congressional path's only bar source and is not to be touched"* — does not survive its own precedent: CH-001's entry reasons explicitly that `data/market.py` is *"a data-source adapter and is not in that protected set."* A pure refactor with a provable zero-diff in request construction changes no dial.

**B8 — no CH-036 condition-coverage table.**
CH-037 §6 carried a twenty-row coverage table. CH-038 references the CH-036 conditions **zero** times (its one "condition 3" is CH-032's). Unaddressed anywhere in the text: **6** (see B4), **7** (`.execution_authorized` names both CHs), **9** (partially — the bar spec is there, the hand-validation of ten month-end closes against an external reference is not), **10**, **11** (see B5), **12** (`last_evaluated_month`, ET date, `price` definition, late-cycle tolerance), **13** (SPY a module-level constant, no ticker key), **14**, **16**, **17**, **18**, **19**. Condition 8 is narrowed — see E4.

**Condition 16 specifically is still undischarged, and I checked the document rather than the claim.** `docs/TREND_PROGRAM_AMENDMENT.md:254-286` is unrewritten: P2 still reads *"**Any** order placed is filled"* (conditional, where condition 16 requires it mandatory), P3 has no durable program-tagged artifact, L1 still says "no software-caused loss" with no definition and no named detector, and there is neither a termination clause nor a non-performance stop criterion. CH-037's panel recorded this as a **lapsed precondition** — due before acceptance, missed. CH-038 does not mention it. Note also that amendment §7's P4 drill (restart *after the order, before the state write*) and CH-038's bite test 4 (*between buy fill and stop ack*) are **different drills**. Both are required.

**B9 — scoping must be enforced by signature, not by convention.**
§5 says `count_completed_cycles` must be scoped *"before a single trend order is ever placed… not in the same release, not in the same week — before."* As written that is a policy, and D3 exists to replace policies with mechanism. Required: `count_completed_cycles(program: str)` and `create_trade(..., program: str)` with **no default value**, and renamed scoped accessors (`count_congress_trades_this_week`) rather than an optional `program='congress'` kwarg — a defaulted kwarg silently gives congress semantics to every future call site, which is the project's own defect class #1. This is what makes the ordering constraint real: the code will not run until every write site has chosen.

## NON-BLOCKING observations

1. **§3.2's defence of `get_trades_missing_stops` is right, and for a better reason than the CH gives.** `_place_recovery_stop` reads `trade["trailing_stop_pct"]` off the row (`position_tracker.py:~500`), so it restores a 27% trend stop with zero program knowledge. That is the concrete proof the shared `trades` row is load-bearing and the correction C1 is correct.
2. **Module shape.** §6 implies the trend step lands inline in `core/pipeline.py`, which is already 631 lines with a 120-line Step 5 containing a closure. Split it: `strategy/trend.py` = pure decision (bars in, IN/OUT out, no I/O, unit-testable with no broker); order sequencing and DB writes in `execution/` (not `strategy/` — `strategy/` must stay broker-free, and not `position_tracker.py`, which is reconciliation); `core/pipeline.py` gets two ~8-line calls. `ai/` must not learn that `programs` exists.
3. **§3.1's line for `calculate_open_position_risks` is `core/pipeline.py:439`, not `:440`.** Trivial, inherited from the survey.
4. Index `trades(program)` alongside the existing `idx_trades_status` / `idx_trades_ticker` (`data/database.py:167-168`). Cheap, and the scoped queries are now the hot path.
5. §8's effort figure is advisory and the Developer governs — but B1, B2, B5, B6 and B7 are all work the 8–11 days does not contain.

## ANSWERS TO §10's OPEN QUESTIONS

- **Q1 (25% or 30%)** — no position on the number, outside my lens. Structural requirement either way: one named constant, sourced from `programs.trend.stop_pct`, consumed both at entry and by `_place_recovery_stop`'s row read, and inside `strategy_config_json()`.
- **Q2 (post-trade reflection)** — **suppress at the call site**, not by scoping. `core/pipeline.py:581-585` already iterates `closed_trades`; a one-line program filter there is the smallest change and keeps `ai/` ignorant of programs. Do **not** scope inside `ai/post_trade_reflection.py` and do **not** scope `process_closed_positions` (B1 must be fixed regardless — suppression does not save you, because the `TradeRecord` is constructed *before* Step 7 is ever reached).
- **Q3 (backfill and nullability)** — `NOT NULL DEFAULT 'congress'` via the existing idempotent `_ensure_column_exists` (`data/database.py:216`); SQLite accepts `ADD COLUMN NOT NULL DEFAULT`. Conditional on B9's mandatory-parameter mitigation, without which NOT NULL buys nothing.
- **Q4 (governance marker)** — **Yes, it needs its own.** This is not an open question; it is CH-036 condition 6, previously specified and previously blocking. See B4.

## ERRORS FOUND IN CH-038

- **E1 — §3.1's `get_trades_by_ticker` row is false as written.** `_PAST_TRADES_QUERY` (`data/database.py:285-295`) uses **`JOIN signals s ON t.signal_id = s.id`** — an inner join. A trend row with `signal_id IS NULL` can never match, so Claude cannot read it as congressional track record and no scoping is needed. Either the row is redundant, or the CH silently intends to give trend rows a synthetic `signal_id` — which it states nowhere. Same mechanism makes the survey's row 2 SAFE; the survey's stated reason ("will not have a `politician_name` that matches") and lead correction C4's "DEPENDS" both attribute it to an unmade schema decision when the inner join already settles it.
- **E2 — §3.2's dashboard claim is unbacked.** *"every row it emits carries its program label"* — `get_trades_since` (`data/database.py:970-973`) selects an **explicit column list** that will not include `program`. §6's new-code table covers only "scoped variants of the §3.1 consumers", and `get_trades_since` is in §3.2, explicitly not scoped. The label never reaches the dashboard unless the column list is edited.
- **E3 — §3.2 miscategorises `process_closed_positions`.** It is listed under "must continue to see every row", but it is stop-driven (`position_tracker.py:579+`) and will **never** see a monthly market-sell exit. CH-037 got this right (`is not reached by a market-sell exit; the program writes its own close record`). It belongs in a third bucket — *does not see trend exits at all, and something must write `closed_at`/`realized_pnl` in its place* — and nothing in §6 assigns that job.
- **E4 — §6 silently narrows CH-036 condition 8.** The condition reads *"`programs` **(and `execution`)** enter `strategy_config_json()`"*. §6 drops `execution`. It also drops the rest of the condition: the bless path *"implemented as an attestation path recording the authorizing CH and updating `clean_config_hash`, with hash before/after and keys enumerated in the CH."* Today that path is automatic and unattested — `save_clean_config` is called unconditionally whenever `equity >= hwm` (`strategy/drawdown.py:237-238, 245`), so adding `programs` to the hash will either auto-bless silently or trip the advisory, with no record of who authorized it. CH-038 records no config hash before/after anywhere, and has no CH metadata block at all (contrast CH-037's `d9554cb5118753fd → CHANGES`).
- **E5 — §2's exit sequence.** See B6: sell-then-cancel is rejected by the broker; the order is cancel-then-sell.
- **E6 — §4 asserts a property no primitive supports.** See B5.
- **E7 — §1/§2 and §6 contradict each other.** §2: the stop is *"a **backstop**, never the exit."* §6 gates the exit on `trading_halted`, which makes the backstop the exit in a drawdown. Both sentences are in the same CH.
- **E8 — §3's completeness claim.** *"Sixteen call sites; …the two maps agree"* asserts coverage that neither map has: both survey the `trades` table, and the three risk caps at `core/pipeline.py:438/439/445` are fed from broker positions. Survey rows 2 and 12 are dispositioned in neither §3.1 nor §3.2 (row 12 is punted to Q2; row 2 vanishes despite correction C4 explicitly re-verdicting it).

## WHAT WOULD CHANGE MY MIND

> *I would move to DECLINE if any of the following turns out to be true. First: if B2 cannot be closed without building position-level attribution — because then option (ii) has not removed the attribution machinery that killed option (i), it has only moved it from `detect_unprotected_positions` into the risk engine, and the CH's central claim to being "materially smaller and lower-risk" is false. Second: if the cancel-then-sell round trip cannot be demonstrated on paper without a window in which `detect_unprotected_positions` fires — because a design whose ordinary monthly exit trips the naked-position detector is option (i) wearing different clothes, and I will not authorize a program whose normal operation produces the alert that eighteen days of IBP taught this project to treat as an emergency. Third: if the operator or the lead proposes closing B1 by scoping `process_closed_positions` to congress rather than by fixing `TradeRecord` — that would make the trend backstop's fill invisible to the close path, which is the same class of silent measurement loss that §5 correctly refuses to accept for `count_completed_cycles`.*
>
> *Conversely, I would move to plain AUTHORIZE if B1–B7 are written into the CH text with their tests named, B8's coverage table is restored with conditions 6 and 16 discharged rather than deferred, and the config-level mutual exclusion in B2 is adopted — because at that point the governing rule is enforced by the type system and the config validator rather than by seven hand-placed WHERE clauses and a promise to remember.*

## One closing note on the governing rule

*"The guards see every position. The measurements see only their own program."* is insufficient in a specific, structural way: it partitions the system into guards and measurements, and this codebase has a third category — **shared representations**. `TradeRecord` is neither a guard nor a measurement, and it is congress-shaped (`core/models.py:229`). So is `trades` itself, with three congress-only columns. And the rule's first half is stated as an observation when it is also an *action*: the guards do not merely see every position, they **halt on** every position, and that halt crosses the program boundary in both directions (B3).

The rule needs a third clause, and I would write it as: *and no program's normal operation may set a state that suspends another program's exit.* Under §6's placement as drafted, the design violates that — which is the case you asked me to find.

---

# 📈 Trading Expert lens (panel lead) — verbatim

## VERDICT

**AUTHORIZE WITH CONDITIONS**

The design is right. Option (ii) is the better engineering answer and was the better answer on the table at CH-036. But CH-038's text contains one error that makes the exit path *impossible as written*, one that silently reverses an inherited CH-036 condition, one unchecked "SAFE" verdict that breaks the close path for the three positions CH-032 is keeping this service alive to record, and a §9 deviation section that cites its source backwards. A 5/0 here is worth nothing; these conditions are the deliverable.

## BLOCKING CONDITIONS

**B1 — Stop width is 25%, and it is a module-level constant, not a config key.**
`TREND_STOP_PCT = 25.0` in the trend strategy module. No `programs.trend.stop_pct` field in the Pydantic model — CH-036 condition 13 forbids a `programs.trend.ticker` key on exactly this reasoning, and a width key is the same shape. Test: `config.yaml` containing `programs.trend.stop_pct` must fail strict Pydantic (`_StrictModel` gives this free once the field is absent). Rationale in Q1 below.

**B2 — The exit sequence in §2 is backwards and cannot execute. Correct order, exactly:**
1. write the decision row;
2. **NULL `alpaca_stop_order_id` on the trade row** — before any broker call;
3. `cancel_order_by_id(stop_id)`, then **poll until the broker reports a terminal canceled state**; do not proceed on the API call returning;
4. assert `position.qty_available >= qty`;
5. submit the market sell; poll for fill;
6. write the close record.

Sell-first fails at the broker: an open trailing-stop SELL for the full position reserves the shares, so `qty_available` is 0 and the market sell is rejected for insufficient quantity. Under CH-037 condition 14 that escalates every month, forever, on a position the rule says should be flat. Step 2 is not cosmetic: `get_trades_missing_stops` (`data/database.py:409`) matches only `alpaca_stop_order_id IS NULL OR = ''`, so a crash between cancel and sell with a *stale* stop id on the row leaves `detect_unprotected_positions` halting (broker-truth, correct) while `retry_missing_stops` refuses to restore (DB-truth, wrong) — a permanent halt with no automatic recovery. That is the IBP shape with the signs flipped. Test: kill between (3) and (5); the next cycle must both halt *and* re-place a 25% stop.

**B3 — The exit is not gated on `trading_halted`. §6 is struck on the sell side.**
CH-038 §6 says the trend step is "skipped whenever `trading_halted` is set." CH-036 condition 4 says the opposite, and CH-038 neither cites nor acknowledges it. `core/pipeline.py:223` initialises `trading_halted = True` and clears it only if the equity fetch and drawdown check both succeed — so an Alpaca hiccup at the 09:35 first-cycle-of-month blocks the monthly exit. Bite test: set `trading_halted`, assert the IN→OUT sell **executes** and the OUT→IN buy **does not**.

**B4 — `process_closed_positions` is not safe unscoped, and CH-038 §3.2 asserts it is without checking.**
`core/models.py:229` — `signal_id: int`, required, not optional. A trend row has NULL `signal_id` by design (D-A). When the 25% stop fires, `check_stop_orders` (`position_tracker.py:563`) hands the row to `process_closed_positions`, which calls `update_trade_close` **first** (`position_tracker.py:602`) and *then* constructs `TradeRecord(signal_id=None)` (`:606`) → `ValidationError`, raised inside the loop with no per-row try/except. `core/pipeline.py:581-587` catches it at the step level, so the cycle survives — but every filled stop ordered after the trend row in that batch never gets `update_trade_close`. If IBP, NVDA or UBS stops out in the same cycle, its closure is not recorded, `closed_at`/`realized_pnl` are not written, and the Layer-2 reflection never fires. That is the exact data CH-032 condition 3 keeps this service running to collect. Under option (i) this path was unreachable; under (ii) a stop-fired trend close is reachable by construction. Fix at the model or by not constructing a `TradeRecord` for a program row; either touches the shared perimeter and belongs in the all-five sign-off. Test: a stop-fired trend close plus a congressional close in one batch — both must be recorded.

**B5 — A CH-036 condition-coverage table, all twenty rows, before code.** CH-037 §6 had one. CH-038 has none, and CH-036's twenty conditions bind "the implementation CH", not CH-037 specifically. Currently dropped or reversed: **4** (reversed, see B3), **11** and **12** (month-row UNIQUE, `last_evaluated_month`, ET date, `price` defined — §4 silently recast CH-037's idempotency finding as being about the stop id only, so the "at most one order per side per month" invariant now has no stated mechanism), **16** (the amendment §7 rewrite, already a *lapsed* precondition), **18** (`record_first_live_trade()`).

**B6 — Bar fetch specification, completed.** §6 is right as far as it goes and incomplete where it matters:
- **lookback ≥ 400 calendar days** (CH-036 condition 9; `fetch_historical_bars` asks for `days × 1.5` = 300 at the default, `data/market.py:54`);
- **it raises; it never returns `None`.** `data/market.py:86-88` catches every exception and returns `None`. I measured the failure mode directly: `end=now` on SIP returns `APIError {"message":"subscription does not permit querying recent SIP data"}`; `end=now−20min` returns 296 bars. Implemented against the existing pattern, the monthly decision *including the exit* would silently not run;
- **drop every bar whose ET date is in the current calendar month** — not merely "exclude the in-progress bar". I confirmed the in-progress bar IS returned at `end=now−20min` (today's 2026-09-22 bar came back mid-session). The current-month drop subsumes it and is the simpler invariant;
- **assert ≥12 distinct completed month-ends and raise if fewer**, and **assert no |close-to-close| > 25%**. The mandated feed carries unfiltered bad prints: SPY 2026-02-02 SIP daily bar has `low = 69.005` against `close = 695.41` (IEX shows `low = 689.445`). A high/low/close ordering check does not catch it; a close-to-close check does;
- **the month's evaluation retries on every subsequent cycle until taken.** A month that ends with no decision row is a P3 failure, not a silent skip.

**B7 — The hand-validation is pre-committed here, before the code exists.** Computed independently this session from SIP/`Adjustment.SPLIT` bars, ET-grouped, ten completed months Nov 2025–Aug 2026:

> **SMA10 = 712.96. Last completed month-end close (Aug 2026) = 767.05. State = IN, margin +7.59%.**
> Month-ends used: 683.39, 681.92, 691.97, 685.99, 650.34, 718.66, 756.48, 746.77, 747.03, 767.05.

This independently reproduces CH-037's B1 figures to the cent. The first automated computation is checked against this, not against a number derived after the fact.

**B8 — §9 rewritten against the actual source.** See "Errors" E4/E5. It must cite §2's published spectrum (**7% → 25%**), §3.2's actual finding (15–20% is *already loose*, not "validated"), and `strategy/risk_manager.py:21-22` (`MIN_TRAILING_STOP_PCT = 15.0`, `MAX_TRAILING_STOP_PCT = 20.0` — a deliberately non-configurable constant whose own comment ties it to the 2026-08-01 strategy review). It must state that the trend path does not pass through `resolve_stop_pct` and why that is acceptable (there is no Claude suggestion to clamp), with a test asserting `resolve_stop_pct` is unchanged and still clamps the congressional path to 15–20.

**B9 — The trend row persists `trailing_stop_pct = 25.0`.** `_place_recovery_stop` (`position_tracker.py:498-510`) reads `trade["trailing_stop_pct"]` off the row and passes it to `place_trailing_stop` unclamped. A trend row carrying the config default would be recovered at 15%, converting the backstop into the primary exit. Test.

**B10 — `ai/post_trade_reflection.py:33` gets an explicit disposition in §3**, not a question in §10. SURVEY-002 row 12 marks it CONTAMINATED and CH-038's §3 tables omit it entirely.

## NON-BLOCKING OBSERVATIONS

- **"Fixed $5,000" is not fixed.** `floor(5000/773.38) = 6` shares = **$4,640.28 (92.8%)**; at 767.05, $4,602.30 (92.0%). The share step is ~$770 = 15.5% of the allocation, so deployed capital will sit anywhere in ~$4,290–$5,000 depending on the price at entry. Sensible at paper scale — B1's zero-share blocker is genuinely resolved at $5,000 — but say it in the CH rather than calling it fixed. It becomes material at the live rung, where $500 still buys **zero** shares and that defect is still on the books.
- **SIP buys less than the CH implies, and that is fine.** I measured SIP vs IEX month-end closes on SPY over 15 months: **0.3–3.5 bp**, SMA10 difference **1.8 bp**. SIP is not required for signal correctness on SPY. The honest justifications are that the consolidated tape is the defensible reference for a hand-check and that IEX's ~1.5% volume share is fragile in a stressed tape. Keep SIP; don't claim more for it.
- **`get_trades_missing_stops` — §3.2's correction is right and I verified it.** `data/database.py:409` matches only `alpaca_stop_order_id IS NULL OR = ''`. Scoping it would indeed be a defect. Credit where due; this is the best-argued paragraph in the CH.
- **Portfolio heat.** Excluding the trend position from `calculate_open_position_risks` is correct under D-C *while the congressional path is hard-off*. When it reopens, heat will understate true exposure by ~1.15pp ($1,151 of stop-distance risk at 25%). Flag for the live CH; not this one.
- **Dividends and the stop: no interaction.** Both the trailing stop and the SMA are computed on the same ex-dividend price series, so the quarterly ex-div gaps do not tighten the stop relative to the rule. This sounds like a problem and is not; recording it so nobody re-derives it as one.

## THE ONCE-IN-FORTY-YEARS CLAIM — RE-DERIVED, AND THE RATCHET QUESTION

I did not accept this because it is attributed to my lens. I rebuilt it.

**October 1987, from the monthly closes.** SMA10 at Sep 30 1987 = 294.91 vs close 321.83 → **still IN**. SMA10 at Oct 30 1987 = 295.87 vs close 251.79 → **OUT**. So the rule did not exit before the crash, and the stop is live through Oct 19. Peak close Aug 25 1987 = 336.77 (intraday 337.89). Trigger at 25% = 252.58; at 30% = 235.74. SPX low Oct 19 = 216.46. **Both fire.** The claim's existence is confirmed.

**Its three factual defects are in "Errors" below.** The one that matters for Q1: the rule's own exit would have been ~251.79 (Oct 30 close) or ~255 at our D-F Nov 2 execution. **The 25% trigger at 252.58 lands essentially on top of the rule's own exit price — cost ≈ 0–4pp after slippage. The 30% trigger at 235.74 is ~8–12pp below it.** The "about 6 percentage points" is the price of choosing **30**, not the price of the band. CH-038 presents it as covering the band, which gets the decision exactly backwards: it makes the wider stop look free when the wider stop is the entire cost.

**The ratchet question. Answer: no, it does not converge — and the reason is the opposite of the intuition.**

Let `P*` be the running high (what the stop ratchets on). The stop fires at `P*(1−t)`. Two regimes:

- **Regime A**, `SMA10 < P*(1−t)`: the stop is genuinely tighter than the rule and can fire in a slow decline. This requires the SMA to sit more than 25–30% below the peak. It essentially never happens. At the Aug 1987 peak, `SMA10/P* = 288.12/336.77 = 0.856` — the SMA was only **14.4%** below the peak, at the top of one of the steepest advances on record. Today it is 7.8% below. Regime A is not reachable at t = 25–30% on SPY.
- **Regime B**, the normal case, `SMA10 > P*(1−t)`: the stop trigger sits *below* the SMA. The stop can only beat the rule because the rule is evaluated **discretely, once a month**. Price must travel from above the SMA to below `P*(1−t)` inside a single inter-evaluation window. That is a pure **velocity** condition — a ≥(t − gap)% decline in ≤1 month — and velocity is scale-free. **It does not accumulate with holding time.**

And the second-order effect runs the *wrong way for the worry*: as an IN period matures, the SMA rises toward the price, which **widens** the residual gap between the SMA and the stop trigger. A long, grinding IN period is the *safest* configuration. The dangerous one is a **young, steep** IN period — a fast advance that leaves the SMA far behind, followed by a crash inside one month. 1987 exactly. So the risk is concentrated at the start of an IN leg, not at the end, and a multi-year hold reduces rather than raises it.

**Empirical check, run this session** (SIP/`Adjustment.SPLIT`, 2016-01-04 → 2026-09-22, 2,694 sessions, 21 rule transitions, our exact convention: first-trading-day-of-month evaluation over ten completed month-end closes, trailing HWM on intraday highs, tested against intraday lows, the 2026-02-02 bad print excluded):

| trail | fires while IN | closest approach | date |
|---|---|---|---|
| 25% | **0** | **11.2%** | 2018-12-26 |
| 30% | **0** | **19.1%** | 2018-12-26 |

Both 2020 and 2022 were exited by the rule *before* the stop was approached (2020-03, 2022-03/2022-05). Feb 2020 was the near-miss: the rule read OUT by only **2.1%**, and had it read IN, the 25% stop would have fired on 12 March.

**The honest caveat, and it is the CH-032 lesson again.** n = 1 in the full record. One event in ~46 years gives a Poisson 95% interval on the rate of roughly **[1-per-1,800-years, 1-per-8-years]**. "Once in forty years" is a point estimate from a single observation; its upper bound is five times more frequent. The 10.7-year window above is corroboration, not a test — it contains zero events and cannot distinguish 1-in-40 from 1-in-15. The operator should plan on "this may well happen once in the program's life," not "it won't." That is not an argument against the design; the design's case never rested on the number. It is an argument against ever quoting 1-in-40 as if it were measured.

## WHAT WOULD CHANGE MY MIND

> *"I would flip to DECLINE on any of four findings. First, if a `programs.trend.stop_pct` key appears in the config model — a width dial that Pydantic will accept a new value for is the tinker surface `resolve_stop_pct` and `MIN/MAX_TRAILING_STOP_PCT` were written to eliminate, and it is the same defect CH-036 condition 13 already forbade in the shape of a ticker key. Second, if the width is set to 30% without a published anchor being produced — RISK_RESEARCH §2's spectrum tops out at 25%, and 30% would be a number chosen because it felt safe, which is a dial tuned by another name. Third, if the exit is shipped gated on `trading_halted` — a governed pause that traps a position the rule says should be flat is the option-(i) trap relocated, and the fact that the position is now stop-protected makes it quieter, not better. Fourth, if the `TradeRecord.signal_id` defect is closed by scoping `process_closed_positions` to `program = 'congress'` rather than by fixing the model — that would make the close path stop seeing a real broker fill, which is the one direction this project has already been burned by eleven times. Separately, and this is not a DECLINE trigger but a stop-the-program trigger: if the paper phase produces a single month where the automated SMA10 and the hand computation disagree by more than a cent, the defect is in the instrument and the program pauses until it is found — every result this project produced was an instrument artifact before it was a finding."*

## ANSWERS TO §10's OPEN QUESTIONS

**Q1 — 25% or 30%? → 25%.** Four independent reasons, in descending weight:
1. **The one event on record prices 30% at ~8–12pp and 25% at ~0–4pp.** The 25% trigger (252.58) sits essentially on the rule's own exit (251.79 / ~255 at our execution). The wider stop is not the safer choice; it is the only expensive one. CH-038's §2 asserts the reverse by attaching a single 6pp figure to the whole band.
2. **25% is the ceiling of the published spectrum** (RISK_RESEARCH §2: 7% → 25%). 30% has no anchor in the document the CH cites, or in any document in this repo.
3. **Headroom was never scarce.** Minimum approach over 10.7 years was 11.2% at 25%. The extra 8pp of slack a 30% stop buys was never once needed, and it costs ~$230 more of maximum loss per event ($1,151 → $1,381 on 6 shares at 767.05).
4. **The codified envelope is 15/20.** A 5pp deviation is defensible on the position-trade argument §3.2 itself makes; a 10pp one is a different claim requiring evidence nobody has.

**Is §9's documented deviation adequate?** **No, as written** — it cites its source backwards (E4) and omits the enforcement point (E5), which is the "a claim in a binding document is not evidence" defect in its purest form. **Is it a dial tuned by another name?** At 30% through a config key, yes. At 25% as a module constant on a new program with the congressional 15/20 clamp untouched and tested, no — and B1 + B8 are what make that distinction real rather than rhetorical.

**Q2 — Does a trend close generate a post-trade reflection? → Neither suppress nor scope; make the existing no-op explicit and quiet.**
The path already degrades gracefully: `generate_post_trade_reflection` (`ai/post_trade_reflection.py:33`) calls `get_trade_with_context`, finds none for a row with NULL `signal_id`, logs a warning and returns `None` (`:34-38`). No Layer-2 semantics change is needed. Two adjustments: (a) the warning must become a debug line, or P3's "zero errors attributed to the program" is tripped every time a stop fires; (b) note that this only arises on a **stop-fired** close — the rule-driven exit writes its own close record and never passes through `check_stop_orders`. Suppression is a behaviour change to a shared module for no benefit. Reject it.

**Q3 — `program` column: backfill and nullability. → `NOT NULL DEFAULT 'congress'`, existing rows backfilled to `'congress'`, and the trend insert passes `program='trend'` as a required positional argument, never a defaulted kwarg.**
NULL would be a third state every scoped query must handle, and the scoped form is `WHERE program = 'congress'` — a NULL row silently drops out of `count_completed_cycles`, which is the `n` CH-032 condition 3 exists to collect. The default must never apply to a trend insert: make omission a `TypeError` at the call site, with a test. Rationale for the default value: an un-attributed row landing in the congressional bucket *inflates* a count the operator reads, which is visible; landing in the trend bucket would *deflate* it, which is silent. Visible-wrong beats silent-wrong, and this project has eleven entries arguing that.

**Q4 — Does `programs.congress.enabled` need its own governance marker? → Yes.** This is primarily the Architect's ruling, but from the strategy side the arithmetic is not close. CH-038 turns `execution.enabled` **on**. The moment it is on, the only thing between this tree and a congressional order is one plain YAML boolean with no marker, no hash coverage today, and no bite test. CH-036 condition 6 requires no fewer than **two** independent controls, bite-tested; one boolean is one control. The CH-037 Architect's per-program `validate_execution_authorization(program)` with a `program: <name> — CH-NNN` line in the marker was never option-(i)-specific and was discarded with the (i) teardown. It should be reinstated verbatim.

## ERRORS FOUND IN CH-038

**E1 — §2's exit sequence cannot execute.** "via a new `place_market_sell`, then cancel the outstanding stop." The open trailing-stop SELL reserves the full position; `qty_available` is 0 and the sell is rejected. Cancel must come first. See B2 for the correct sequence and the step the correct order alone still misses.

**E2 — "one session before a month-end OUT" is false.** The 1987 stop fires Mon 19 Oct. Month-end is Fri 30 Oct — **nine** trading sessions later, **ten** before our D-F Nov 2 execution. The phrase appears in three binding texts (`docs/TREND_PROGRAM_AMENDMENT.md` D-B withdrawn note, the CH-036 ledger entry, CH-038 §2) and is wrong in all three. It matters because "one session" implies the stop and the rule are nearly interchangeable; ten sessions of a 1987 tape is where the entire cost lives.

**E3 — "about 6 percentage points" is presented as covering the 25–30% band and does not.** Derivation in Q1: ~0–4pp at 25%, ~8–12pp at 30%, and the figure excludes slippage on a market-order stop in a collapsing tape. §10's Q1 then says "the once-in-forty-years figure covers the band, not a point inside it" — which is true of the *frequency* and false of the *cost*, and the CH conflates them in the one sentence the operator will use to choose.

**E4 — §9 cites RISK_RESEARCH §3.2 backwards.** §3.2 does not present 15–20% as a "validated band." Its heading is *"Our trailing stops are loose, not tight"*, its finding is that the literature clusters at 7–10% or 2×ATR, and §4 Tier C says *"If anything, this gets tightened in a future CH."* §9 cites a criticism as an endorsement. Separately, §9 never mentions §2's actual published spectrum, **7% → 25%** — which places 25% at the ceiling and 30% outside every published number in the document being cited.

**E5 — §9 omits that the envelope is enforced in code.** `strategy/risk_manager.py:21-22` sets `MIN_TRAILING_STOP_PCT = 15.0` / `MAX_TRAILING_STOP_PCT = 20.0`, deliberately as module constants, with the comment at `:19-20`: *"would create a tinker surface on the exact parameter the 2026-08-01 strategy review ruled must not be loosened."* A deviation section that cites the document but not the enforcement point is the CH-033/CH-035 defect verbatim: condition 6 said the bar caches were backed up, VISION §7 said `execution.enabled` was governed, and both were false until somebody tried to *use* the claim.

**E6 — §6 reverses CH-036 condition 4 silently.** "skipped whenever `trading_halted` is set" vs condition 4's "evaluation and IN→OUT sell outside `trading_halted`." No citation, no acknowledgement, no rationale. See B3.

**E7 — No CH-036 condition-coverage table.** CH-037 §6 mapped all twenty. CH-038 maps none and drops five. See B5.

**E8 — §3.2's "must continue to see every row" list includes `process_closed_positions` with no check of what it constructs.** `TradeRecord.signal_id` is a required `int` (`core/models.py:229`). Full trace and blast radius in B4. Both CH-038 and SURVEY-002 row 11 marked this SAFE by reading the SQL and not the model.

**E9 — §3.1 drops a consumer its own cited source marks CONTAMINATED.** `ai/post_trade_reflection.py:33` is SURVEY-002 row 12; it appears in CH-038 only as open question Q2, which is a policy question, not a disposition. The lead's own review section lists four corrections to the survey and this omission is not among them.

**E10 — §4 is only about the stop.** CH-037's survives-table carries "Idempotency: month row written before submission, broker leads, two restart drills — unchanged." §4 recasts it entirely as `alpaca_stop_order_id` timing. The "at most one order per side per month" invariant (amendment §1; CH-036 conditions 11–12) now has no stated mechanism anywhere in CH-038, and §7's bite test 4 tests only the stop drill.

**E11 — §6's bar convention is incomplete in three ways that each produce a silent failure**: no lookback figure, no requirement that the fetch raise rather than return `None`, and "exclude the in-progress bar" instead of "drop the current calendar month." I confirmed the in-progress bar is returned at `end = now − 20min`, and confirmed `end = now` raises `subscription does not permit querying recent SIP data`. See B6.

**E12 — the split/dividend rationale is inherited from a false sentence.** Amendment §1: *"SPY has never split in the window, so this is a declaration, not a live concern."* True of the split half, **false of the dividend half**, which is the half that moves the signal. Measured this session on the current window: SMA10 = **712.96** under `Adjustment.SPLIT` vs **708.99** under `Adjustment.ALL` — a **~33 bp** shift in the decision threshold, in the direction where `SPLIT` exits *earlier*. `SPLIT`-only is the **correct** choice — it is faithful to Faber, whose signal is defined on a price index; it matches the freely available hand-check series; and its bias runs conservative, consistent with VISION §7's directional rule. But the CH's stated reason ("reproducibility") is the weakest of the three, and the claim that the choice is inconsequential is measurably wrong. **Ruling: SPLIT-only, kept, for the stated-corrected reasons, with the ~33 bp bias recorded in the CH.**

**E13 — §2 calls the allocation "fixed $5,000."** It is `floor()`-quantised to 6 shares = $4,602.30–$4,640.28, i.e. 92–93% deployed, varying with the entry price across a ~$770 share step. Minor, but the CH states a number the program will never hold.

**Not an error, and worth recording:** §3.2's `get_trades_missing_stops` correction, §5's `count_completed_cycles` finding, and §6's `strategy_config_json` finding are all correct — I verified each against `data/database.py:409`, `data/database.py:981` and `core/config.py:193-206`. §5's insistence that the scoping ship *before* the first order, not alongside it, is the right call and the most important sentence in the document.

---

# 💻 Developer lens — verbatim

Run at `docs/ch-038-trend-option-ii`, commit clean, `607 passed, 1 xfailed` baseline (47.7 s). Every claim below was executed or read, not inferred.

## VERDICT

**AUTHORIZE WITH CONDITIONS.**

Option (ii) is the right mechanism and the CH is right to refuse to touch a guard. But CH-038's text is materially incomplete in five places, its exit sequence **cannot execute at the broker as specified**, its idempotency section is not implementable with what the CH leaves standing, and its effort figure is wrong by ~60%. Ten conditions below are pre-code.

## EFFORT RULING — **13–16 days, point estimate 14.5**

**Binding.** The lead's 8–11 is an understatement of **5–6 days**. Bottom-up, built from the diff I would actually write:

| # | Unit | Days | Note |
|---|---|---|---|
| 1 | Trend bar fetch (new module; SIP + `Adjustment.SPLIT`, `end = now−20 m`, `start ≥ 430 d`, raises not `None`, in-progress-bar exclusion, ET grouping, ≥12 month-end assertion) + archived fixture + hand reconciliation | 0.75 | discounted — I ran it (below) |
| 2 | `strategy/trend.py` + `core/timeutil.py::et_month_key()` | 0.5 | `core/timeutil.py:19` already exists; cheaper than CH-037 assumed |
| 3 | Schema + `Program` enum + `trend_decisions` + `create_trade(program=…)` + `TradeRecord.signal_id` relaxation + **migration test** | 1.25 | cheaper than CH-037's 1.5 — only `signal_id` relaxes under (ii), not three fields |
| 4 | `cancel_stop_order` + confirm-poll + `place_market_sell` + **unconfirmed-sell reconciler (does not exist)** + escalate-until-flat, all-five reviewed | 2.0 | CH-037 priced 1.5 assuming a `client_order_id`; see C1/C2 |
| 5 | Measurement scoping — **11 consumers, not 7** — bite test each, neutering run and recorded | 2.5 | |
| 6 | Pipeline placement + the gate-by-gate table + `programs` **and `execution`** into the hash + the bless path under an active lockout | 1.5 | excludes the Architect's condition-6 shape |
| 7 | Idempotency state machine + reconcile-on-entry + a deterministic order key | 1.25 | see C2 |
| 8 | `ProgramsConfig` Pydantic, `le=5000`, stop band validator, SPY module constant | 0.5 | |
| 9 | Condition-17 invariant replacement + repo-root path fix in `tests/test_phase_gate.py` | 0.5 | |
| 10 | Alerts, program close record, `process_closed_positions` raise-guard, Layer-2 pin | 0.75 | |
| 11 | Live-service smoke + **two** restart drills + a real 6-share paper round trip proving the exit ordering | 1.5 | |
| 12 | Live-DB migration execution: stop, `VACUUM INTO` backup, restart, verify | 0.5 | |
| 13 | Docs backlog CH-037's panel made blocking *before code*: STORY_MAP §14, amendment §7 (condition 16, a **lapsed** precondition), CH-038 corrections, panel file | 1.0 | CH-037's 15.0 excluded docs entirely while making them blocking |
| | **Total** | **14.5 (13–16)** | |

**Why it is not cheaper than (i).** Option (ii) genuinely deletes ~3 days (`program_attribution.py`, the epoch/pagination/truncation machinery, detector bite tests R1–R3, the cid round-trip proof). It adds back ~2.5 that CH-037 had buried inside other units or excluded: the cancel-confirm predecessor and the missing sell reconciler (+1.0), an idempotency key to replace the one deleted with mechanism B (+0.75), governance and the bless path under an already-active lockout (+1.0), the live migration procedure (+0.5), the dashboard-side change, and the doc backlog (+1.0). Net saving on (i): **half a day to a day and a half, not seven.**

**Where the lead underestimated, specifically:**
- prices §3's seven consumers as `AND program = 'congress'` string edits — one needs no fix, one is not a trades-side fix at all, and four more exist;
- prices `place_market_sell` as a mirror of `place_market_buy` — it is not (C1, C2);
- prices idempotency as free on today's API — it is not (C2);
- prices governance, the bless path and the doc backlog at **zero**.

**Excluded because they are not mine to cost and both gate me:** the Architect's condition-6 governance shape (gates unit 6) and any operator decision on Q1/allocation.

## BLOCKING conditions

**C1 — §2's exit sequence is backwards and will be rejected by the broker. Proven, not argued.**
§2 specifies: *"the monthly rule, via a new `place_market_sell`, then cancel the outstanding stop."* I queried the live paper account:

```
NVDA qty=71  qty_available=0   (open TRAILING_STOP SELL 71)
UBS  qty=289 qty_available=0   (open TRAILING_STOP SELL 289)
```

Alpaca holds shares against an open sell order. With a full-size trailing stop resting, `qty_available = 0` and a market sell is rejected for insufficient quantity. The order **must** be: cancel → poll to terminal (`pending_cancel` → `canceled`) → sell. `execution/broker.py` has no cancel primitive at all (`detect_orphan_stops` calls `client.cancel_order_by_id` inline at `execution/position_tracker.py:268`); one must be written with a confirm-poll, not fire-and-forget. Rewrite §2 and state the two failure branches the CH asked about:

- **cancel succeeds, sell fails** → the position is genuinely naked. `detect_unprotected_positions` (`execution/position_tracker.py:296`) fires correctly and `_enforce_stop_coverage` halts Steps 1–5. `retry_missing_stops` will **not** re-protect it, because the row still carries a stale `alpaca_stop_order_id` and `data/database.py:415-418` matches only `IS NULL OR = ''`. Required: the sell retries every cycle until flat (condition 14), and the row's stop id is **never** nulled — nulling it makes `retry_missing_stops` place a fresh stop on a position we are trying to exit, and the two paths then fight monthly.
- **sell succeeds, cancel fails** (only reachable if the ordering is inverted, or on a partial) → a resting SELL stop with no shares behind it. If it triggers, Alpaca opens a **short**. `detect_orphan_stops` will not clean it for 30 minutes (`ORPHAN_AGE_THRESHOLD_MINUTES`, `execution/position_tracker.py:31`) and then only if `CAPTRADER_RECONCILER_CANCEL_ORPHANS=1`, which is off by default. Cancel-first removes this branch entirely. That is the argument for the ordering, not just the `qty_available` rejection.

**C2 — §4's idempotency is not implementable with what §8 deleted.** §4 says *"on any disagreement, the broker leads."* Option (ii) kills the reserved `client_order_id` namespace along with mechanism B. With no deterministic key, the only way to ask the broker "did I already act this month" is to scan order history by symbol and timestamp — a heuristic, not an identity, and precisely the kind of inference that produced eleven instrument defects. Today's API is otherwise adequate: `create_trade` / `update_trade_order_id` (`data/database.py:395`, already the write-before-poll primitive, used at `core/pipeline.py:523`) / `update_trade_fill` / `update_trade_stop` cover the write-before-submit ordering. **New primitives required:** (a) a `trend_decisions` table with `UNIQUE(month_key)` — the INSERT is the claim; (b) a deterministic `client_order_id` (`captrader-trend-<YYYY-MM>-buy` / `-sell-<NN>`) threaded through `place_market_buy`/`place_market_sell`, re-introduced **purely as an idempotency key, never as an attribution or exemption mechanism**, with `place_market_buy` refusing a caller-supplied value from the congressional path; (c) `get_order_by_client_order_id` with the not-found branch catching `APIError` narrowly on 404 and re-raising everything else — a network error read as "no order" resubmits. State that key's purpose explicitly in the CH so it is not mistaken for mechanism B returning by the back door.

**C3 — the consumer list is incomplete, and §3's completeness claim must be withdrawn.** The survey enumerated callers of `data/database.py` functions; four live contaminations are invisible to that method, and CH-037's Developer lens had already found three of them. All verified:

| Missed consumer | Proof | Effect |
|---|---|---|
| `current_positions = len(positions)` | `core/pipeline.py:438` → `check_max_positions` | a trend SPY position consumes one of five congressional slots |
| `calculate_ticker_exposure(positions)` | `core/pipeline.py:445`, `strategy/risk_manager.py:159` | SPY exposure counts against `max_position_size_pct` |
| **`research/studies/benchmark_comparison.py:70`** | `SELECT ticker, closed_at, realized_pnl FROM trades WHERE realized_pnl IS NOT NULL` | **a second, independent, unscoped implementation of §5's measurement** — it generates `docs/BENCHMARK_COMPARISON.md`, the scorecard CLAUDE.md quotes. §5's *"Its only in-repo caller is `scripts/push_state.py:143`"* is true of the function and false of the measurement. |
| `get_daily_stats` | `data/database.py:650` | a 17th trades read; no live caller today, but the survey's *"All functions querying trade tables were traced"* is wrong again |

Add all four. Strike §3's *"the two maps agree"* — two maps built by the same method agreeing is not coverage.

**C4 — §3.1's `calculate_open_position_risks` row mis-locates the fix, and the naive fix makes it worse.** `strategy/risk_manager.py:96-138` iterates **broker positions** and looks up trade rows only for stop *width*. Scoping `get_open_trades()` to congress leaves the trend SPY position in `positions` with no matching leg, so it falls to `default_stop_pct` (15%, not its real 25–30%), **stays in heat at the wrong number**, and logs `"Heat: no open trade row for %s — falling back to config stop … The DB has lost track of a position the broker holds"` every cycle. The exclusion must happen on the `positions` side before heat is computed. Its bite test must assert **both** the heat figure and the absence of that warning — the warning assertion is the one that bites.

**C5 — §3.1's `get_trades_by_ticker` row states a failure mode that cannot occur.** `_PAST_TRADES_QUERY` (`data/database.py:286-296`) is `FROM trades t JOIN signals s ON t.signal_id = s.id` — an **INNER** join. A trend row with `signal_id IS NULL` is excluded by construction; Claude cannot read it as track record. The real dependency is the schema decision (trend rows carry NULL `signal_id`), not a scoping edit. Either restate the row as a pin on that invariant or drop it. The same INNER join at `data/database.py:600` (`get_trade_with_context`) is why Q2 answers itself.

**C6 — §6 omits `core/models.py`, and the omission breaks Step 6 for congressional trades.** `core/models.py:229` types `signal_id: int` (required). `process_closed_positions` constructs `TradeRecord(signal_id=trade_row["signal_id"], …)` at `execution/position_tracker.py:604-621`. When the trend stop fires — the once-in-forty-years case, or any broker-side trigger — `update_trade_close` runs, then the constructor raises `ValidationError`, which aborts the loop and **every congressional row later in the same `filled_stops` batch never gets closed**. Required: relax to `int | None`, plus a per-row try/except inside `process_closed_positions` so one bad row cannot abandon the rest, plus a test that a raising trend row still lets a congressional row close. Add `core/models.py` to §6.

**C7 — §6 omits `strategy/phase_gate.py` and CH-038 has no condition-coverage table.** CH-038 mentions `execution.enabled` exactly once, inside an open question. It never says the CH flips it, never counts the controls, never mentions `.execution_authorized` or CH-036 conditions 6, 7, 8 or 17. Verified today: `config.yaml:71` `enabled: false`, `.execution_authorized` absent — **two** controls (`core/pipeline.py:391-396`). CH-038's design removes one and replaces it with `programs.congress.enabled`, a bare YAML boolean with no governance check, leaving **one**. CH-037 called this hard blocker B2 and three lenses made it blocking. Reinstate the CH-036 twenty-condition coverage table and land the Architect's per-program `validate_execution_authorization(program)` in this CH's text before the first line of code. I cannot write unit 6 without it.

**C8 — the migration procedure, and the fact that the test suite cannot see it.** `data/database.py:216` `_ensure_column_exists` is the right machinery and `init_db()` (`:225`) is the right call site; `ALTER TABLE trades ADD COLUMN program TEXT NOT NULL DEFAULT 'congress'` populates every row in one statement (verified on sqlite 3.50.4). **But `tests/conftest.py:56-59` builds `tmp_db` by executing `SCHEMA` directly, never `init_db()`** — so the ADD COLUMN path is exercised by exactly one test in the repo (`tests/test_politician_seeding.py:41`). Edit `SCHEMA` only and forget `_ensure_column_exists`, and all 607 tests stay green while every scoped query on the live DB raises `OperationalError: no such column` — swallowed by `_enforce_stop_coverage`'s `except` into a `logger.warning`, by `push_state_safe`, and surfacing only as a Step 5 failure. Silent, exactly the class `FINAL_RETROSPECTIVE` §7 names. Required: (a) both `SCHEMA` and `_ensure_column_exists` edited in the same commit; (b) a test that runs `init_db()` against a pre-migration fixture and asserts the column appears and pre-existing rows read `'congress'`; (c) the live procedure written into the CH — `systemctl --user stop captrader`; back up with `VACUUM INTO` or `.backup`, **not `cp`** (the DB is `journal_mode=wal`, a live writer, and `cp` of the main file alone is not a consistent snapshot); restart; verify `PRAGMA table_info(trades)`, `SELECT COUNT(*) FROM trades WHERE program='congress'` = **8**, `count_completed_cycles()` = **6** unchanged, and NVDA/UBS still reconcile. The live DB today is 8 trades, 6 closed with `realized_pnl`, two open (`NVDA` 71 @ 15%, `UBS` 289 @ 15%) — **IBP is already closed**, so n is at 6 of 8 and §5's urgency is real and current.

**C9 — the bless path cannot execute under current conditions, and §6 drops `execution` from the hash.** CH-036 condition 8 is *"`programs`/`execution` in `strategy_config_json`; bless implemented"*; §6 says only `programs`. And measured today: `clean_config_hash = 6a44f4aa185a93df`, current `d9554cb5118753fd`, `equity_hwm = 120,811.24`, live equity `112,078.72`, `tinker_lockout_advisory_active = 1`. Equity is **below** the HWM, so `check_tinker_lockout` takes the locked branch (`strategy/drawdown.py:252-306`), which does **not** call `save_clean_config`. Adding `programs` and `execution` changes the hash again and it stays un-blessed indefinitely — no `config_changes` row, no re-baseline. The CH must say which it is: the override file (>100 chars, `I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md`), an explicit bless step, or a recorded acceptance that the clean snapshot stays stale. Do not leave it to be discovered at merge.

**C10 — §6's pipeline placement contradicts binding CH-036 condition 4.** §6 says the trend step is *"skipped whenever `trading_halted` is set."* `trading_halted` is set by the drawdown halt **and** by `_enforce_stop_coverage` returning `True` (`core/pipeline.py:281-282`), which includes any exception in the coverage check — it fails closed by design (`core/pipeline.py:127-134`). So one unrelated naked congressional position, or a persistent broker error on `get_all_positions`, suspends the trend **exit**. At two scans a day against a monthly rule, a sustained halt means the OUT signal never executes and the program rides down to its 25–30% backstop. That is CH-036 condition 4's "governed pause becomes a trap", softened by the stop but not removed — a backstop at −27% is not an exit. Required: a gate-by-gate table in the CH text. **Entry** gated on `trading_halted`, `execution.enabled`, `validate_execution_authorization`, `programs.trend.enabled`. **Exit** gated on none of them — only "the rule says OUT and we hold shares."

## NON-BLOCKING observations

1. **§6's SIP claim verified.** `end = now` → `APIError: subscription does not permit querying recent SIP data`; `end = now − 20 min`, `start = now − 430 d` → 296 bars, last `2026-09-22`. The in-progress bar **is** returned, so the exclusion is mandatory, not defensive.
2. **The rule and the size reproduce to the cent.** 14 complete month-ends after the in-progress filter; SMA10 = **712.96**, Aug month-end = **767.05** → **IN**; `floor(5000 / 773.38) = 6` shares. So the program's first action is a **BUY**, not a no-op — plan the drills for that.
3. **`retry_missing_stops`: §3.2's refusal to scope is correct.** `data/database.py:415-418` matches only `alpaca_stop_order_id IS NULL OR = ''`; a row recording its stop id never matches, and `_place_recovery_stop` (`execution/position_tracker.py:483-521`) reads `trade["trailing_stop_pct"]` off the row, so a recovery stop on a trend row would be placed at its own 25–30%, not the config 15%. The refusal is right for a reason the CH does not give — say it.
4. **`get_trades_since` (`data/database.py:970-976`) selects a named column list**, so `program` will not appear in `recent_fills` unless added there; and `dashboard/lib/state.ts:34` is a non-strict zod object, so an unknown key is silently **stripped**. §3.2's *"every row it emits carries its program label"* therefore needs a dashboard-repo change (schema + component) on a separate deploy. §6 lists no dashboard work.
5. **`_build_positions`/`_build_open_orders` are broker-derived** and cannot carry a program label at all — the dashboard will show an unlabelled SPY position next to labelled fills.
6. **`core/scheduler.py:20`** `_NYSE_HOLIDAYS` ends at 2027 and `is_market_day` uses host-local `date.today()`. A one-year program with a review at the first fill anniversary crosses into 2028 unholidayed. Not this CH's job to fix; is this CH's job to not be surprised by.
7. **`tests/test_phase_gate.py:200`** asserts against `Path(".execution_authorized")` (`strategy/phase_gate.py:148`) — CWD-relative. It is already partly vacuous, as CH-037 recorded. The condition-17 replacement should be repo-root-resolved and unconditional (no `pytest.skip`).
8. **§11's quotation forensics are correct and I checked them** — `docs/CH036_PANEL_POSITIONS.md:206` reads as CH-038 describes.

## The bite tests in §7 — three bite, two do not

| § | Line to neuter | Bites? |
|---|---|---|
| 7.1 | delete `AND program = 'congress'` from the SQL string at `data/database.py:985-986` | **Yes.** Fixture: one congress + one trend closed row; assert `count_completed_cycles() == 1` and `_build_gate_b()["completed"] == 1`; neutered → 2. Effectiveness proof: a trend-free fixture must return identical values before and after. |
| 7.2 | delete the added clause from `data/database.py:337-343` | **Yes**, but assert it where it bites: a pipeline test with `max_trades_per_week=1`, one trend buy this week and one congressional BUY decision — the congressional trade executes; neutered, it is risk-rejected on `max_trades_per_week`. Note the test must monkeypatch `EXECUTION_AUTHORIZATION_FILE`, which is CWD-relative. |
| 7.3 | **nothing** | **No — and this is a finding.** §7.3's own text concedes it *"must stay green"*. Under (ii) this CH changes nothing in that path, so no neutering of this diff can make it red. It is a **regression pin mislabeled as a bite test**, and that distinction is the whole point. Keep it, relabel it, and add the test that *does* bite: a source-level invariant asserting the token `program` appears nowhere in `detect_unprotected_positions` or `_enforce_stop_coverage`. Effectiveness proof: in a scratch worktree, add a program-shaped skip to `execution/position_tracker.py:322-330` and show both the invariant test and the naked-SPY test go red. That proves the suite would catch the thing this CH promises never to build. |
| 7.4 | delete the reconcile-on-entry call | **Yes** — restart places a second stop. But **§7 lists one drill and §4 requires two.** The missing one is Drill A: kill between the `trend_decisions` claim INSERT and order submission; expect zero orders at the broker and exactly one on the next cycle. It is the drill that write-before-submit creates and the one S14.2 never described. Both drills need an injected fault point (`CAPTRADER_TREND_FAULT=…`); that scaffolding lives in the live tree and must be named, reviewed, and inert by default. |
| 7.5 | **nothing** | **No**, same reason as 7.3. Implementable as a pin; made to bite only by the scratch-worktree neutering above. |

**§7 has no bite test for the four consumers of C3, none for `_enforce_stop_coverage`'s traceability ERROR on a trend row, and none for C4's "DB has lost track" warning.** Every scoped consumer needs one — that is what unit 5's 2.5 days buys.

## WHAT WOULD CHANGE MY MIND

> *"My effort ruling is 13–16 days and it is not a negotiating position, but it is falsifiable in one specific way: if the panel or the operator strikes the doc backlog (STORY_MAP §14 and the amendment §7 rewrite, 1.0 day), the four missed consumers of C3 (1.0 day of unit 5), and the governance work of C7 and C9 (1.5 days) from this CH's scope — by deciding each of them explicitly and on the record, not by omitting them the way CH-038 already has — then 10–12 days is defensible and I would rule it. I will not discount a single unit for a promise that something is 'simple', and I will not reprice unit 4 downward for any reason short of an executed paper round trip showing a market sell filling while a full-size trailing stop is open. On mechanism I would move to DECLINE if this CH acquires any program-shaped condition inside `detect_unprotected_positions`, `_enforce_stop_coverage`, `retry_missing_stops` or `check_stop_orders`, or a `programs.trend.ticker` key — option (ii)'s entire value is that the guards stay ignorant of programs, and a CH that spends that to save a day has bought nothing and sold the only thing it had."*

## ANSWERS TO §10's OPEN QUESTIONS

**Q1 — 25% or 30%.** Strategy merits are the Trading Expert's. Implementation-wise the two are indistinguishable (6 shares, $580 vs $696 of paper risk; 1.04% vs 1.24% heat on $112,078.72 equity). My lens's tiebreak: **25%**, because it minimises the documented deviation from `docs/RISK_RESEARCH.md` §3.2's validated 15–20% band and shrinks the once-in-forty-years gap. Implement it as `stop_pct: float = Field(ge=25.0, le=30.0)` so the **band** is what is governed in code and the point value is a `config.yaml` line carrying the CH id — a bare float lets a later edit walk it anywhere.

**Q2 — does a trend close generate a post-trade reflection?** **It already cannot, and no behaviour change to Layer 2 is needed.** `get_trade_with_context` (`data/database.py:600`) is `JOIN signals s ON t.signal_id = s.id` — INNER. A trend row with NULL `signal_id` returns `None`, and `ai/post_trade_reflection.py:34-38` logs a WARNING and returns `None`. (The survey's row 12 says "logs an ERROR"; it is a warning, and it is graceful.) In practice we never reach it, because `TradeRecord` raises first — C6. So: relax `core/models.py:229` to `int | None`, guard the loop, and **pin the existing behaviour with a test**. Suppression by construction, no scoping, no change to Layer 2. §10's framing — "suppression is a behaviour change to Layer 2" — is false as written.

**Q3 — backfill value and `NOT NULL`.** `program TEXT NOT NULL DEFAULT 'congress'`, added **both** to `SCHEMA` and via `_ensure_column_exists` in `init_db()`, plus `CREATE INDEX IF NOT EXISTS idx_trades_program`. Verified on sqlite 3.50.4: a constant `NOT NULL DEFAULT` populates pre-existing rows in the single ALTER, so all 8 live rows become `'congress'` correctly by construction with no backfill script. **`NOT NULL`, yes** — a nullable column forces `program IS NULL OR program = 'congress'` into eleven queries, and that is the clause that gets half-written. `'congress'` is the correct default because it is the **safe** value: a forgotten call site then produces a congressional row that is counted, traced and alerted on, never a silently-exempt one. **No `CHECK` constraint** — SQLite cannot `ALTER` one in, and putting it only in `SCHEMA` makes fresh and migrated databases diverge; enforce with a `Program(str, Enum)` mirroring `TradeStatus` at `core/models.py:177`.

**Q4 — governance marker.** **This is not an open question and CH-038 should not have re-opened it.** CH-036 condition 6 already decided that `programs.congress.enabled` requires a CH-033-shape governance marker, and CH-037's Architect specified the shape. On the merits, `execution.enabled` provably does **not** cover it: today `config.yaml:71` is `false` and `.execution_authorized` is absent — two controls. This CH sets `execution.enabled: true`, leaving `programs.congress.enabled: false`, a bare boolean with no check anywhere in `strategy/phase_gate.py`, as the **only** thing between this tree and a congressional buy. That is strictly weaker than today and it is the CH-033 defect repeated one level up. Required: `validate_execution_authorization(program: str)` with `program` a **required positional** so no call site inherits global behaviour, `.execution_authorized` carrying `program: <name> — CH-NNN`, and a bite test showing a trend-only marker returns non-empty for `"congress"`.

## ERRORS FOUND IN CH-038

1. **§2, exit mechanism — broker-impossible as written.** "sell, then cancel" fails at `qty_available = 0`; measured on the live paper account. (C1)
2. **§4 — not implementable with today's API plus §8's deletions.** No deterministic order key survives option (ii); "the broker leads" has nothing to lead with. (C2)
3. **§3.1, `get_trades_by_ticker` row — stated failure mode cannot occur.** `data/database.py:291` is an INNER join on `signals`. (C5)
4. **§3.1, `calculate_open_position_risks` row — fix mis-located.** `strategy/risk_manager.py:96-138` iterates broker positions; scoping the trades side leaves trend risk in heat at the wrong width and adds a false "DB has lost track" warning every cycle. (C4)
5. **§3 — consumer list incomplete while asserting agreement.** `core/pipeline.py:438`, `core/pipeline.py:445`, `research/studies/benchmark_comparison.py:70`, `data/database.py:650`. (C3)
6. **§5 — "Its only in-repo caller is `scripts/push_state.py:143`"** is true of the function and false of the measurement: `research/studies/benchmark_comparison.py:70` runs the same query unscoped and generates the project's headline scorecard. (C3)
7. **§6 — omits `core/models.py`** (`signal_id: int` at `:229` breaks `process_closed_positions`). (C6)
8. **§6 — omits `strategy/phase_gate.py`, `.execution_authorized`, and CH-036 conditions 6/7/8/17; no condition-coverage table at all.** (C7)
9. **§6 — drops `execution` from the hash**, which CH-036 condition 8 requires alongside `programs`; and asserts the hash change without a bless path that can execute (equity 112,078.72 < HWM 120,811.24). (C9)
10. **§6 — pipeline placement contradicts binding CH-036 condition 4** by gating the exit on `trading_halted`. (C10)
11. **§7 — two of five "bite tests" cannot be made red by neutering this diff** (7.3, 7.5), and §7 lists one restart drill where §4 requires two.
12. **§8 — 8–11 days is wrong by ~60%.**
13. **§10 Q2 and Q4 are not open questions** — Q2 is settled by `data/database.py:600` and Q4 by CH-036 condition 6.
14. Cosmetic: §3.1 cites `core/pipeline.py:440` for `calculate_open_position_risks`; the call opens at `:439`.

Nothing in §3.2's refusal to scope `get_trades_missing_stops`, §3.3's untouchables, the `_enforce_stop_coverage` docstring quotation, §6's `strategy_config_json` claim, §6's SIP claim, or §11's quotation forensics is wrong — each checked against the source or executed.

---

# 🔍 Reviewer lens — verbatim

**VERDICT: AUTHORIZE WITH CONDITIONS**

Option (ii) is the branch I asked for. It is not a disguised bypass. But the CH's central safety claim — *"No guard, no detector, no halt is modified"* — is true and **insufficient**, and the CH argues safety from a modification test when the correct test is a behaviour test. Three risk-engine inputs change without any guard being edited, and §3 does not contain them because it inherited the survey's scope boundary (*trade-table readers*) as if it were the perimeter (*risk-engine inputs*). That is the same error shape as CH-036's D-B: the claim was not traced through the code before it was written down.

## BLOCKING conditions

**R1 — §6 contradicts an adopted, un-struck CH-036 condition.** §6 places the trend step "skipped whenever `trading_halted` is set". CH-036 condition 4 (`docs/CHANGE_HYPOTHESIS.md:2083`, accepted 2026-09-06, never struck) requires the opposite: *"The trend evaluation and the IN→OUT sell sit outside the `trading_halted` gate… the CH states which step the program occupies and what each gate does to each side."* The REVISED entry says condition 4 "loses its urgency" (`:2186`) — that is not a strike, and the same paragraph continues "The exit should still not be gated". `trading_halted` still fires on drawdown (`core/pipeline.py:229`) and fail-closed on **any** broker exception (`:264-266`, `:126-131`). Restore condition 4; bite-test that a halted pipeline still executes an IN→OUT sell and still blocks an OUT→IN buy.

**R2 — §3 omits every broker-derived risk consumer, and they are the ones a `program` column cannot reach.**
- `core/pipeline.py:438` `current_positions = len(positions)` → `check_max_positions` (`strategy/risk_manager.py:259`). Positions come from `sync_positions_from_alpaca` (`core/pipeline.py:435`, broker truth). A trend SPY position consumes one of five congressional slots and no scoping can prevent it.
- `core/pipeline.py:445` `calculate_ticker_exposure(positions)` → the concentration cap.
- `core/pipeline.py:226` → `check_drawdown_level` (`strategy/drawdown.py:57-66`) and the shared `equity_hwm` (`:40-54`). The trend allocation ratchets the account HWM on the way up and contributes to drawdown on the way down. Same paper account (D-E's separate instance is **not** authorized, condition 2).

Amend §3 to a *risk-engine-input* map, not a trade-table map, and rule on each.

**R3 — §3.1's heat line is false, and scoping makes it worse, not better.** §3.1 says scoping `calculate_open_position_risks` stops "trend risk enter[ing] portfolio heat". It does not. `strategy/risk_manager.py:125-137` iterates **broker** positions; scoping the DB list only empties `legs_by_ticker`, so SPY falls to the fallback at `:131` and is charged to heat at `config.risk.trailing_stop_pct` (15.0, verified) instead of its true 25–30% — **understating risk, the fail-open direction the function's own docstring names as the defect it was written to fix** (`:103-108`) — and logs `"The DB has lost track of a position the broker holds"` (`:132-136`) every cycle, falsely, forever. Correct or strike the line, and state the chosen fix.

**R4 — §5 protects a count and abandons the series.** `equity_hwm`, `get_equity_history` (`data/database.py:953`) and `equity_snapshots` are account-level and unscopable. `docs/BENCHMARK_COMPARISON.md` — the CH-032 scorecard, +14.16% vs SPY +4.54% — is computed from those rows (`:45`, `:92`, `:157`). Putting $5,000 of **SPY** into the account whose return is being compared **to SPY** does not corrupt a count; it dissolves the comparison. The survey flagged it (§3.3, final bullet: *"`get_equity_history` tracks the resulting overall portfolio value"*) and the CH dropped it. Before the first order: freeze a pre-trend equity/HWM baseline and stamp the contamination date into `BENCHMARK_COMPARISON.md`.

**R5 — §2's congress row is false in the present tense.** *"Congress path | untouched and still hard-off by its own switch."* There is no such switch: `grep -c programs config.yaml` → 0, `grep -c programs core/config.py` → 0. The only gate is `core/pipeline.py:391-396`, one account-wide `execution.enabled` + `.execution_authorized` pair, with the congressional execution block immediately behind it at `:417`. This CH must say plainly that it turns that gate on, and must **discharge CH-036 condition 6** (`:2085`) rather than demote it to Q4.

**R6 — §5's ordering is a promise with nothing behind it.** "Before a single trend order is ever placed" is the *weakest* available form: it names no artifact and no check. "Condition 6 said the caches were backed up" (CH-035) is the same sentence shape. Replace with a code-level precondition — the trend order path unreachable unless `count_completed_cycles` is scoped — plus the scoping commit as a git ancestor of the `place_market_sell` commit.

**R7 — the schema decision that governs three survey verdicts is absent from the CH.** `create_trade` takes `signal_id: int` and inserts it (`data/database.py:356-376`); both `_PAST_TRADES_QUERY` (`:286-296`) and `get_trade_with_context` (`:592-606`) **INNER JOIN signals**. If the trend path passes NULL, rows 1 and 12 are already excluded by the join and §3.1's `get_trades_by_ticker` line is wrong. If it fabricates a `signals` row, it contaminates the screener/politician/convergence tables — a consumer class no survey has ever looked at. Decide it in the CH and test it.

**R8 — `program` must be `NOT NULL` with no default.** §6 proposes *"a `program` column defaulting to `'congress'`"*. A writer that forgets the field then silently produces a congressional row and inflates the exact count §5 calls the most consequential item. Backfill explicitly, then constrain without a default.

**R9 — the trend exit is invisible to the close path.** `process_closed_positions` (`execution/position_tracker.py:580`) is fed only by `check_stop_orders`, which closes a row only when the **stop order** reaches `OrderStatus.FILLED` (`:563`). A market-sell exit plus a stop cancel matches nothing. The trend row stays in `get_open_trades` forever: in heat, in the position count, never closed. CH-036 condition 10 already requires "the program writes its own close record" (`:2089`); CH-038 omits it.

**R10 — sell-then-cancel leaves a live naked stop, and nothing cancels it.** Between the market sell filling and the cancel, and permanently if the cancel fails, a trailing-stop SELL stands with no position. `detect_orphan_stops` is **WARN-only by default** (`execution/position_tracker.py:200-202`, `:226`). Adopted condition 14 requires escalation; state the retry-until-cancelled path and bite-test a failed cancel. Note also that `execution/broker.py` has **no cancel function at all** (public API: `place_market_buy`, `place_trailing_stop`, `execute_trade`) — §6's new-code table lists only `place_market_sell`.

**R11 — §9 documents a deviation on a range, which is not a documented deviation.** Pick 25 or 30 before sign-off closes; bound `programs.trend.stop_pct` in strict Pydantic; and state explicitly that `config.risk.trailing_stop_pct` (15.0) **may not be widened** — R2/R3 create a live temptation to widen the global to make heat "right" for SPY, and that would be F1 by the back door.

**R12 — bite-test coverage is short of adopted condition 5.** §7 tests 2 of §3.1's 7 scoped consumers. Add one each for `count_untraceable_trades`, `get_trades_by_ticker`, `get_weekly_trades`, `get_open_position_count`, and show each neutering is itself effective.

**R13 — a condition-coverage table for all twenty CH-036 conditions.** By my count CH-038 addresses ~6, contradicts 1 (cond. 4), demotes 1 to an open question (cond. 6), and is silent on 7, 11 (UNIQUE month key), 12, 13, 14, 16, 17, 19. **Condition 17 is a scheduled suite failure**: `tests/test_phase_gate.py:200-207` asserts `validate_execution_authorization() != []` and goes red the instant `.execution_authorized` exists. Nobody has planned for it in either CH.

**R14 — two of the survey's sixteen rows are disposed of nowhere.** Rows 2 (`get_trades_by_politician`) and 12 (`get_trade_with_context`) appear in neither §3.1, §3.2 nor §3.3. The lead's own C4 marked row 2 DEPENDS and then never resolved it.

## NON-BLOCKING observations

- **Is scoping a measurement materially different from scoping a guard?** Yes — and the distinction is real, not invented to clear my predecessor's objection. A scoped guard fails by not seeing a risk; a scoped measurement fails by producing a wrong number. **But the CH's own §3.1 breaks its own rule**: `count_trades_this_week` and the heat inputs feed `evaluate_trade` — the deterministic risk engine. Those are guards. The defence ("they gate congressional entries, which are off") rests on R5's unbuilt switch. Say so in the CH rather than letting the slogan carry it.
- **D3 / D6:** no violation. No flag, parameter, env var or override lets a signal skip a filter. D6 is vacuously satisfied — a program with no Claude call cannot leak Claude into risk (Critical Rule 1 intact), and by the same token D1/D4/D6 give this program zero friction. That was CH-036 condition 5's point and it survives (ii) unchanged.
- **Is §9 PERSONAS F1?** No. F1 is widening a dial to manufacture activity; this widening *reduces* activity by making the stop less likely to fire, and the number came from an adversarial lens, not from the operator wanting action. Two further points in its favour: 25–30% is strictly more conservative than option (i)'s **zero**, and the trend program is fixed-dollar, so the stop width never enters the `(equity × 0.02)/(entry − stop)` sizing the 15–20% band was validated for. §9's claim that option (ii) *"complies with §4 in full"* is **verified true** — `docs/RISK_RESEARCH.md` §4's "No removing the trailing stop or changing the stop-on-execution semantics" is honoured. What §9 omits is the adverse half of its own citation: Tier C says `risk.trailing_stop_pct` is *"already looser than swing literature recommends. If anything, this gets tightened."* Cite the sentence that hurts.
- **Survey provenance — admissible, with a rule.** Admissible, but as a *corroborating instrument*, never as evidence. What makes it admissible is not that a second model family produced it: it is that it was run blind to the design against a brief that is in the repo, every claim carries a `file:line`, and the whole thing is re-derivable in one command each. I re-derived four rows myself: three right, one wrong (E10). The rule I would record: **a second-model survey is admissible only where every claim is a `file:line` a reader can check in one command, and it is never load-bearing on its own.** CH-038 currently leans harder than that — §3 is "sourced from" the survey and silently inherited its scope boundary, and R2's three omissions live exactly on that boundary. The survey did what it was asked; the CH mistook "every trade-table reader" for "every risk-engine input." That failure is the lead's, not agy's.
- §4 bullet 1 is imprecise but the drill (#2) is the right drill, and `retry_missing_stops` runs *before* `detect_unprotected_positions` in the same function (`core/pipeline.py:100-110`, then `:114`), so the double-stop window is live every cycle, not theoretical.
- §8's 8–11 days: the Developer governs, but R1–R14 land on it. Recorded so the invoice can be compared.

## WHAT WOULD CHANGE MY MIND

> **To DECLINE:** if the response to R2 or R3 is to widen `config.risk.trailing_stop_pct`, raise `max_open_positions`, or otherwise re-tune an account-wide risk dial so that the trend position stops disturbing the congressional risk engine. That would convert a measurement-scoping change into a parametric loosening of the deterministic risk engine to accommodate a new program, which is PERSONAS F1 with a program attached and is materially worse than the exemption I declined in CH-036 — the exemption at least announced itself. I would also DECLINE if §6's "skipped whenever `trading_halted` is set" survives into code, because CH-036's adopted condition 4 was written precisely to stop a guard from suppressing the program's only risk control, and option (ii) does not moot it: the drawdown halt and the fail-closed exception path both still reach `trading_halted` with no stop-coverage involvement at all.
>
> **To unconditional AUTHORIZE:** if R1, R2, R3, R4, R5, R7 and R9 are discharged in the CH text — not deferred to implementation — with the amended §3 showing every risk-engine input rather than every trade-table reader, and each of the four remaining scoped consumers carrying its own bite test shown red under an effective neutering.

## DO YOU CARRY THE CH-036 DISSENT?

**No — the trigger does not fire, and I say so plainly.** My predecessor's DECLINE trigger was *"if the implementation CH proposes to satisfy defects 1–3 by exempting trend positions from `detect_unprotected_positions`"*, with the stated preference *"I would rather see the program carry a wide (e.g. 25–30%) server-side stop than see that detector taught to look away."* CH-038 does exactly the preferred thing. I verified the claim rather than accepting it: `detect_unprotected_positions` (`execution/position_tracker.py:296-341`) reads `client.get_all_positions()` (`:314`) against `fetch_open_stop_orders(client)` (`:319`), touches no DB, and a stopped trend position satisfies it at `:327` with no code change anywhere. `_enforce_stop_coverage`'s docstring property (`core/pipeline.py:66-68`) stays true unqualified. CH-038 §3.3 is accurate.

**What I carry forward is the principle, extended.** The dissent's real content was that a carve-out inside a guard is a bypass wearing a scoping costume. CH-038 passes that test. It fails the next one: **"no guard is modified" is not "no guard's behaviour changes."** `check_max_positions`, `calculate_open_position_risks` and `check_drawdown_level` all receive new inputs they cannot distinguish, and the CH claims safety without ever tracing them — which is CH-036's D-B defect in a new location. That is why this is conditions, not authorization.

## FILING AUDIT — **clean**

| check | command | result |
|---|---|---|
| doc-only | `git diff master...HEAD --name-only \| grep -E '\.(py\|yaml\|yml\|sh\|service)$'` | none — 3 files, all `docs/` |
| working tree | `git status --porcelain` | empty |
| sign-off | §11 | **Empty**, stated as deliberate |
| `execution.enabled` | `load_config().execution.enabled` | `False` (`config.yaml:71`) |
| marker | `test -e .execution_authorized` | absent |
| `programs:` in live tree | `grep -c "^programs:" config.yaml` / `grep -c programs core/config.py` | `0` / `0` |
| config hash | `load_config('config.yaml').strategy_config_hash()` | `d9554cb5118753fd` — unchanged from CH-036 |

No §4 "changes during the review" breach. The filing itself is in order; the defects are in its content.

## ANSWERS TO §10

**Q1 — 25 or 30? → 30, and it is not close.** The SPY 10-month rule's worst peak-to-month-end drawdown *inside an IN state* is what the stop must survive, and 25% sits near enough to it that the stop stops being a backstop and starts being a second, undisclosed exit rule the amendment never described. 30% costs essentially nothing (the once-in-forty-years figure covers the band) and buys the property §2 claims. Add a strict Pydantic bound and a CH requirement for any change (mirroring condition 15's treatment of `allocation_usd`).

**Q2 — does a trend close generate a post-trade reflection? → The code has already decided, and nobody checked.** If `signal_id` is NULL, `get_trade_with_context` (`data/database.py:592-606`) INNER JOINs `signals` and returns `None`, and `ai/post_trade_reflection.py:34-38` logs a **WARNING** and returns — no reflection, no ERROR, no behaviour change to Layer 2 required. So the "suppression is a behaviour change" framing in Q2 is wrong and the question dissolves into R7. What remains is a per-close false WARNING; suppress it with an explicit program check at the call site, not by scoping the query. (The survey's claim that this path "logs an ERROR" is E10 — false, and uncaught by the LEAD REVIEW.)

**Q3 — backfill and NOT NULL? → See R8.** `NOT NULL`, **no default**, existing rows backfilled to `'congress'` in the migration itself. A default is fail-open on the exact count §5 calls the most consequential item in the CH.

**Q4 — does `programs.congress.enabled` need its own governance marker? → Yes, and this is not an open question.** CH-036 condition 6 (`docs/CHANGE_HYPOTHESIS.md:2085`) already decided it: the count of independent controls between the working tree and a congressional order must be **no fewer than today's two**, bite-tested by neutering the switch. Today's two are `execution.enabled: false` and an absent `.execution_authorized` (`core/pipeline.py:391-396`, `strategy/phase_gate.py:156-188`). This CH spends one of them to let the trend program place orders, so it owes a replacement. Re-asking an adopted condition as an open question is how conditions lapse.

## ERRORS FOUND IN CH-038

| # | error | proof |
|---|---|---|
| E1 | §2: "Congress path… still hard-off by its own switch" — false, present tense | no `programs` key in `config.yaml` or `core/config.py`; only gate is `core/pipeline.py:391-396` |
| E2 | §3.1 heat row: scoping does not remove trend risk from heat | `strategy/risk_manager.py:125-137`; fallback `:131`; false WARNING `:132-136`; positions from `core/pipeline.py:435` |
| E3 | §3.1 mislabels the consumer at `:440` | the trade-table read at `core/pipeline.py:440` is `get_open_trades()`; `calculate_open_position_risks` is at `:439` |
| E4 | §3 omits all broker-derived risk inputs | `core/pipeline.py:438` → `strategy/risk_manager.py:259`; `:445`; `:226` → `strategy/drawdown.py:57-66`, `:40-54` |
| E5 | §3 covers 14 of 16 survey rows; rows 2 and 12 disposed of nowhere | `docs/worknotes/SURVEY-002-trade-consumers.md` rows 2, 12 vs CH-038 §3.1/§3.2/§3.3 |
| E6 | §5 omits the account-level series the CH-032 scorecard is built from | `data/database.py:953`; `docs/BENCHMARK_COMPARISON.md:45,92,157`; survey §3.3 final bullet |
| E7 | §6 contradicts adopted CH-036 condition 4 | `docs/CHANGE_HYPOTHESIS.md:2083` vs CH-038 §6 |
| E8 | §6 "`program` column defaulting to `'congress'`" — fail-open default | `data/database.py:75-95` schema |
| E9 | §6's new-code table omits the stop-cancel path §2 requires | `execution/broker.py` has no cancel function (`:67`, `:199`, `:237` are the only order calls) |
| E10 | §6 omits `execution` from `strategy_config_json()` (condition 8 requires both) | `core/config.py:200-205` — verified the CH's underlying claim: only `technical`/`risk`/`congress`/`claude` are hashed, so D-H **is** false as written |
| E11 | §4 bullet 1 is not a guarantee of anything | row already pre-written (`data/database.py:356-376`); stop id cannot be; real window is `update_trade_fill` `:379-392` → `update_trade_stop`, matched by `get_trades_missing_stops` `:409-425` over `CONFIRMED_OPEN_STATUSES` (`core/models.py:201-204`) |
| E12 | §11's self-correction is **accurate but incomplete** | `docs/CH036_PANEL_POSITIONS.md:206` confirms the stitch at `docs/CHANGE_HYPOTHESIS.md:2049`; but the identical stitch sits at `docs/CH036_PANEL_POSITIONS.md:12-13` in the governing file, unnamed |
| E13 | §9 cites §3.2's band, omits its direction of travel | `docs/RISK_RESEARCH.md` §4 Tier C: *"already looser… If anything, this gets tightened"* |
| E14 | inherited citation drift | `ai/weekly_reflection.py:81` is an import; the call is `:88` |
| E15 | (survey, uncaught by LEAD REVIEW) "logs an ERROR" | `ai/post_trade_reflection.py:34-38` logs **WARNING**; the ERROR at `:29` needs a missing `trade_id` |
| E16 | (survey brief / LEAD REVIEW C2) cites a section that was never filed | no Assumptions heading in `SURVEY-002` (§3.1–§3.5, then LEAD REVIEW); `AGENTS.md` §9 does not exist in the repo — `find` returns only `dashboard/node_modules/recharts/AGENTS.md`. C2's **conclusion** (rows 2 and 4 are DEPENDS) is correct; its **citation** is to a document not in evidence |

Verified true in CH-038, for the record: §3.2's defence of not scoping `get_trades_missing_stops` (`data/database.py:409-425` — a row with a stop id never matches; scoping it *would* be a defect); §3.3's account of `detect_unprotected_positions` and `_enforce_stop_coverage`; §5's query and its single in-repo caller (`grep -rn count_completed_cycles` → `data/database.py:981`, `scripts/push_state.py:25,143`); §6's `strategy_config_json()` finding; §9's "complies with §4 in full".

---

## Orchestrator note

The lead drafted CH-038, convened the panel, and resolved no merits question. Its §2 exit sequence was broker-impossible, its §6 reversed a binding CH-036 condition, its §9 cited the risk envelope backwards, its §3 inherited a survey's scope boundary as if it were the system's perimeter, its §5 protected one of two implementations of the same measurement, two of its four "open questions" were already-adopted conditions, one of its five bite tests could not go red, and its effort figure was low by five to six days. The corrections are entered in the ledger rather than rewritten away.

Two of the panel's findings are about the lead's own corrections to the agy survey: LEAD REVIEW C2 cites an "Assumptions section" that was never filed and an `AGENTS.md` §9 that does not exist on this branch, and it did not catch that the survey's row 12 says ERROR where the code logs WARNING. The conclusions of C1–C4 stand; two of their citations do not.

**Where this file and the ledger synthesis differ, this file governs.**


---
---

# SECOND PANEL — on the revision

**Convened** 2026-10-16 by the orchestrator, as lead, on the revised CH-038
(branch `docs/ch-038-revision`, commit **`8c2620f`** — *"revise against the 53
panel conditions; rule the five splits"*).

**Five independent Opus agents, run in the background, each in its own
detached git worktree, none with sight of the others' work or verdicts.** Each
was given the revised CH, this file (first panel), and **its own lens's prior
position**, and was asked three things: whether each of its own blocking
conditions is discharged **in the text** rather than deferred; the five
questions §20 puts to the panel; and anything new the revision introduced.

The convening text stated no verdict. A convening text that states its own
verdict makes the review a ratification (`docs/STRATEGY_REVIEW.md` §4).

## Result

| Lens | Verdict | Prior conditions | New blocking conditions |
|---|---|---|---|
| 🎯 PM | AUTHORIZE WITH CONDITIONS | 9 of 10 discharged | 9 (B11–B19) |
| 🏗️ Architect | AUTHORIZE WITH CONDITIONS | all 9 discharged | 10 (B10–B19) |
| 📈 Trading Expert (lead) | AUTHORIZE WITH CONDITIONS | 10 reviewed, D2 re-ruled | 14 (B11–B24) |
| 💻 Developer | AUTHORIZE WITH CONDITIONS | all 10 verified against source | 12 (C11–C22) |
| 🔍 Reviewer | AUTHORIZE WITH CONDITIONS | all 14 discharged | 14 (R15–R28) |

**5/0 AUTHORIZE WITH CONDITIONS again, and the status is unchanged: REVISION
REQUIRED. No code may be written against CH-038.**

**Effort re-ruled (binding, Developer lens governs per CH-036): 13–16 days,
point 14.5 → 19–22 days, point estimate 20.25.** The floor is **15.0** even
with every strikeable item struck on the record. The Developer carried two
hard refusals: no unit is discounted for a promise that something is "simple",
and unit 4 is not repriced downward short of an executed paper round trip.

## The count went up, and the reason matters more than the count

Panel 1 raised **53** conditions. The revision discharged them — the panel
confirms that: the Architect and the Reviewer found every one of their prior
conditions closed, the Developer verified all ten against source, the PM found
nine of ten properly discharged. Panel 2 nevertheless raised **59 new ones**.

**Five of the six convergent findings below were introduced by the revision
itself.** They are not residue from the original CH; they are defects in the
answers to the first panel.

| # | finding | lenses | introduced by the revision? |
|---|---|---|---|
| 1 | The §3.3 mutual-exclusion validator aborts the service. `load_config` reaches `sys.exit(1)` on a `ValidationError` (`core/config.py:240`), called at startup (`main.py:74`). Both programs enabled takes the service down — and it must stay up to record NVDA's fill (CH-032 conditions 3 and 4). | PM B16, ARCH B12, TE B24, DEV C11, REV R16 — **5/5** | **Yes** — §17 D6, written to answer the Architect's own AUTHORIZE condition |
| 2 | Amendment §7 P3's durable artifact cannot be queried. `system_events` is `(event_type, details, created_at)`; it has no `program` and no `severity`. The gate the revision made *mandatory* has nothing to read. | ARCH B13, TE B11, DEV C21, REV R15 — **4/5** | **Yes** — the §7 rewrite under CH-036 condition 16 |
| 3 | `docs/project/STORY_MAP.md` S14.1 still mandates the parallel bar fetch that §17 D8 overturns. The Story Map is the spec (Critical Rule 6). | ARCH B11, TE B13, DEV C22 | **Yes** — §17 D8 |
| 4 | `trend_decisions` is given a `UNIQUE` constraint and no schema, and two parts of the CH want opposite things from it. | ARCH B15, TE B17 | **Yes** — §4's idempotency mechanism |
| 5 | The 1987 arithmetic and its cost framing are now wrong in three documents, and the re-derivation lacks the external reference CH-036 condition 9 demands elsewhere. | TE B22, REV R23 | **Partly** — the correction was applied, incompletely |
| 6 | The 25% ruling is not reconciled across the binding documents and one wins on precedence; §17 D1's rename convention defeats §7.3's source-level invariant. | REV R21 + R18, DEV C12 | **Yes** — §17 D1 and D3 |

Two further structural findings, each raised by one lens and each true:

- **§17 contains no D5 and no D6.** Two cross-references in the revised text
  point at nothing (Architect B19). The rulings exist in the work plan; they
  were never written into the section that was supposed to hold them.
- **Binding documents were edited ahead of the panel being asked to rule on
  them** (PM B18) — the amendment §7 rewrite and the STORY_MAP change landed on
  the branch before any lens saw them.

**What holds the Reviewer back from an unconditional AUTHORIZE is one clause**:
§7.6 specifies a neutering and its effectiveness proof for two rows of
seventeen (R19). That is this project's own `feedback_verify_tests_bite`
lesson, and it is the same lesson the agy-fence work re-learned the expensive
way in the same week.

## Where this leaves the process

Panel 1: 53. Panel 2: 59, five of six convergent findings generated by the
remedy for panel 1. The effort ruling moved 13–16 → 19–22 with a floor of 15.0.
A third revision is authorized by the operator **only under a pre-registered
stopping rule**, filed as CH-038 §21 before the revision is written.

---

# 🎯 PM lens — CH-038 revision of 2026-10-16, second panel. Recorded verbatim.

Branch reviewed: commit `8c2620f` ("docs(ch-038): revise against the 53 panel conditions; rule the five splits"), read in a detached worktree. No file modified. Every `file:line` below was re-derived against the working tree at that commit; where I say "verified" I ran the command, I did not read the CH's claim that it had.

---

## A. VERDICT

**AUTHORIZE WITH CONDITIONS** — and, in my lens, **the CH remains REVISION REQUIRED: no code may be written against it until B11–B19 and B9's residual are discharged in the text.**

Nine of my ten blocking conditions are discharged in the text, most of them properly and three of them better than I asked. The document is now an implementation CH rather than a design note: it has the header schema, a falsification section, the twenty-row coverage table, the mechanism where it previously had prose, and — the thing I value most — it corrects its own errors by name rather than quietly. §0's statement that *"every substantive defect that panel found was in the lead's prose, and every one was found by re-deriving a claim rather than citing it"* is true, and the revision behaved accordingly.

It is not authorized to be built, for a reason that is the same defect class the revision congratulates itself on fixing: **three of the revision's own new rulings cross a binding document, and in each case the document was not amended and the crossing was not named.** D8 rules that `data/market.py::fetch_historical_bars` will be modified, where `docs/project/STORY_MAP.md:522` says it "is not modified" — and S14.1 is not edited in this commit. D4 rules a per-program log demotion inside `ai/post_trade_reflection.py`, where `docs/CHANGE_HYPOTHESIS.md:2812` says *"Nothing in this CH edits a file under `ai/`."* §6.3 rules a new attestation path that re-baselines `clean_config_hash` during a drawdown, where `docs/project/PERSONAS.md:94-96` names exactly one override and it already does precisely that, with a written justification the new path drops. Critical Rule 6 is mine, and Critical Rule 7 is adjacent to it: the spec is the spec, and the Tinker Lockout is a feature.

And one gate that this change set made mandatory cannot be evidenced at all: the rewritten amendment §7 P3 requires `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')`. Verified against the live schema — `system_events` has exactly `(id, event_type, details, created_at)` (`data/database.py:118-123`, and `PRAGMA table_info` on `captrader.db` returns the same four). Neither column exists, and CH-038 mentions `system_events` **zero** times. The CH built the gate's obligation and not its instrument.

None of that is a reason to decline. Option (ii) is the branch I argued for at CH-036, the scope has not crept into live, no marker is written, `execution.enabled` stays false, and every defect above is curable in text plus, for B12, a small schema addition. My DECLINE triggers are stated below and none has fired — though B14 comes within one editing decision of firing (a).

---

## B. MY TEN PRIOR BLOCKING CONDITIONS, ONE BY ONE

### B1 — *"§6's `trading_halted` rule contradicts CH-036 condition 4 and STORY_MAP S14.2. Strike it and replace with the asymmetry."*

**DISCHARGED IN THE TEXT, and in the strongest form available.** §6.2 (`docs/CHANGE_HYPOTHESIS.md:2873-2906`) strikes the clause explicitly — *"The first draft said the trend step is 'skipped whenever `trading_halted` is set.' That is struck"* — restores condition 4 by name, names the two steps (**0.6 exit / 5.5 entry**), and gives the seven-row gate-by-gate table condition 4 required (`:2896-2904`). Both of condition 4's textual requirements are met: the step the program occupies, and what each gate does to each side.

Verified, not accepted:
- `trading_halted = True` initialisation at `core/pipeline.py:223` ✓
- cleared only in the success branch at `core/pipeline.py:262`; the `except` that keeps it closed is `core/pipeline.py:264-266` ✓ (the CH's citation is exact)
- `_enforce_stop_coverage` **def** at `core/pipeline.py:58`, **called** at `core/pipeline.py:283`, setting `trading_halted = True` at `:284` ✓ — the revision's correction of the panel file's `:279` is right
- Steps 6–7 in the always-runs tier at `core/pipeline.py:577-601` ✓

The reasoning added in §6.2 for *why* placement is after `:283-284` and not before it, not inside Step 5's `elif not trading_halted:` block, and not after Step 7, is correct and is more than I asked for. The Architect's second clause — *"no program's normal operation may set a state that suspends another program's exit"* — is the right generalisation and I adopt it.

One residual, not blocking: CLAUDE.md Critical Rule 5 ("fail safe, not fail open… skip the trade") is never mentioned in §6.2, and an ungated sell is the one place in this system where a component failure does **not** cause a skip. The resolution is obvious (selling is the conservative direction, and condition 4 is binding), but the CH should say the words, because the next reader will check Rule 5 against the gate table and find no answer.

### B2 — *"§7 bite test 1 is vacuous as written. It cannot go red."*

**DISCHARGED.** §7.1 (`:2970-2978`) concedes it in terms — *"It cannot"* — and replaces the assertion with the integer: on a fixture of one congressional and one trend closed row, `count_completed_cycles() == 1` and `_build_gate_b()["completed"] == 1`; neutered, both read 2. It also adds the effectiveness proof (a trend-free fixture returns identical values before and after the neutering), which is `feedback_verify_tests_bite`'s actual requirement and which my condition did not demand.

Verified: `GATE_B_REQUIRED = 1` at `scripts/push_state.py:46`; `"passed": completed >= GATE_B_REQUIRED` at `scripts/push_state.py:145`; `completed = count_completed_cycles()` at `:143`. Live DB: `SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL` = **7** (8 rows total, NVDA the only `stop_placed`). The revision's correction of my own figure (6 → 7, UBS closed 2026-09-24) is right and my panel figure is the stale one.

§5 correction 1 also fixes the "n = 8" sentence I flagged: *"Nothing in the repo compares against 8."* ✓

### B3 — *"A condition-coverage table for all twenty CH-036 conditions, in the CH text, before the first line of code."*

**DISCHARGED.** §18 (`:3414-3435`) is the twenty-row table. I checked all twenty rows against the verbatim condition list at `docs/CHANGE_HYPOTHESIS.md:2080-2099` — the detailed audit is in **D.5** below. Summary: eighteen rows are honestly dispositioned, one (row 5) materially understates the deviation it declares, and one (row 16) records a cure without recording its consequence. Only condition 18 is deferred, and it is deferred on its own terms (*"before any live step"*), which is correct.

### B4 — *"§10 Q4 is not an open question. It is a binding condition being re-litigated."*

**DISCHARGED, and the arithmetic is now in the text.** §10 Q4 (`:3135-3139`) reads *"Never open. CH-036 condition 6 settled it and S14.3 specifies the answer,"* and §6 now lists `strategy/phase_gate.py` in the new-code table (`:2800`) with per-program `validate_execution_authorization(program)` — the row that was absent from the first draft entirely. §18 row 6 states the control count: today **two**, design keeps two and adds the mutual-exclusion validator as a third.

Verified: `validate_execution_authorization()` takes no argument today (`strategy/phase_gate.py:156`); the single account-wide gate pair is `core/pipeline.py:391-396`; `docs/project/VISION.md:86` does end *"Each program has its own switch (`programs.congress.enabled`, `programs.trend.enabled`); enabling one cannot enable the other."* ✓

I re-derived the post-change count rather than accepting it. Today: `execution.enabled=false` (1) + no marker (2). After: `execution.enabled` is **true** for the paper phase, so that control is spent; what blocks a congressional order is the marker's per-program attestation (1), `programs.congress.enabled=false` (2), and the mutual-exclusion validator (3). **Three ≥ two.** Condition 6 is met, and the CH is right that the validator *adds* rather than disturbs.

The CH does not say the one sentence an operator reading this needs: **the paper phase requires flipping the account-wide `execution.enabled` to true**, which CLAUDE.md lists under standing prohibitions and which CH-036 + condition 7 are the authority for. The amendment says it (`docs/TREND_PROGRAM_AMENDMENT.md:293-294`); CH-038 does not. Add it. Non-blocking on its own; folded into B17.

### B5 — *"§6 drops `execution` from the hash and omits the bless entirely."*

**DISCHARGED on the hash; discharged-with-a-defect on the bless.** §6's config row (`:2797`) now requires *"`programs` **and** `execution` added to `strategy_config_json()`"*, and §6.3 (`:2908-2934`) is a full treatment including the measured obstacle.

Verified every figure in §6.3 independently:
- `strategy_config_json()` hashes exactly `technical, risk, congress, claude` (`core/config.py:200-205`) ✓ — `execution` absent, so amendment D-H is false as written ✓
- live `clean_config_hash` = `6a44f4aa185a93df`, `equity_hwm` = `120811.24`, `tinker_lockout_advisory_active` = `1` (queried read-only from `captrader.db`) ✓
- `config.strategy_config_hash()` computed in the project venv = **`d9554cb5118753fd`** ✓ — the header's "Config hash before" is correct
- the locked branch does not call `save_clean_config` (`strategy/drawdown.py:243-253` plus the fall-through to `:271+`) ✓, so the CH's "it stays un-blessed indefinitely" is right
- the lockout is advisory-only: `check_tinker_lockout` only alerts in the pipeline (`core/pipeline.py:270-281`), it never sets `trading_halted` ✓, and `docs/project/PERSONAS.md:94` says the service *"refuses to use the changed values"* — so the CH's "contrary to PERSONAS D2's wording" is accurate ✓

**The defect is the remedy**, and it is B13 below: the chosen attestation path is a second, undocumented lockout override, built on a false characterisation of the documented one.

Residual on condition 8's literal text: it requires *"hash before/after and keys enumerated in the CH."* Hash-after cannot exist before the code does, and the header says so honestly; the key set is derivable from §6 but is not enumerated as a list. Enumerate it (`technical, risk, congress, claude, programs, execution`) — one line.

### B6 — *"The trend close record is unspecified, and the existing close path cannot produce it."*

**DISCHARGED, twice over.** §3.5 (`:2672-2683`) is a new bucket — *"consumers that will never see the trend exit, and so cannot close it"* — naming all three consequences I listed (row stays open forever, `reconcile_positions` logs every cycle, the unlinked stop becomes an orphan). §2 step 6 (`:2558`) assigns the write: *"The program writes its own close record."* And §2's six-step sequence answers the ordering question I raised with the live measurement I did not have: `qty_available = 0` on both open positions, so **cancel → poll to terminal → assert `qty_available` → sell**, with both failure branches stated.

Verified: `process_closed_positions` at `execution/position_tracker.py:580`; `check_stop_orders` closes a row only on `order.status == OrderStatus.FILLED` of the **stop** order (`execution/position_tracker.py:562`); "Trade in DB but not in Alpaca" at `execution/position_tracker.py:150-153`; `ORPHAN_AGE_THRESHOLD_MINUTES = 30` at `:31`; the repo's only cancel call at `:271` behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS`; `place_market_sell` and any cancel primitive both **absent** from `execution/broker.py` (defs are `_get_trading_client`, `reset_client`, `get_account_equity`, `place_market_buy`, `extract_fill`, `_wait_for_fill`, `place_trailing_stop`, `execute_trade`) ✓.

I also checked the residue D2 leaves and the CH does not discuss: after a successful cancel, the row carries a stop id pointing at a CANCELED order. `check_stop_orders` neither errors nor logs on a non-FILLED status (`execution/position_tracker.py:553-562`) — so there is no per-cycle error spam and amendment §7 P3 is not tripped by that path. The CH could have said so; it is fine as is.

### B7 — *"The consumer table is incomplete, and it drops the two rows its own LEAD REVIEW flagged."*

**DISCHARGED.** §3.7 (`:2687-2700`) dispositions rows 2 and 12. I mapped all sixteen survey rows (`docs/worknotes/SURVEY-002-trade-consumers.md:7-22`) against the revision and **every one now lands in a bucket**: 1 → §3.1-removed (kept as a pin), 2 → §3.7, 3/5/13/14/16 → §3.1, 4/6/8/9/10/15 → §3.4, 7 → §3.3, 11 → §3.5 + §6.1, 12 → §3.7. Two consumers invisible to the survey are added (`research/studies/benchmark_comparison.py:70`, `data/database.py:638`).

Row 2's answer is better than a disposition — it is a schema decision that makes the verdict true by construction: NULL `signal_id` + the INNER JOIN at `data/database.py:291` (`FROM trades t JOIN signals s ON t.signal_id = s.id`, inside `_PAST_TRADES_QUERY` at `:286-296`) ✓ verified.

### B8 — *"Condition 5 says 'every consumer… with a bite test each.' Five of the seven scoped consumers have none."*

**(a) DISCHARGED.** §7.6 (`:2989-3010`) is a nineteen-row test table with one test per scoped consumer, each required to go red under a neutering shown effective. The two tests I could not make bite are relabelled **pins** (§7.3, §7.4) with an honest sentence — *"A test that cannot go red is a pin, not a bite test, and calling it one is the defect"* — and a source-level invariant is added that does bite (the token `program` appearing in `detect_unprotected_positions` or `_enforce_stop_coverage`). That is exactly right and it is the single best paragraph in the revision.

**(b) DISCHARGED IN THE BODY, UNDERSTATED IN §18.** My condition was that the substitution be *declared as a deviation from condition 5's enumerated list, with reasoning, not performed silently.* The body does give reasons (§3.3 for `calculate_open_position_risks`, §3.4 for the safety readers, §6.1 for `process_closed_positions`). But §18 row 5's declaration names only **three** of them — *"CH-036's own list names `get_open_trades`, `reconcile_positions` and `check_stop_orders`, which §3.4 declines to scope."* Condition 5 enumerates **eight** consumers (`:2084`); of those, **seven are not scoped** (`get_open_trades`, `get_trades_missing_stops`, `retry_missing_stops`, `reconcile_positions`, `calculate_open_position_risks`, `check_stop_orders`' missing-stop path, `process_closed_positions`) and exactly **one** is (`count_untraceable_trades`). The coverage table is the artifact the operator reads; it must say "one of condition 5's eight is scoped; here is each of the other seven and why," not name three. See **B15** for the fix.

Also: `get_open_trades` appears **once** in the entire CH, in that §18 sentence. Its substantive disposition is §3.3's (scoping the `open_trades` argument is the wrong fix) — correct, but §3.3 never names the function.

### B9 — *"§6 omits S14.1's `trend_decisions` table and all of S14.3, S14.4, S14.5 and S14.6."*

**PARTIALLY DISCHARGED — and this is the condition I am keeping open.** The title still reads `(S14.1–S14.6)`. Token counts over the CH-038 entry: `S14.1` appears once (**in the title**), `S14.6` once (**in the title**), `S14.3` once (§10 Q4), `S14.4` once (§4.1), `S14.5` **zero**, `Telegram` **zero**.

What is now covered, substantively if not by label:
- **S14.1** — `trend_decisions` table ✓ (§4.1, §6), bar spec ✓ (§6), ≥12 month-ends ✓, the hand-computed fixture ✓ (§7.7, pre-committed to the cent: SMA10 **712.96**, Aug-2026 close **767.05**, IN, 6 shares). **Residual:** S14.1 requires the row persist *"the ten closes, the mean, the price and the timestamp"*; §6 specifies only `UNIQUE(month_key)`. The column set must be stated.
- **S14.3** ✓ via §6's `phase_gate` and config rows.
- **S14.4** — the "row on every evaluation including no-action months" ✓ (§4.1). **The second acceptance criterion — *"A Telegram message on every decision day stating state, action and inputs"* (`docs/project/STORY_MAP.md:558`) — is absent from the CH entirely.** Telegram shipped (CH-025) and is the channel that exists precisely because console output is pull-only and let IBP run eighteen days. A monthly program whose only output is a DB row has no operator-facing event at all.
- **S14.5** ✓ substantively (§7.6 covers rule math, idempotency, the congress hard-off, the config model; §4.5/§18 row 19 cover the smoke test) — unlabelled, which is fine.
- **S14.6** — *"the amendment's §7 gates, implemented in `strategy/phase_gate.py` where checkable (decision count, error count, first-live-trade timestamp)"* (`docs/project/STORY_MAP.md:563-565`) is **absent**. §6's `phase_gate.py` row covers only per-program authorization. Condition 18 defers the first-live-trade timestamp correctly, but decision count and error count are paper-phase gates, checkable now, and nothing in the CH builds them — which is the same hole as B12.

**Condition stands:** either §6 covers S14.4's alert and S14.6's checkable gates, or the title is narrowed to the stories the CH implements and a follow-on CH is named. My original words.

### B10 — *"Restore the template header and a falsification section."*

**DISCHARGED.** Header block at `:2361-2374` carries every template field from `docs/CHANGE_HYPOTHESIS.md:27-39` — Date, Status, What changed, Why, Hypothesis, Falsification criterion, Observation window, Prompt version, Config hash before, Config hash after — plus Type, Authorized by, and "Changes admissions?". §19 (`:3437-3474`) is a six-condition falsification section, each with a named detector, and it is written to match the rewritten amendment §7 rather than drifting from it. "Config hash after: CHANGES" rather than a value is the honest answer when no code exists; enumerate the keys (see B5).

---

## C. MY THREE DECLINE TRIGGERS

**(a) *"If B1 is resolved by amending STORY_MAP S14.2 or CH-036 condition 4 to match the code, rather than amending the code to match the spec."*
→ HAS NOT FIRED.** B1 is resolved the right way round: condition 4 is restored and quoted, the CH's own clause is struck, and `docs/project/STORY_MAP.md:544`'s "the evaluation and the IN→OUT sell should still sit outside the entry gates" is untouched by this commit's S14.2 diff (verified by `git show HEAD -- docs/project/STORY_MAP.md`: the diff adds the `trailing_stop_pct=25.0` persistence, the Layer-2 no-op and the cancel-then-sell ordering, and narrows "25–30%" to "25%"; it changes nothing about the halt).

**Warning, because the trigger is one editing decision away from firing on a different item.** B14 below is the same inversion in its other form: D8 rules that the code will contradict `docs/project/STORY_MAP.md:522`, and the spec is left standing. If the response to B14 is to edit S14.1 to permit the modification — rather than write the trend-only function S14.1 specifies, or obtain the operator's sign-off on a STORY_MAP amendment that states the risk the criterion was written to prevent — **trigger (a) fires and I flip to DECLINE.**

**(b) *"If any of B3's missing conditions — specifically 12, 13, 14 or 16 — is marked 'to be specified at implementation' or 'open — <lens> to specify.'"*
→ HAS NOT FIRED.** §18 marks 12 **Addressed** (§4.1, §2 — ET month key, persisted `last_evaluated_month`, `price` = live quote at submission, late-cycle tolerance = retry every cycle until taken, missed month is a P3 failure), 13 **Addressed** (module constant; strict Pydantic rejects `programs.trend.ticker`), 14 **Addressed** (§2's failure branches + escalate-until-flat), 16 **Addressed** — and 16 is actually discharged in the same change set, not promised: `docs/TREND_PROGRAM_AMENDMENT.md:275-408` is rewritten, with P2 made mandatory, P3 given an artifact, L1 struck and replaced by L1′, a termination clause at §7a, a non-performance stop criterion at §7b, and the original text preserved verbatim at §7c. I verified the rewrite exists rather than accepting that it does.

The one partial deferral — condition 9's external-reference check, *"owed at implementation"* — is faithful to condition 9's own words (*"before the first order"*), is flagged rather than buried, and is not one of my four. It does not fire (b).

**(c) *"If a `programs.trend.ticker` key appears, or if any scoping — of any kind, for any reason — is proposed inside `detect_unprotected_positions`, `_enforce_stop_coverage`, the drawdown halt, or the Tinker Lockout."*
→ HAS NOT FIRED.** No ticker key; §6 requires strict Pydantic to *reject* one and §7.6 tests it. §3.6 names the four untouchables; §7.3 adds a source-level invariant that the token `program` appears nowhere in the detector or the coverage enforcer; §19.1 makes a program-shaped condition in a guard a falsifier. SPY is a module constant. The design needs none of it, which was always the point.

**One item I examined hard against (c) and ruled does not fire it:** §6.3's attestation path. It is not *scoping* — it introduces no program-conditional branch inside the lockout — so (c)'s literal terms are not met. It is a **second override mechanism**, which is a Critical Rule 7 problem rather than a trigger (c) problem, and I raise it as B13 rather than as a DECLINE. I record that distinction deliberately: a trigger I wrote means what it says, and stretching it to catch something it does not cover would be the same offence as softening one.

---

## D. THE FIVE QUESTIONS §20 PUTS TO THE PANEL

### D.1 — §3.3's config-level mutual-exclusion validator. Is it the right trade, and what does it cost that the CH does not say?

**Direction: right. Claim: overstated. Cost: three, all unstated.**

It is the right trade because it buys the elimination of an entire class of attribution machinery for five lines, it adds a control rather than removing one, it is honest about a fact that is otherwise only in prose (the congressional program is closed), and it moves in the conservative direction VISION §7's directional rule prefers. I support it.

**Cost 1 — the claim is false as written, and the counter-example is sitting in the account right now.** §3.3 says the validator *"makes every input in §3.2 moot."* §3.2's three inputs are broker-derived: `current_positions = len(positions)` (`core/pipeline.py:438`), `calculate_ticker_exposure(positions)` (`:445`), and the shared `equity_hwm` / drawdown (`:226-227`, `strategy/drawdown.py:40`). The validator disjoins the two programs' **enabled flags**. It does not disjoin their **positions**. NVDA is open today (`status='stop_placed'`, verified in `captrader.db`), CH-032 condition 3 requires the service to stay up until it closes, and the amendment puts live-small *after* NVDA closes but starts the paper phase immediately — so for the whole of the paper phase the account holds a congressional position and a trend position simultaneously, both in `positions`, both ratcheting the shared high-water mark. §3.3 then contradicts itself four sentences later: *"It does not fix the account-level equity series"* — which **is** §3.2's third row. One of those two sentences has to go, and it is the first one.

The practical harm is small (the two scopable inputs gate congressional *entries*, which are blocked) but the *claim* is the kind this project has been burned by three times, and §3.6's "honest qualification" paragraph explicitly rests the defence for scoping two risk-engine guards on the validator: *"That is the whole defence."* A defence that is true of entries and stated as true of inputs is the CH-035 sentence shape.

**Cost 2 — a config-load failure is a service that does not start, and the service is required to stay up.** A Pydantic model-validator that raises at load means `main.py` cannot start. Under systemd with `Restart=on-failure`, a config with both flags true produces a restart loop, and the thing that stops running is the service CH-032 condition 3 keeps alive to record NVDA's fill, `closed_at`, `realized_pnl` and Layer-2 reflection. The CH says "Five lines; fails at load" and stops there. It does not state the failure behaviour, does not test it, does not say what the operator sees, and does not say how to recover. For a five-line change that is a one-paragraph fix, but it must be in the text (B16).

**Cost 3 — it does not solve the problem, it defers it, and it makes the deferral invisible.** The day a future operator wants both programs enabled — which CH-032's "neither falsified nor intact" leaves open, and which VISION §7's four-part re-entry requirement contemplates — §3.2's three broker-derived inputs come back untouched, and the design slot that would have solved them has been spent. That is an acceptable trade *today*; it is only acceptable if it is recorded as a trade. The CH should say, in §3.3, that re-enabling the congressional program requires removing or relaxing this validator, which is a code change under a new CH on top of the strategy review VISION §7 already requires — and that at that moment the §3.2 problem is unsolved and must be solved then.

### D.2 — §17 D2, the exit never NULLs `alpaca_stop_order_id`. (Reverses the Trading Expert's specified step 2.)

**Upheld, and the ruling's reason is verified rather than asserted.** `retry_missing_stops` is called at `core/pipeline.py:104` and `detect_unprotected_positions` at `core/pipeline.py:117` — I confirmed both line numbers, and both are inside `_enforce_stop_coverage` (def `:58`), i.e. the same function in the same cycle. So a NULLed row does not wait for a crash to be re-protected; it is re-protected within the same cycle, on a position mid-exit. `get_trades_missing_stops` matches only `alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = ''` (`data/database.py:421`, inside the function whose def is `:409`) ✓, so a row that keeps its id never matches. The TE's objective — that a crash mid-exit leaves a protected position — is met instead by the guard doing its job loudly, and by the sell being ungated and escalating until flat.

From my lens specifically: D2 **reduces** scope (no NULL/restore choreography, no second code path fighting a guard monthly), and it keeps a shared column from being used as a signalling channel to steer a detector — which is the Reviewer's carried test, *"no guard is modified" is not "no guard's behaviour changes."* I support it.

Two conditions on the ruling, both cheap:
1. `docs/project/STORY_MAP.md:541` was edited **in this same commit** to state "The row's `alpaca_stop_order_id` is never nulled during the sequence" — i.e. the spec now encodes a lead ruling the panel is being asked to rule on. If the Trading Expert overturns D2, the S14.2 bullet must be reverted in the same change set. See B18.
2. The CH should state the residue: after a successful cancel, the row holds an id pointing at a CANCELED order until the close record is written. I checked `check_stop_orders` (`execution/position_tracker.py:553-562`) and it neither logs nor errors on a non-FILLED status, so there is no per-cycle noise and P3 is not tripped — but that is a fact the CH should assert and pin, not a fact the next reader should have to re-derive.

### D.3 — §17 D3, `TREND_STOP_PCT = 25.0` as a module constant with no config key.

**Upheld on mechanism, with one condition, and the CH understates what is lost.**

Procedurally this is exactly what my Q1 answer demanded last round: *"the CH text must name one figure before the first line of code… an implementation CH that ships a range is a dial the operator can turn later without a CH."* The CH names one figure, derives the deviation against one number rather than a band, and cites `docs/RISK_RESEARCH.md:28` correctly this time — I verified the row reads `| **Trailing stop** | 15–20% | 7–25% | **Loose** (swing standard is 7–10% or 2–3× ATR) | Consider *tightening*, not loosening |`, and `:91` reads *"already **looser** than swing literature recommends. If anything, this gets tightened in a future CH."* The first draft cited a criticism as an endorsement; §9 says so in those words. That correction is worth more than the number.

The precedent is real: `MIN_TRAILING_STOP_PCT = 15.0` / `MAX_TRAILING_STOP_PCT = 20.0` at `strategy/risk_manager.py:21-22`, under a comment that says *"this is a specification bound, not an operator dial. Exposing it in config.yaml would create a tinker surface on the exact parameter the 2026-08-01 strategy review ruled must not be loosened, and would change the strategy config hash."* CH-036 condition 13 already forbade a ticker key on the same reasoning. A width dial Pydantic will accept a new value for is a tinker surface; F1 is the project's named failure mode; three lenses wanting a bounded key does not make it less of a dial.

**What the CH understates.** It says the constant is *"governed by git and the all-five perimeter, not by the lockout hash — a weaker control in one respect and a stronger one in another, and the CH says so rather than claiming both."* It says it, but it does not say **which** respect is weaker, and the answer matters: a module constant can be changed **during a drawdown without tripping the Tinker Lockout**, because the lockout compares `strategy_config_json()` (`core/config.py:200-205`) and a module constant is not in it. That is precisely the state D2 exists to freeze. The existing `MIN/MAX` constants have the same property and the repo accepted it, so I do not reverse the ruling — but the replacement control must be named.

**Condition:** a test asserting `strategy.trend.TREND_STOP_PCT == 25.0` as a literal, so that an edit to the constant goes red in CI, plus a line in the CH recording that the width is **not** hash-governed and that changing it requires a CH. §7.6 currently pins the *row* (`trailing_stop_pct = 25.0`), which is necessary for `_place_recovery_stop` (verified unclamped at `execution/position_tracker.py:504`) but is not the same assertion.

### D.4 — §17 D1, `program TEXT NOT NULL DEFAULT 'congress'` in SQL with no Python default at any call site.

**Satisfies the fail-open objection in substance, and I re-derived it rather than taking the reconciliation on trust.**

There is exactly **one** production INSERT path into `trades`: `data/database.py:369`, inside `create_trade`. The only other `INSERT INTO trades` in the tree is `tests/test_reflection.py:40`, a fixture — which the SQL DEFAULT lands in the congressional bucket, i.e. the visible direction. `create_trade` has exactly one production caller today (`core/pipeline.py:508`) and the trend path adds a second. With `program` a required positional, omission is a `TypeError` at import-time-of-use, not a silent congressional row. The migration stays a single atomic `ALTER`: I ran `ALTER TABLE trades ADD COLUMN program TEXT NOT NULL DEFAULT 'congress'` against a populated table on the project venv's sqlite — **3.50.4**, matching the CH's claim — and the pre-existing row read `'congress'` ✓.

So the Reviewer's hole is closed for every writer that exists. Two residuals:

1. **The value foot-gun the "no SQL CHECK" decision leaves open.** A row whose `program` is neither `'congress'` nor `'trend'` is excluded from **both** scoped buckets — silently, which is the exact property §5 names as the recurring failure mode, and the mirror of the nullable-column objection I made last round. `Program(str, Enum)` closes it only if the written value is the enum's value. I tested it: sqlite parameter binding of a `str`-Enum member stores `'trend'` ✓, but f-string or `str()` interpolation stores `'P.TREND'`. Nothing in the repo persists an enum today (`status` is the literal `'pending'` in the INSERT at `data/database.py:372`), so there is no precedent to lean on. **Condition:** one test asserting the stored literal is exactly `'trend'` after a trend insert and exactly `'congress'` after a congressional one.
2. The rename rule (`count_congress_trades_this_week`, never a defaulted `program='congress'` kwarg) is right and is the correct reading of this project's defect class #1 — but it is what makes B11 true, because two of the renamed accessors are called from `ai/`.

### D.5 — §18's twenty rows, checked against `docs/CHANGE_HYPOTHESIS.md:2080-2099`. Is every condition honestly dispositioned?

I read the twenty verbatim conditions and judged each row. **Eighteen are honest. Two are not quite.**

Honest and verified: **1** (done at CH-036), **2** (header + §0; and the CH does not request live), **4** (§6.2, see B1), **6** (§6/§7.6/§10 Q4, control count derived above), **7** (deferred to merge by the condition's own terms — no marker is written by this CH), **8** (§6.3; after-hash necessarily deferred), **9** (addressed, with the external-reference check *flagged as owed* rather than claimed — this is the row I most expected to be smoothed and it is not), **10** (§2 step 6 + the cancel primitive the condition implies and the first draft omitted), **11** (§4.1/§4.5), **12** (§4.1/§2, all three sub-items), **13** (§2/§6/§7.6), **14** (§2/§7.6), **15** (§6), **17** (§6/§7.6; and the row adds the finding that `test_the_real_working_tree_is_not_authorized` is a *scheduled* suite failure — verified at `tests/test_phase_gate.py:200-207`, `assert phase_gate.validate_execution_authorization() != []`, against a CWD-relative `EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")` at `strategy/phase_gate.py:148`), **18** (deferred on its own terms), **19** (§4.5/§7.5), **20** (verified against the DB: IBP closed 2026-09-09, UBS 2026-09-24, NVDA open and not force-closed, n = 7 of 8).

**Row 5 understates the deviation it declares.** Covered in B8(b): three of seven declined consumers are named; one of condition 5's eight is actually scoped.

**Row 16 records the cure and not its consequence.** The row is accurate — condition 16 *was* a lapsed precondition and the rewrite *is* in this change set, which I verified at `docs/TREND_PROGRAM_AMENDMENT.md:275-408`. What it does not say is that the operator accepted the amendment on 2026-09-06 against a **different** §7, and that the rewritten §7 adds obligations the operator never saw: P2 now mandatory with an open-ended clock, a dated termination review at 2027-06-30 with silence terminating the program, five pre-committed switch-off conditions, and L1′. All of those run conservative, so VISION §7's directional rule permits them — but "the operator never agreed to these" is not cured by "they are stricter." See B17.

**Row 3 is a claim with no evidence behind it.** It says D-B was *"re-confirmed 2026-10-13 on the corrected record."* I grepped the repository: `2026-10-13` appears in exactly four places (`docs/TREND_PROGRAM_AMENDMENT.md:119`, `docs/CHANGE_HYPOTHESIS.md:2149`, `:2366`, `:3421`), **all four written by this same commit, all four in the orchestrator's voice, none quoting the operator.** CLAUDE.md is explicit that "the operator writes invocations and acceptances, never the orchestrator," and CH-036's cure C-I set the standard by quoting the operator's own words. Repeating an assertion in four binding documents is the shape of the defect this project named twice (CH-033, CH-035). See B17.

One procedural note in the revision's favour: the retro-edit to the CH-036 ledger entry (`docs/CHANGE_HYPOTHESIS.md:2140-2149`) is done correctly — the superseded sentence is struck through and the correction is dated and labelled, not silently rewritten. That is the right way to amend a concluded entry and I want it on the record as approved.

---

## E. NEW BLOCKING CONDITIONS — B11 ONWARD

### B11 — The CH asserts that nothing under `ai/` is edited, and its own §3.1 and §17 D4 both require editing `ai/`. One of the three statements must go.

`docs/CHANGE_HYPOTHESIS.md:2812` states, immediately under the new-code table: ***"`ai/` must not learn that `programs` exists. Nothing in this CH edits a file under `ai/`."***

Against that:
- §3.1 (`:2628-2629`) scopes `ai/weekly_reflection.py:88` (`get_weekly_trades`) and `ai/weekly_reflection.py:91` (`get_open_position_count`) — both verified as call sites in that file. §17 D1 requires scoped accessors to be **renamed**, never given a defaulted kwarg. A renamed accessor forces its caller to change, and the caller is in `ai/`. The only way to leave `ai/weekly_reflection.py` untouched is to bake congress semantics into the existing name — which D1 forbids as "this project's defect class #1." **Both horns contradict the CH.**
- §17 D4 (`:3309-3320`) rules *"demote the per-close WARNING to debug for program rows."* The WARNING is at `ai/post_trade_reflection.py:35-38`. Demoting it *for program rows* requires that module to distinguish program rows — i.e. `ai/` learns that programs exist — and D4 forecloses the alternative in the same paragraph: *"No suppression at the call site."* D4 also justifies itself by saying suppression would be "a behaviour change to a shared module for no benefit," while the demotion it prefers **is** a behaviour change to that same shared module.
- `docs/project/STORY_MAP.md:542`, edited by **this commit**, now carries the demotion as an S14.2 acceptance criterion. So the spec requires a change the CH's own code table forbids.

**Discharge:** pick one. Either (i) strike the `ai/` sentence and list the two or three `ai/` edits in the new-code table with their line numbers, or (ii) keep `ai/` untouched, which means the Layer-3 scoping happens at `data/database.py` under names the callers already use (and D1 must then carve out an exception, stated), and D4's demotion is replaced by something that does not require `ai/` to know about programs. Whichever is chosen, `docs/project/STORY_MAP.md:542` must match it in the same commit.

### B12 — Amendment §7 P3's durable artifact cannot be produced. The gate this change set made mandatory has no instrument, and CH-038 does not build one.

`docs/TREND_PROGRAM_AMENDMENT.md:300` specifies P3's artifact as ***"A program-tagged query, not a log file: `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')` returns empty across the window."***

Verified against the schema: `system_events` is `(id INTEGER PRIMARY KEY, event_type TEXT NOT NULL, details TEXT, created_at TEXT)` — `data/database.py:118-123`, and `PRAGMA table_info(system_events)` on the live `captrader.db` returns exactly those four. **`program` does not exist. `severity` does not exist anywhere in the schema** (`grep -rn severity --include=*.py` returns only `core/models.py:277` and `monitoring/console.py:105`, both drawdown-level docstrings). `log_system_event(event_type, details)` (`data/database.py:237-243`) has no severity parameter.

CH-038 mentions `system_events` **zero** times, `severity` **zero** times, `log_system_event` **zero** times. Its `data/database.py` row (`:2798`) enumerates the `program` column on `trades`, `trend_decisions`, `idx_trades_program`, the renamed accessors and the `get_trades_since` column-list edit — nothing about `system_events`. The 13–16 day effort ruling therefore does not price two new columns, a changed logging signature and every call site that uses it.

This is the same sentence shape as CH-035 and CH-033, which the CH quotes at `:2763`: a binding document asserts a mechanism and nobody tried to use it. I tried to use it; it does not run.

**Discharge:** either add the `system_events` work to §6 (two columns, a signature change, call-site updates, a bite test, and a re-priced effort line), or rewrite P3's artifact into something the system can actually produce — and note that S14.6's "error count" gate has the same dependency, so the two are one fix.

### B13 — §6.3 builds a second, undocumented Tinker Lockout override, on a false characterisation of the documented one. PERSONAS D2 and Critical Rule 7.

§6.3 (`:2928-2933`) rules: *"an explicit attestation step, invoked once at merge, writing a `config_changes` row that names CH-038 and updates `clean_config_hash`. **Not** the >100-character override file (which is a lockout-defeat mechanism, not an attestation)."*

I read the override path before accepting that characterisation, and it is wrong on all three counts. `strategy/drawdown.py:255-270`, the override branch, does exactly this:
- `log_system_event("tinker_lockout_override", f"Override file accepted. Config hash changed from {clean_hash} to {current_hash}")` — **it is an audit row, naming both hashes**
- `logger.warning("Tinker Lockout OVERRIDDEN via %s — config change allowed during drawdown", ...)`
- `save_clean_config(config)` — **it re-baselines `clean_config_hash`**, which is the one thing §6.3 says the override cannot do
- and it requires `I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md` with **>100 characters of written justification** (`:139-150`), which `docs/project/PERSONAS.md:96` describes as the mechanism and which the proposed path has no equivalent of.

So the documented mechanism already satisfies condition 8 with **no new code**, and the CH's substitute is an undocumented path with strictly **less** friction: no written justification, no operator in the loop, invoked by a script at merge. CLAUDE.md Critical Rule 7 reads *"The Tinker Lockout is a feature. Don't build workarounds. The friction is intentional (PERSONAS.md D2, D5)."* PERSONAS D2 names exactly one override. Building a second is a PERSONAS amendment, which is the operator's, not a CH's.

The proposed path does have one genuine advantage the CH never states: a merge-time attestation is one-shot, where a forgotten override file keeps unlocking every cycle until it is deleted. That is a real argument. It is not the argument the CH made.

**Discharge, any one of:** (i) use D2's documented override with the written justification naming CH-038, and specify the create-run-delete procedure in §6.4's live sequence, with a test that the file is absent afterwards; or (ii) if the one-shot property is worth a new path, say *that* as the reason, amend PERSONAS D2 first with the operator's sign-off, and put the new path on the all-five perimeter with a test proving the pipeline cannot invoke it. Either way, strike the sentence calling the documented override "a lockout-defeat mechanism" — it is the project's own designed attestation and the CH's description of it is false.

### B14 — §17 D8 rules that `fetch_historical_bars` will be modified. `docs/project/STORY_MAP.md:522` says it is not. The Story Map was not amended, and the CH never names the criterion it crosses. Critical Rule 6.

S14.1's first acceptance criterion reads, in full: *"Lookback ≥ 400 calendar days, fetched by a **new trend-only function**; `data/market.py::fetch_historical_bars` is not modified, being the congressional technical path's only bar source."*

§6 (`:2787`) and §17 D8 (`:3327-3341`) rule the opposite: one private `_fetch_daily_bars(...)` that raises, with `fetch_historical_bars` becoming *"a thin wrapper keeping its `try/except` and its current kwargs byte-identical."* The argument offered is CH-001's precedent that `data/market.py` is "a data-source adapter and is not in that protected set," plus the real observation that two bodies diverge under the next fix. **S14.1 is not cited anywhere in the CH.** `git show HEAD -- docs/project/STORY_MAP.md` confirms the commit edits S14.2 and nothing else in §14.

On the merits I think D8 is probably the better engineering — I am not disputing that. I am disputing the order of operations, which is the one rule my lens owns: *the code changes to match the spec, never the reverse*, and *new scope requires updating the doc first*. CH-001's precedent governs CH-001's protected-file list; it does not override an acceptance criterion written specifically for this program after the CH-037 panel. Verified for context: `fetch_historical_bars` is at `data/market.py:44-86`, uses `DataFeed.IEX` with no `adjustment` and `days * 1.5` = 300, and returns `None` on any exception (`:85-87`) — so the CH's description of the delta is accurate and the "it raises" semantic difference is real.

**Discharge:** write the trend-only function S14.1 specifies and record the duplication risk as a known debt with a characterization test pinning both; **or** amend S14.1 in the same change set, with the operator's sign-off, stating plainly what the criterion was protecting (the congressional path's only bar source, on a system where a bar-fetch regression is CH-030's third occurrence) and what replaces that protection (the `StockBarsRequest` characterization test). **If the amendment is made without naming what is being given up, DECLINE trigger (a) fires.**

### B15 — §18 row 5's deviation declaration understates itself: one of condition 5's eight consumers is scoped, seven are not, and the row names three.

Covered in B8(b). **Discharge:** rewrite row 5 to state the count and list all seven with a pointer to the section giving each reason (§3.3 for `calculate_open_position_risks` and `get_open_trades`; §3.4 for `get_trades_missing_stops` / `retry_missing_stops`, `reconcile_positions`, `check_stop_orders`; §6.1 for `process_closed_positions`). The body already has the reasoning; the table must not read as though the deviation is a third the size it is.

### B16 — The mutual-exclusion validator's failure mode is an unstartable service, against CH-032 condition 3's uptime requirement. Unstated, untested, no recovery.

Covered in D.1 cost 2. **Discharge:** one paragraph in §3.3 stating that the validator fails at load, that the service therefore will not start, what the operator sees, and how to recover; a test that the invalid config raises at load with a message naming both keys; and a line in §6.4's live procedure. If the answer is instead "validate and refuse to run the trend step rather than refusing to load," say that and say why, because it is a different design.

### B17 — Two governance preconditions rest on orchestrator prose where this project requires the operator's own words.

(a) **The 2026-10-13 re-confirmation** of D-B option (ii) exists only as four orchestrator-authored sentences written on 2026-10-16 (`docs/TREND_PROGRAM_AMENDMENT.md:119`, `docs/CHANGE_HYPOTHESIS.md:2149`, `:2366`, `:3421`). CH-036 condition 3 requires the operator's re-confirmation; CH-036's own cure C-I set the standard by quoting the operator verbatim.

(b) **The rewritten amendment §7** materially changes the preconditions the operator accepted on 2026-09-06 (D.5, row 16).

**Discharge:** quote the operator's 2026-10-13 re-confirmation verbatim with its date, as CH-036 did for C-I; and require an operator acceptance of the rewritten §7, in the operator's own words, before the implementation CH merges. Add the sentence the CH is missing while you are there: the paper phase requires `execution.enabled: true` account-wide, authorized by CH-036 and condition 7, and that is the single control the two programs share.

### B18 — Binding documents edited ahead of the panel that is being asked to rule on them, and one senior document left stale.

(a) `docs/project/STORY_MAP.md:534, 541, 542` were edited by **this commit** to encode §17 D3 (25%, module constant, "a `programs.trend.stop_pct` key must fail strict Pydantic"), D2 (never nulled) and D4 (the WARNING demotion) as acceptance criteria — while §17 states these are *"lead rulings, not panel rulings"* and §20 asks the panel to overturn them if they are wrong. The spec now states the answer to three of the five questions on the ballot. This is not as bad as a convening text that states its own verdict (STRATEGY_REVIEW §4), because the Story Map is where a settled decision *belongs* — but the sequence is inverted, and if the panel overturns D2, D3 or D4, three binding criteria are left wrong.

(b) `docs/project/VISION.md:86` — the most senior source-of-truth document — still reads *"a server-side trailing stop of **25–30%**"*. VISION was not touched by this commit. My Q1 answer last round was that shipping a range leaves a dial the operator can turn without a CH; the range now survives in the one document that outranks the Story Map.

**Discharge:** add a line to the S14.2 bullets marking each lead-ruling-derived criterion as provisional on the second panel, to be confirmed or reverted in the merge commit; and amend `docs/project/VISION.md:86` to 25% in the same change set that merges the ruling.

### B19 — Two work items with no story. Critical Rule 6.

(a) **`CAPTRADER_TREND_FAULT` fault-injection scaffolding** (§4.5, `:2730-2733`) — live-tree code, on the all-five perimeter, inert by default (the right pattern), and in **no** story. It is needed for the P4 drills, so it belongs in S14.5 as an acceptance criterion.

(b) **The dashboard repo change** (§3.4, `:2673`; §6, `:2804`) — `dashboard/lib/state.ts` schema plus a component, on a separate deploy, in **no** S14 story. I verified the underlying claim and it is correct and well-found: `get_trades_since` selects an explicit column list (`data/database.py:971-972`) that excludes `program` unless edited, so the first draft's "every row it emits carries its program label" was unbacked. But a cross-repo deploy is scope, and scope needs a story or a strike.

**Discharge:** add both to STORY_MAP §14 (S14.5 and S14.4 respectively) in the same change set, or strike (b) and record that the dashboard shows unlabelled trend fills for now — which §3.4 is already willing to accept for `_build_positions` and `_build_open_orders`.

---

## F. ERRORS OF FACT IN THE CH TEXT

Claims whose source does not say what the CH says it says, or which contradict another part of the CH.

1. **`docs/CHANGE_HYPOTHESIS.md:2812` — *"Nothing in this CH edits a file under `ai/`."*** False against the CH's own §3.1 (`ai/weekly_reflection.py:88`, `:91` scoped, under D1's rename rule) and its own §17 D4 (the per-program WARNING demotion at `ai/post_trade_reflection.py:35-38`). See B11.

2. **§3.3 — *"makes every input in §3.2 moot."*** Contradicted by §3.2's own third row (the account-level `equity_hwm` / drawdown, `core/pipeline.py:226-227`, `strategy/drawdown.py:40`), by §3.3's own closing sentence (*"It does not fix the account-level equity series"*), and by the live fact that NVDA is open throughout the paper phase so the other two inputs are not disjoint either. See D.1.

3. **§6.3 — the >100-character override file characterised as *"a lockout-defeat mechanism, not an attestation."*** `strategy/drawdown.py:255-270` logs a `tinker_lockout_override` system event naming both hashes, emits a WARNING, and calls `save_clean_config(config)`; `:139-150` requires >100 characters of written justification; `docs/project/PERSONAS.md:94-96` documents it as the override. It is the project's designed attestation and it does the one thing the CH says it cannot. See B13.

4. **§17 D8 and §6, the `data/market.py` extraction** — ruled without naming `docs/project/STORY_MAP.md:522`, which states that `fetch_historical_bars` *"is not modified."* The CH cites CH-001 as precedent and does not cite the criterion it crosses. See B14.

5. **`docs/TREND_PROGRAM_AMENDMENT.md:300` (P3's artifact), binding on this CH** — `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')` names two columns that do not exist (`data/database.py:118-123`; verified against the live DB). See B12.

6. **§18 row 5** — names three declined consumers where seven of condition 5's eight (`docs/CHANGE_HYPOTHESIS.md:2084`) are declined. See B15.

7. **§18 row 3 / header §Why / `docs/TREND_PROGRAM_AMENDMENT.md:119` / `docs/CHANGE_HYPOTHESIS.md:2149`** — *"the operator re-confirmed option (ii) on 2026-10-13"* is asserted in four places and evidenced in none; all four were written by this commit in the orchestrator's voice. See B17.

8. **Citation precision, minor, three instances, two of which I flagged last round and which survive the revision.** `data/database.py:409` is cited twice (§2, §3.4) for the predicate `alpaca_stop_order_id IS NULL OR alpaca_stop_order_id = ''`, which is at `:421`; `:409` is the `def`. §5's fenced block is labelled `data/database.py:981`, which is the `def count_completed_cycles` line — the SQL is `:985-986`. `scripts/push_state.py:110` is cited for `_build_recent_fills`, whose `def` is `:105` (`:110` is its `get_trades_since` call). The substance of all three is correct and I verified each; this ledger has twice turned on exact citation, which is the only reason I list them.

9. **Unverifiable from here, flagged not disputed:** the SPY 2026-02-02 SIP bad print (`low = 69.005` vs `close = 695.41`) and the SIP 20-minute end-offset `APIError`. Both require a live data call. The CH says "verified"; a second lens with API access should re-derive at least the bad print, because the ≤25% close-to-close assertion in §6 is designed around it and a wrong example would mis-size the guard.

**Claims I checked and found accurate** (recorded because the point of the exercise is that citations are checkable, and most of these are): `core/pipeline.py:58`, `:104`, `:117`, `:144`, `:223`, `:226-227`, `:262`, `:264-266`, `:283-284`, `:391-396`, `:435`, `:437`, `:438`, `:445`, `:577-601`, `:581-587`, and `_enforce_stop_coverage`'s docstring quoted verbatim; `strategy/risk_manager.py:21-22` with its comment, `:103-108`, `:125`, `:132-136`, `:259`; `execution/position_tracker.py:31`, `:150-153`, `:271`, `:296`, `:504` (unclamped row read), `:580`, `:602`, `:604-606` (no per-row try/except); `execution/broker.py:72` / `:100-102` (`on_submitted`), `:199` (no hook), and the absence of both `place_market_sell` and any cancel function; `core/models.py:177`, `:229` (`signal_id: int`, required); `core/config.py:200-205`; `data/database.py:216`, `:225`, `:286-296` (INNER JOIN), `:600` (INNER JOIN), `:638`, `:953`, `:963`, `:971-972`; `tests/conftest.py:53-61` and `:59` (`executescript(SCHEMA)`, `init_db()` never called); `tests/test_phase_gate.py:200-207`; `strategy/phase_gate.py:148`, `:156`; `research/studies/benchmark_comparison.py:70`; `ai/post_trade_reflection.py:29` (ERROR needs a missing trade_id) and `:34-38` (WARNING); `ai/weekly_reflection.py:88`, `:91`; `ai/reflection.py:32`; `docs/RISK_RESEARCH.md:28` and `:91` quoted exactly; `docs/project/VISION.md:86`; `AGENTS.md` exists on master as `dee8bc9` with the Assumptions heading at `AGENTS.md:178` under §9 — §16's revision note is right and its self-correction is the kind of thing I want recorded; live DB figures (8 trades, 7 completed, NVDA open, `clean_config_hash=6a44f4aa185a93df`, `equity_hwm=120811.24`, advisory active, 19 columns and no `program`); `strategy_config_hash()` = `d9554cb5118753fd` recomputed in the venv; alpaca-py **0.43.4** with `TradingClient.get_order_by_client_id` present and `client_order_id` accepted on both `MarketOrderRequest` and `TrailingStopOrderRequest`; sqlite **3.50.4** in the venv and the `ALTER … NOT NULL DEFAULT 'congress'` backfill behaviour.

---

## G. WHAT WOULD CHANGE MY MIND

**I authorize with conditions. I flip to DECLINE if any of these happens:**

1. **B14 is resolved by editing `docs/project/STORY_MAP.md:522` to permit modifying `fetch_historical_bars`, without the operator's sign-off and without stating what the criterion was protecting.** This is DECLINE trigger (a) in its second form. Changing the spec to ratify a convenient implementation is the inversion this project has recorded eleven times.
2. **B12 is resolved by weakening P3** — replacing the program-tagged query with "zero errors in `logs/captrader.log`" (the formulation condition 16 struck) or with any artifact that rotates, or by deleting the gate. A mandatory gate made easier is a new amendment under the directional rule, not a CH edit. Making the *instrument* exist is the only acceptable direction.
3. **B13 is resolved by building the new attestation path anyway, on the reasoning as written.** A second lockout override, justified by a false description of the first, is a Critical Rule 7 workaround. If the one-shot argument carries, it carries through a PERSONAS amendment the operator signs.
4. **Any of B11's three statements is resolved by making `ai/` program-aware while the CH keeps the sentence saying it is not.** I do not much mind which horn is taken; I mind a document that says both.
5. **My three original triggers, unchanged.** A `programs.trend.ticker` key; any scoping inside `detect_unprotected_positions`, `_enforce_stop_coverage`, the drawdown halt or the Tinker Lockout; or conditions 12, 13, 14 or 16 pushed to "to be specified at implementation."
6. **The title keeps claiming S14.1–S14.6 while S14.4's alert and S14.6's checkable gates remain unbuilt and unnamed** (B9). A CH that claims six stories and implements four and a half is the document the next session will cite as proof the stories are done.

**What would make me authorize unconditionally:** B11–B19 discharged in the text, with B12 priced into the effort ruling, B14 resolved the right way round, and the operator's own words on the record for both halves of B17. None of that is a redesign. The design is right and it is the one I argued for at CH-036; what is left is the discipline that the design's own slogan demands.

**One thing I want recorded in the merged text.** §0's three paragraphs, §7.3's relabelling of a pin as a pin, §9's "the CH cited a criticism as an endorsement," §13's withdrawal of the cost case for the reversal it recommended, and §20's "a second 5/0 would be worth no more than the first" are the most valuable content in this ledger. They should survive into the merged CH unedited. The revision's failures are all of the same kind — a ruling that crossed a document nobody re-read — and the revision itself is the strongest available argument that re-deriving beats citing. It found three of its own that way. It missed four, and four is what a second panel is for.

---

# 🏗️ Architect lens — CH-038 revision (`docs/ch-038-revision`, `8c2620f`), second panel

---

## A. VERDICT

**AUTHORIZE WITH CONDITIONS.**

My nine prior conditions are discharged — all nine, in the CH text, with tests named. The bar I pre-committed to was met in letter, and I want that recorded before the conditions, because the lenses that wrote the conditions are the lenses being asked whether they were met and it would be cheap for me to move the goalposts.

I am not moving to plain AUTHORIZE, and the honest reason is narrow: **every new condition below is about something that did not exist when I wrote the bar.** Eight of the ten concern either (a) documents the change set rewrote outside the CH — `docs/TREND_PROGRAM_AMENDMENT.md` §7 and `docs/project/STORY_MAP.md` — or (b) the five lead rulings in §17, which are new in this revision. Two are internal contradictions in the revision's own text that make a ruling unimplementable as written. None is a re-litigation of B1–B9, and none fires a DECLINE trigger.

The design is right. The branch choice is right. The layering is now right in a way it was not on 2026-09-22. What is not right is that the revision asserts three structural properties — *"disjoint in time"*, *"`ai/` must not learn that `programs` exists"*, *"governed by git and the all-five perimeter"* — each of which I checked against the source and each of which is false or unsupported as stated.

---

## B. MY NINE PRIOR BLOCKING CONDITIONS

### B1 — `TradeRecord` cannot represent a trend row

> *Required: `signal_id: int | None` on `TradeRecord` (or an explicit trend-shaped record type), with a test that `process_closed_positions` processes a congressional stop fill **and** a trend stop fill in the same list and closes both. `core/models.py` appears nowhere in §6's "new code required" table.*

**DISCHARGED, and strengthened past what I asked.** Verified at source: `core/models.py:229` is `signal_id: int` (required). `execution/position_tracker.py:602` runs `update_trade_close` **before** `TradeRecord(...)` is constructed at `:604-606`, inside the loop, with no per-row `try/except`; the only guard is Step 6's `except` at `core/pipeline.py:581-587`. Every claim in §6.1 is exact.

§6 now lists `core/models.py` in the new-code table (`TradeRecord.signal_id` relaxed to `int | None` **plus a per-row `try/except`**); §7.6 names the test ("a congressional stop fill **and** a trend stop fill in the same batch both close"); and §6.1 adopts my DECLINE trigger verbatim as the CH's own prohibition. The per-row `try/except` is an addition I did not ask for and it is correct — relaxing the model alone leaves the batch abandonable on the next unanticipated field.

### B2 — the three risk inputs are broker-derived; no `program` column reaches them

> *Required: either ticker→program attribution at the position level (which §8 declares dead), or — my preferred, far simpler answer — **a Pydantic model-validator in `core/config.py` that rejects a config where `programs.congress.enabled` and `programs.trend.enabled` are both true**. … Either way the CH must stop claiming DB scoping fixes heat.*

**DISCHARGED in the text; the claim is withdrawn; the validator is adopted. The justification attached to it is overstated — see B12 and §D.1.**

Verified: `calculate_open_position_risks` iterates `positions` at `strategy/risk_manager.py:125`; the fall-through to `default_stop_pct` is at `:131`; the *"The DB has lost track of a position the broker holds"* warning is at `:132-136`; the fail-open sentence in the docstring is at `:103-108`. §3.3 reproduces all of this correctly and states flatly that *"The first draft's claim that scoping this row fixes 'trend risk enters portfolio heat' is therefore **false, and acting on it would make the system worse.**"* That is the withdrawal I asked for. The two consumers neither map saw are in §3.2 with correct lines (`core/pipeline.py:438`, `:445`).

### B3 — the trend step must split in two

> *Trend EXIT — immediately after `_enforce_stop_coverage`, in the same always-runs tier as Steps 6–7, ungated by `trading_halted`… Trend ENTRY — same point, gated… It must not live inside Step 5's `elif not trading_halted:` block… Neither before `_enforce_stop_coverage`.*

**DISCHARGED, exactly as specified, with a gate table I did not ask for and should have.** §6.2 places both immediately after `core/pipeline.py:283-284`, names all three exclusions in my words, and adds the gate-by-gate table CH-036 condition 4 required.

I verified the mechanism rather than the prose. `trading_halted = True` at `core/pipeline.py:223`; cleared only on a successful equity fetch **and** drawdown check; `except` at `:264-266` leaves it `True`. `if _enforce_stop_coverage(...): trading_halted = True` at `:283-284`. Steps 1–5 are each individually guarded by `if not trading_halted:`. **A block inserted at `:285` that does not test `trading_halted` genuinely runs while halted.** The ungating is real, not asserted.

### B4 — CH-036 condition 6 demoted to an open question

> *It must land in CH-038's text, with its bite test, before any code.*

**DISCHARGED in substance; the arithmetic attached to it is wrong — see B18.** §6 now carries a `strategy/phase_gate.py` row (per-program `validate_execution_authorization(program)`, condition 17's replacement repo-root-resolved and unconditional), §10 Q4 withdraws the question, §18 condition 6 dispositions it, §7.6 names the bite test. Verified: `strategy/phase_gate.py:156` takes no argument today; `EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")` at `:148` is CWD-relative as the CH says; `docs/project/VISION.md:86` carries *"Each program has its own switch…; enabling one cannot enable the other."*

### B5 — idempotency not achievable with the current API; bite test 4 cannot pass

> *A deterministic `client_order_id` per `(program, month, leg)` written to the row before submit, resolved on restart with `TradingClient.get_order_by_client_id`… CH-036 condition 11 required a decision row **UNIQUE on the month key**. §4 replaces it with prose and no mechanism.*

**DISCHARGED, and §4.3 adds something I missed.** §4.1 restores `UNIQUE(month_key)`; §4.2 the deterministic id; §4.4 states the stop-leg window and verifies it is live every cycle (`retry_missing_stops` at `core/pipeline.py:104`, `detect_unprotected_positions` at `:117` — both verified, both inside the same function); §4.5 splits the one drill into two. §4.3's requirement that the not-found branch catch `APIError` **narrowly on 404** and re-raise everything else is the correct instinct and I did not state it.

The residue is a schema gap, not a mechanism gap — see B15.

### B6 — the exit sequence is backwards and the cancel primitive does not exist

> *The order must be **cancel → confirm cancelled → sell**… `execution/broker.py` needs **two** new functions, both on the all-five perimeter.*

**DISCHARGED in the text, with live measurement behind it.** §2's six steps are cancel → poll-to-terminal → assert `qty_available` → sell → poll → write close record, backed by `qty_available=0` measured on the paper account. §6 lists both primitives and states the destructive-call novelty. Verified: `execution/broker.py` has `place_market_buy` (`:67`), `place_trailing_stop` (`:199`), `execute_trade` (`:237`) and **no sell and no cancel**; the only cancel in the repo is `execution/position_tracker.py:271`, gated at `:261-268` behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS`.

Four gaps remain inside the discharged sequence — B14.

### B7 — the bar fetch: extract, do not duplicate

> *One private `_fetch_daily_bars(symbol, *, start, end, feed, adjustment)` that **raises**; `fetch_historical_bars` becomes a thin wrapper keeping its try/except and its current kwargs **byte-identical**, proven by a characterization test…*

**DISCHARGED in the CH, word for word, including the CH-001 precedent argument — and flatly contradicted by `docs/project/STORY_MAP.md` S14.1, which the same commit did not update. See B11.**

### B8 — no CH-036 condition-coverage table; condition 16 undischarged

> *Unaddressed anywhere in the text: 6, 7, 9 (partially), 10, 11, 12, 13, 14, 16, 17, 18, 19. Condition 8 is narrowed… **Condition 16 specifically is still undischarged, and I checked the document rather than the claim.***

**DISCHARGED. Twenty rows in §18; only condition 18 deferred, with its own terms as the reason.** Condition 8 is un-narrowed (`programs` **and** `execution`), and §6.3 goes further than the condition by discovering that the bless path **cannot currently execute** — which I verified against the live state rather than the claim: `clean_config_hash = 6a44f4aa185a93df`, `strategy_config_hash() = d9554cb5118753fd`, `equity_hwm = 120811.24`, `tinker_lockout_advisory_active = 1`, and `strategy/drawdown.py:233-245` shows `save_clean_config` is not reached on the locked branch. That is a real discovery and it is the right kind.

Condition 16 is discharged **in `docs/TREND_PROGRAM_AMENDMENT.md` §7**, rewritten in this commit with P2 mandatory, P3 given a durable artifact, L1 struck and replaced by L1′, a termination clause (§7a) and a non-performance stop criterion (§7b). I checked the document, not the claim. The rewrite is good work — and its P3 artifact is unexecutable. B13.

### B9 — scoping enforced by signature, not convention

> *`count_completed_cycles(program: str)` and `create_trade(..., program: str)` with **no default value**, and renamed scoped accessors (`count_congress_trades_this_week`) rather than an optional `program='congress'` kwarg.*

**DISCHARGED, and §5's third correction is the sharpest paragraph in the revision.** *"'Before a single trend order is ever placed' is a policy where D3 requires a mechanism. 'Condition 6 said the bar caches were backed up' (CH-035) is the same sentence shape, and it was false for months."* Both halves land: no-default signatures **and** a git-ancestry check on the scoping commit. §17 D1 adds the renaming rule with my defect-class-#1 reasoning intact.

**Score: 9 of 9 discharged in the text. None restated in words that do not bind. None deferred. None ignored.**

---

## C. MY THREE DECLINE TRIGGERS AND MY AUTHORIZE CONDITION

### AUTHORIZE condition

> *I would move to plain AUTHORIZE if B1–B7 are written into the CH text with their tests named, B8's coverage table is restored with conditions 6 and 16 discharged rather than deferred, and the config-level mutual exclusion in B2 is adopted.*

**The bar is met.** B1–B7 are in the text with tests named in §7.6; B8's table is in §18 with 6 and 16 discharged, not deferred; the mutual exclusion is adopted in §3.3 and §6.

I am withholding plain AUTHORIZE anyway, and I will not pretend that is costless. My reasoning: the bar was a bar on *the CH discharging my nine*, and the change set did more than that — it rewrote two binding documents and issued five lead rulings. B10–B19 are drawn entirely from those additions and from two internal contradictions they created. Had the commit been confined to CH-038's nine discharges, I would be at AUTHORIZE. A reader who thinks that is a distinction without a difference should discount this position accordingly; I would rather be visibly inconsistent than quietly let a ruling ship that cannot be implemented without violating the CH's own constraint (B10).

### Trigger 1 — "if B2 cannot be closed without building position-level attribution"

**Does not fire.** B2 is closed by a five-line config validator and no attribution machinery anywhere.

It came closer than I expected. The validator closes B2 only in the steady state; the transition re-opens all three inputs (§D.1, B12). My proposed fix — a flat-position precondition in `strategy/phase_gate.py` reading the `program` column that already exists — is still not position-level attribution, so the trigger stays unfired. **But it fires if the panel or the operator closes B12 by attributing broker positions to programs.** That is the one answer I will not accept, and I am restating the trigger in those terms for the second round.

### Trigger 2 — "if the cancel-then-sell round trip cannot be demonstrated on paper without a window in which `detect_unprotected_positions` fires"

**Does not fire on the text, and I verified why rather than taking the CH's word.** `detect_unprotected_positions` runs at `core/pipeline.py:117`; Step 0.6 lands at `~:285`. The whole cancel→poll→sell→poll sequence is synchronous inside Step 0.6, so in the happy path the detector never runs while the position is uncovered: it already ran, earlier in the same cycle, when the stop was still live; next cycle there is no position.

**The trigger remains live and conditional, on the one branch §2 does not state: a sell whose fill poll times out.** `place_market_buy` already has that shape — `_wait_for_fill` at `execution/broker.py:130` returns `timed_out=True` and marks UNCONFIRMED (`:190-191`). If `place_market_sell` mirrors it, the cycle ends with the stop cancelled, the shares held and nothing protecting them, and the **next** cycle's `:117` detector fires on the ordinary monthly exit. §2's "cancel succeeds, sell fails" branch describes the state and calls it "correct and loud", but a timeout on an order that will fill is the common case, not a failure. **I pre-commit: if the CH-036 condition 10/19 paper round-trip shows a naked state surviving a cycle boundary, I move to DECLINE on the implementation CH's record.** B14(c) and B14(d) are what would prevent it.

### Trigger 3 — "if B1 is closed by scoping `process_closed_positions` to congress"

**Does not fire.** §6.1 names it as the CH's own prohibition and attributes it correctly to two lenses.

---

## D. THE FIVE QUESTIONS §20 PUTS TO THE PANEL

### D.1 — The mutual-exclusion validator. It was mine. Does it still hold?

**It holds, and the CH over-claims for it in a way that matters.**

**On the three inputs.** Taking them one at a time against the code rather than the claim:

- `core/pipeline.py:438` `current_positions = len(positions)` and `:445` `calculate_ticker_exposure(positions)` are both **inside the congressional execution block** (the imports at `:424-428`, `sync_positions_from_alpaca` at `:435`). They feed `check_max_positions` (`strategy/risk_manager.py:259`) and the per-ticker cap, and both are consulted only when a congressional entry is being evaluated. If no congressional entry can be evaluated, they are genuinely moot. **Dissolved — conditionally. See B18: nothing in §6 gates the congressional Step-5 block on `programs.congress.enabled`.**
- `core/pipeline.py:226-227` → `check_drawdown_level` and the shared `equity_hwm` (`strategy/drawdown.py:46,51`) is **not** dissolved and the CH says so. It is *de-fanged*: with congress off, `trading_halted` gates only Step 5.5 and Steps 1–5 that do nothing. A $5,000 fixed allocation on a $120,811 high-water mark cannot itself produce a 20% account drawdown. What survives is pure measurement contamination of the equity series, which §5.1's baseline freeze addresses and which the CH states honestly: *"It does not fix the account-level equity series."*

So the validator converts three cross-program risk-input contaminations into zero, zero and one measurement contamination. That is a real reduction and it costs five lines. **The trade is right.**

**On whether it only moves the problem — yes, in one respect the CH does not name, and this is my answer to the second half of the question.**

§3.3 says the validator *"makes the two populations **disjoint in time**, which makes every input in §3.2 moot without one line of attribution machinery."*

§6.2's gate table says Step 0.6 (the trend exit) is **not gated by `programs.trend.enabled`**.

Those two sentences cannot both be true. The design explicitly contemplates the trend program's exit path running while its own switch is off — which is correct, and which is the only reason the amendment's §7a switch-off conditions are safe at all. But it means the programs are disjoint in **entry authorization**, not in **position lifetime**, and all three of §3.2's inputs are fed by position lifetime. The honest statement is: *the validator reduces §3.2 from a permanent condition to a transition condition.*

**What happens at the transition — concretely, which is what you asked.** Set `programs.trend.enabled: false` and `programs.congress.enabled: true` with the trend SPY position still open. The config loads: the XOR passes. The congressional pipeline resumes. `sync_positions_from_alpaca` still returns SPY. Then:

- `current_positions = len(positions)` counts SPY → one of the max-5 slots is consumed by a position whose program is switched off.
- `calculate_ticker_exposure(positions)` counts SPY against a congressional SPY buy.
- `calculate_open_position_risks` finds no matching leg in the `program='congress'`-scoped `open_trades`, falls through to `stop_pct = default_stop_pct = 15.0` (`strategy/risk_manager.py:131`), **charges SPY to portfolio heat at 15% when its true stop is 25% — the fail-open direction the docstring at `:103-108` names** — and logs *"The DB has lost track of a position the broker holds"* every cycle forever (`:132-136`). **This is precisely the failure §3.3 says scoping would cause, arriving through the transition instead of through the query.**

The amendment makes this worse by presenting the transition as safe: §7a switch-off condition 5 reads *"The congressional program is re-opened — the mutual-exclusion validator (CH-038 §3.3) makes this mechanical, not a judgement."* It is mechanical and it is not safe.

**The fix, and it must not be position-level attribution.** The precondition is "no open position belonging to the other program", and the `program` column this CH adds already answers it. It does **not** belong in `core/config.py` — a model-validator that reads `data/database.py` at config load inverts the dependency and makes config loading fail on a DB error. It belongs in `strategy/phase_gate.py`, which already imports `data.database` (`:16`) and exists for exactly this class of governance precondition: `validate_execution_authorization('congress')` returns non-empty while an open `program='trend'` row exists, and vice versa. Five more lines, in the module that already does this, with a bite test. **B12.**

### D.2 — §17 D2: does the "permanent halt trap" dissolve?

**Yes, the trap I described dissolves, and I verified the mechanism rather than the argument. But D2 creates a different defect in its place, and the CH reclassifies it instead of handling it.**

The trap was explicitly conditional in my B6: *"which, **under §6's placement**, suppresses the trend step and the program can never retry its own exit."* §6.2 removed that placement. Step 0.6 sits at `~:285`, after `core/pipeline.py:283-284`, outside every `if not trading_halted:`. A halt no longer suppresses the exit. The CH is right, and the ruling for the Developer over the Trading Expert is right for the reason given: `retry_missing_stops` at `:104` and `detect_unprotected_positions` at `:117` are in the same function in the same cycle, so NULLing the stop id does not wait for a crash — it gets a fresh stop placed immediately, on a position mid-exit, and the two paths fight monthly. Steering a guard by mutating a shared column is also the Reviewer's carried test, and I agree with the CH that it fails it.

**What D2 buys and what it costs.** Under the non-nulling rule, in the "cancel succeeds, sell fails" branch, the system has deliberately disabled its own re-protection path for a genuinely naked position. §2 says *"The halt is not a trap; it is the guard working."* The halt is the guard **detecting**; it is not the guard **protecting**. Nothing protects that position while the sell retries. The old behaviour at least restored a stop. The ruling trades protection for non-interference and does not say so.

That is acceptable **only** with a stated branch: if the sell order reaches a terminal unfilled state and shares are still held, re-place the protective stop at `TREND_STOP_PCT` before the cycle ends, and only then retry the exit next cycle. That is not NULLing the column and it does not fight `retry_missing_stops` — it is the exit path doing its own re-protection, synchronously, inside Step 0.6. **B14(d).**

### D.3 — §17 D3: the stop width as a module constant, outside the hash. Is the substitute acceptable?

**The substitute is acceptable on two of the three things I was protecting and the third does not exist yet. Conditionally yes, with B17.**

My requirement was *"one named constant, sourced from `programs.trend.stop_pct`, consumed both at entry and by `_place_recovery_stop`'s row read, and inside `strategy_config_json()`."* Three properties were behind it:

1. **One source of truth.** Satisfied — one `TREND_STOP_PCT`.
2. **Consumed at entry and by the recovery path.** Satisfied, and by a better mechanism than mine. The constant is persisted onto the row as `trailing_stop_pct = 25.0`, and `_place_recovery_stop` reads `trade["trailing_stop_pct"]` unclamped (verified: `execution/position_tracker.py:503`, straight into `place_trailing_stop`), so the recovery path restores 25% with zero program knowledge. §3.4 makes this the argument *for* leaving `get_trades_missing_stops` unscoped, which is correct and is option (ii)'s thesis in one call path.
3. **Inside the lockout hash.** Not satisfied, and the CH says so plainly: *"A module constant is governed by git and the all-five perimeter, not by the lockout hash."*

I accept losing (3) — but **the control offered in its place does not exist.** CLAUDE.md defines the all-five perimeter **by file name**: *"Anything touching `strategy/risk_manager.py`, `execution/broker.py`, or `ai/claude_engine.py` requires **all five** to weigh in."* `strategy/trend.py` is a new module and is on no such list. The precedent the ruling leans on — `MIN/MAX_TRAILING_STOP_PCT` at `strategy/risk_manager.py:21-22`, whose comment I verified says *"a specification bound, not an operator dial"* — works **because that file is on the perimeter.** The precedent does not transfer unaided.

So: the ruling is right on mechanism and I do not overturn it. Upholding one lens's DECLINE trigger against three lenses' *preference* is the correct arithmetic, since none of the three carried a trigger. But the CH must create the control it claims. **B17.**

### D.4 — §17 D8: extract `_fetch_daily_bars` with a characterization test

**Adopted verbatim, including the error-policy split and the CH-001 precedent. I have no further condition on the ruling itself.** Verified against source: `fetch_historical_bars` at `data/market.py:44` differs only in `feed=DataFeed.IEX` (`:61`), `end = datetime.now(timezone.utc)` (`:52`), `start = end - days*1.5` (`:53`), no `adjustment` kwarg, and the blanket `except` returning `None` at `:88-89`.

The ruling is contradicted by the Story Map and that is B11, not a defect in D8.

### D.5 — §6's module shape: is the boundary in the right place?

**Yes, with one silent new dependency edge and one contradiction.**

What is right, checked against the tree rather than asserted:

- `strategy/trend.py` **pure, no I/O**. Correct and consistent: `strategy/` modules import `data.*` but nothing in `strategy/` imports `execution/`.
- Sequencing and DB writes in `execution/`, **not** in `strategy/` and **not** in `position_tracker.py`. Correct on both exclusions; `position_tracker.py` is reconciliation and the trend sequencer is not.
- Two ~8-line calls in `core/pipeline.py`. Right shape for a 631-line module with a 120-line Step 5 — **but the count is wrong, B18.**
- `ai/` untouched. **Right principle, contradicted by the CH's own §17 D4 — B10.**

**The silent edge.** §6 puts `SPY` and `TREND_STOP_PCT` in `strategy/trend.py` and the order sequencer in `execution/`. The sequencer must place the stop at `TREND_STOP_PCT`, so `execution/` imports from `strategy/`. **No `execution → strategy` import edge exists anywhere in this repo today** — I checked every file under `execution/`; they import only `core`, `data` and `execution`. Adding one for a float is a layer collapse bought cheaply. **B16.**

---

## E. NEW BLOCKING CONDITIONS (B10 onward)

**B10 — §17 D4 cannot be implemented without violating §6, and the amendment's own P3 rewrite makes it unnecessary. Strike the demotion.**
§6: *"**`ai/` must not learn that `programs` exists.** Nothing in this CH edits a file under `ai/`."*
§17 D4: *"**demote the per-close WARNING to debug for program rows**."*
That WARNING exists in exactly one place — `ai/post_trade_reflection.py:34-38`, which §16 cites itself. "For program rows" is a program-shaped condition inside `ai/`. The only alternative, call-site suppression at `core/pipeline.py:594-595`, is what D4 explicitly rejects. The ruling is unimplementable as written.
It is also unnecessary. D4's stated justification is that amendment §7's P3 (*"zero errors attributed to the program"*) *"would be tripped by a WARNING on every stop fire."* **The same change set rewrote P3's artifact to a `system_events` query.** `logger.warning` writes to `logs/captrader.log`; it writes nothing to `system_events`. The demotion protects a gate that no longer reads the thing being demoted.
Required: strike the demotion. Keep the `TradeRecord` fix, keep the pin on the INNER-join no-op, keep the S14.2 acceptance criterion. `ai/` stays untouched and §6's sentence becomes true.

**B11 — `docs/project/STORY_MAP.md` S14.1 still mandates the parallel bar fetch that §17 D8 overturns. The Story Map is the spec.**
S14.1: *"Lookback ≥ 400 calendar days, fetched by a **new trend-only function**; `data/market.py::fetch_historical_bars` is **not modified**, being the congressional technical path's only bar source."*
That is the exact premise D8 rules against, with CH-001's own reasoning. The commit updated S14.2 (7 lines) and left S14.1. CLAUDE.md Critical Rule 6 says the Story Map is the spec and the source-of-truth note says *"If a decision contradicts these documents, the documents win."* As the tree stands, an implementer following the spec writes the second body.
Required: S14.1 amended in the same change set to the extract-and-wrap shape, with the characterization test named as an acceptance criterion.

**B12 — "disjoint in time" is false against the CH's own gate table; the transition is unguarded.**
Reasoning in §D.1. Required: (a) §3.3's claim restated as *disjoint in entry authorization, not in position lifetime*, and §3.2's inputs described as a transition condition rather than moot; (b) a flat-position precondition in `strategy/phase_gate.py::validate_execution_authorization(program)` — non-empty for `'congress'` while any open `program='trend'` row exists, and the converse — with a bite test; (c) amendment §7a switch-off condition 5 corrected, since it currently presents the dangerous transition as mechanical; (d) **not** position-level attribution of broker positions, which fires my first DECLINE trigger.

**B13 — amendment §7 P3's durable artifact is a query against columns that do not exist.**
P3, as rewritten in this commit under condition 16: *"a **program-tagged query**, not a log file: `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')` returns empty across the window."*
Verified on both the schema and the live database: `system_events` is `(id, event_type, details, created_at)` — **no `program`, no `severity`.** `log_system_event(event_type, details)` (`data/database.py:237`) has no program parameter and no severity parameter. The query raises `OperationalError`. S14.6 compounds it by requiring the error count to be checkable in `strategy/phase_gate.py`.
CH-038 §6's new-code table adds `program` to `trades` and creates `trend_decisions`. It adds nothing to `system_events`. **Condition 16's discharge created an undischarged schema obligation and parked it in a different document from the one that enumerates the schema work.** This is the same shape as the defect the CH's own §5 names: *"Condition 6 said the bar caches were backed up"* — a claim in a binding document standing in for a mechanism.
Required: either `system_events` gains `program` and `severity` with `log_system_event` taking them (listed in §6, with the migration under §6.4's procedure and its own `init_db()` test), or P3's artifact is re-specified against something that exists. I prefer the second — adding two columns to the system's shared event log so one program can pass a gate is a shared-representation change with a blast radius out of proportion to the gate.

**B14 — the two new broker primitives. Four requirements, all on the all-five perimeter.**
(a) **Name collision and a second cancel path.** `execution/position_tracker.py:271` already calls `client.cancel_order_by_id(order_id)` directly on the SDK client, behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS` (`:261-268`). CH-038 adds `execution/broker.py::cancel_order_by_id` — same name, different layer, **opposite destructive-default posture**. Two bodies for one broker operation is the argument I used to win D8 for the bar fetch, and the CH applies it to `data/market.py` and not here. Required: `position_tracker` refactored onto the new broker primitive, its env gate retained **at the call site** and not inside the primitive, with a test that the reconciler path is still gated.
(b) **The un-gated destructive call is correct and must be scoped.** I accept the trend exit being un-gated — a gate on the program's only exit is the second clause of my own rule violated. But `place_market_sell` must sell the program's own recorded quantity, never `close_position`, and must **refuse** a quantity exceeding the trend row's recorded `quantity`. §2 step 4 asserts `position.qty_available >= qty` and never says where `qty` comes from; under B12's transition that distinction stops being academic.
(c) **The sell-timeout branch is missing.** See trigger 2. `place_market_sell` must, on timeout, leave the order live and durably record its id — the `on_submitted` pattern at `execution/broker.py:72,100-102`, which `place_market_buy` has for exactly this reason (the IBP incident, named in its docstring) — and Step 0.6 must resolve a live sell by `client_order_id` on the next cycle rather than submitting a second one.
(d) **No re-protect branch.** See §D.2. Terminal-unfilled sell with shares still held → re-place the stop at `TREND_STOP_PCT` before the cycle ends.

**B15 — `trend_decisions` has a `UNIQUE` constraint and no schema, and two parts of the CH want opposite things from the same row.**
§4.1: *"The INSERT **is** the claim that this month has been acted on."*
§2 / CH-036 condition 14: the sell *"retries every cycle until flat and escalates."*
A row written at step 1 and a sell that fails at step 5 leave a month that is simultaneously claimed and unacted. On the next cycle, Step 0.6 must conclude "OUT, shares held, retry" from a row whose existence §4.1 defines as "already acted on", and must not attempt a second INSERT. Every mechanism in §4 and the whole escalate-until-flat guarantee rest on a state machine the CH never writes down.
Required: the `trend_decisions` column list and its state machine in §6 — at minimum `month_key`, state, the per-leg `client_order_id`s, submission and fill timestamps, and the terminal condition — plus the explicit statement that `UNIQUE(month_key)` is a claim on *evaluation*, not on *completion*.

**B16 — a new `execution → strategy` import edge, created silently.**
No file under `execution/` imports `strategy/` today. §6 puts `TREND_STOP_PCT` in `strategy/trend.py` and the order sequencer in `execution/`.
Required: choose and state. Either `core/pipeline.py` (the composer, which already imports both) threads the width into the sequencer as an argument — the shape `place_trailing_stop(trail_percent=...)` already uses — or `TREND_STOP_PCT` lives in the `execution/` trend module and `strategy/trend.py` keeps only `SPY`, which is rule input where the stop is not. Either is acceptable; the edge is not.

**B17 — D3's substitute control does not exist.**
CLAUDE.md names the all-five perimeter by file: `strategy/risk_manager.py`, `execution/broker.py`, `ai/claude_engine.py`. `strategy/trend.py` is on no list, so nothing today makes a one-character edit to `TREND_STOP_PCT` require five lenses, and *"governed by git and the all-five perimeter"* is an assertion with no mechanism behind it — in a CH whose §5 is about exactly that failure mode.
Required: the module holding `TREND_STOP_PCT` named on the all-five perimeter in CLAUDE.md in the same change set, **and** a test pinning `TREND_STOP_PCT == 25.0` so a change to the width is also a change to a test. With both, I accept D3's mechanism without reservation.

**B18 — §6 undercounts the pipeline edits, and §18's control arithmetic is wrong.**
(a) §6's `core/pipeline.py` row says *"**two** ~8-line calls."* Two more edits are forced and appear nowhere: `core/pipeline.py:394`'s `validate_execution_authorization()` must become `validate_execution_authorization('congress')` (forced by the required-positional rule, which otherwise makes it a `TypeError`), and S14.3's acceptance criterion *"The congressional entry path is skipped before Step 5 when its switch is off, regardless of `execution.enabled`"* has no home in the table. Without that second one, the trend-on/congress-off state relies entirely on the marker's attestation line, because nothing reads `programs.congress.enabled` at runtime.
(b) §18 condition 6 says *"the design keeps two and adds the mutual-exclusion validator as a third."* The validator is not a control on the congress path when trend is off — it is satisfied by `programs.congress.enabled: true, programs.trend.enabled: false`. After this CH flips `execution.enabled` to true, the obstacles between the tree and a congressional order are the marker's missing congress attestation line and `programs.congress.enabled: false` — **two, not three.** That still meets condition 6's *"no fewer than today's two"*, with zero margin. S14.3 counts three by including `execution.enabled`, which this CH spends. Required: the text says two, and says that the margin is zero.

**B19 — §17 has no D5 and no D6; two cross-references point at nothing.**
§1: *"The first draft violated it — §6 gated the trend exit on `trading_halted`… **See §17 D5.**"*
§3.3: *"The fix adopted is at the config layer, not the query layer (**§17 D6**)."*
§17 contains D1, D2, D3, D4, D8 and nothing else. The commit message lists *"D6 config-level mutual exclusion"* as a ruling, so it was written and lost. A reader sent to §17 D6 for the rationale of the single most structurally significant change in the revision — the one §20 asks the panel about first — finds no section. Cheapest condition here and the most embarrassing to ship.
Also in this bucket: §18 condition 17 says the replacement lands *"in the same commit as the marker."* `tests/test_phase_gate.py:207` is `assert phase_gate.validate_execution_authorization() != []`, a zero-argument call. Under the required-positional rule it becomes a `TypeError` at the **signature** commit, which precedes the marker commit. The replacement must land in the signature commit.

---

## F. ERRORS OF FACT

I re-derived every `file:line` in the CH. **The revision's factual accuracy is markedly better than the first draft's — the great majority are exact,** including every load-bearing one in §3.2, §3.3, §4.4, §6.1, §6.2, §6.3, §6.4 and §7.1. I confirmed §6.4's live verification numbers against the database directly: `SELECT COUNT(*) FROM trades` = **8**, `count_completed_cycles()` = **7**, NVDA the only non-closed row (`stop_placed`, stop id present). I confirmed §6.3's four measured values exactly. I confirmed `strategy_config_hash()` = `d9554cb5118753fd` and `execution.enabled` = `False` by loading the config. The correction of the panel file's `:279` → `:283` is right.

What does not hold:

| Where | Claim | Actual |
|---|---|---|
| §3.1, removed-rows list | *"**`core/pipeline.py:440`** `calculate_open_position_risks`"* | `core/pipeline.py:**439**`. I flagged this as non-blocking observation 3 last round; it was inherited from the survey and was not corrected. |
| §1, §3.3 | *"See §17 **D5**"*, *"(§17 **D6**)"* | Neither section exists. B19. |
| §6, §17 D4 | *"Nothing in this CH edits a file under `ai/`"* vs *"demote the per-close WARNING… for program rows"* | The WARNING is `ai/post_trade_reflection.py:34-38`. Mutually exclusive. B10. |
| §3.3 | *"makes the two populations **disjoint in time**, which makes every input in §3.2 moot"* | False against §6.2's own gate table: the exit is not gated by `programs.trend.enabled`. B12. |
| §18, condition 6 | *"the design keeps two and adds the mutual-exclusion validator as a third"* | Two after this CH. B18(b). |
| §17 D3 | *"governed by git and the all-five perimeter"* | `strategy/trend.py` is not on the perimeter CLAUDE.md defines by filename. B17. |
| Amendment §7 P3 | `SELECT * FROM system_events WHERE program='trend' AND severity IN (...)` | `system_events` is `(id, event_type, details, created_at)` on both schema and live DB. B13. |
| §5 | Code block labelled `data/database.py:981` showing the `SELECT` | `:981` is `def count_completed_cycles`; the SELECT is at `:985-986`. Cosmetic. |
| §6.4 | *"`_ensure_column_exists` (`data/database.py:216`) called from `init_db()` (`:225`)"* | `init_db` is defined at `:225`; the call is at `:231`. Reads correctly; noted for completeness. |

Three claims I expected to be loose and verified as exact, because they carry weight: *"the ADD COLUMN path is exercised by exactly one test in the repo"* — confirmed, only `tests/test_politician_seeding.py` calls `init_db()`; `tests/conftest.py:59` is `conn.executescript(SCHEMA)` with no `init_db()`, so §6.4's warning that all tests stay green while every live scoped query raises is correct. And `detect_orphan_stops`' refusal to classify at `execution/position_tracker.py:245-251` is verbatim what §4.4 says it is.

---

## G. WHAT WOULD CHANGE MY MIND

> *I move to plain AUTHORIZE when B10, B11, B12, B13 and B14 are written into the text — not as intentions but as the mechanisms B1–B9 were given — and B15 through B19 are corrected. B10 and B11 are the two that must move: as the tree stands, one lead ruling cannot be implemented without breaking the CH's own stated constraint, and another is forbidden by the Story Map, which CLAUDE.md says wins. Those are not disagreements with the design; they are the design being unexecutable in two places. B12 is the one that matters most for the shape: the validator is mine and I still think it is the right trade, but the CH must stop saying it dissolves §3.2 and start saying it moves §3.2 to the transition, where it needs a named control in `strategy/phase_gate.py` and nowhere else.*
>
> *I move to DECLINE if any of these turns out to be true. First, unchanged from last round and now restated against the transition: if B12 is closed by attributing broker positions to programs, because then option (ii) has not removed the attribution machinery that killed option (i), it has only deferred it to the first time the operator flips a switch. Second, also unchanged and now conditional on evidence rather than text: if the paper round-trip required by CH-036 conditions 10 and 19 shows a naked state surviving a cycle boundary on the ordinary monthly exit — I will not authorize a program whose normal operation produces the alert that eighteen days of IBP taught this project to treat as an emergency, and the sell-fill timeout is the branch where I expect it. Third, unchanged: if B1 is closed by scoping `process_closed_positions` to congress. And one new: if B10 is resolved by editing `ai/post_trade_reflection.py` to branch on program rather than by striking the demotion, because that would put a program-shaped condition inside the one layer this CH's own module rule says must never learn that programs exist — the identical defect class to a program-shaped condition inside a detector, which is the whole reason option (i) was abandoned.*
>
> *What would not change my mind: a second 5/0. §11 and §20 are right that the count is worthless here. I authorized the branch last round and I authorize it now; the conditions are the position.*

---

### One closing note, as last round

My third clause — *"and no program's normal operation may set a state that suspends another program's exit"* — is adopted into the governing rule at §1 and is satisfied by §6.2. I verified that at `core/pipeline.py:283-290` rather than taking it.

The rule now needs testing in the other direction, which §6.2 does not cover. The clause as I wrote it guards against one program suspending another's exit. The transition in B12 is a program's normal operation **stranding its own position in a state where no program owns it**: trend switched off, SPY still held, the trend exit ungated and therefore still running, the congressional risk engine charging SPY to heat at the wrong stop width and logging a lost-position warning every cycle forever. Neither half of the rule catches that, because the position is not unprotected and nobody's exit is suspended — the position is simply orphaned between two programs while both believe the other owns it.

If the rule needs a fourth clause, it is: *a program may not be switched off while it holds a position.* That is B12's precondition stated as a principle, and it is the cheapest sentence in this position to implement.

---

# 📈 Trading Expert lens — CH-038 revision (`docs/ch-038-revision`, `8c2620f`), 2026-10-16

*Second panel. Written without sight of the other four lenses. Every `file:line` below was checked against the working tree at `8c2620f`; every number I quote as mine was re-derived in this session from a source outside Alpaca, and I say where I could not.*

---

## A. VERDICT

**AUTHORIZE WITH CONDITIONS.**

None of my four DECLINE triggers fired. The revision is a large, honest improvement: the exit sequence is now executable, the `trading_halted` reversal is struck with a gate-by-gate table, the `TradeRecord.signal_id` defect is fixed at the model rather than by scoping the close path, and §9 no longer cites `RISK_RESEARCH.md` as an endorsement. Eight of my ten blocking conditions are discharged in the text, one is discharged in substance and reversed on one step, one is discharged across two sections rather than the one I asked for.

What I am not able to authorize is the document set as it stands, for three reasons that are each a single verifiable fact rather than a judgement:

1. **The amendment's rewritten §7 P3 gate cannot execute.** Its durable artifact is `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')`. `system_events` has four columns — `id, event_type, details, created_at` (`data/database.py:118-123`) — and CH-038 §6's new-code table adds `program` to `trades` only. The section rewritten *specifically* to replace unfalsifiable gates with durable artifacts has produced a gate whose artifact is a query against two non-existent columns. Nobody tried to run it. That is CH-033/CH-035 verbatim, two days old.
2. **The amendment still says the program has no stop.** `docs/TREND_PROGRAM_AMENDMENT.md:56` — *"**No trailing stop**, no per-trade sizing, no Claude call, no technical filter. The rule *is* the exit."* — is the binding statement of the rule, uncorrected, in a section that **was edited on 2026-10-16** (the SPLIT correction sits twelve lines above it at `:32-41`).
3. **The state machine has no transition for the case the 25% stop exists to create.** `docs/TREND_PROGRAM_AMENDMENT.md:46` says `IN | IN | none — the position is not topped up or trimmed`. If the backstop fires mid-month the program is flat while its recorded state is IN, and the table prescribes **none** until the rule goes OUT and back IN — which, from the 23 transitions I re-derived below, can be years. Option (ii) added a stop to a rule that has no re-entry provision and nobody has written down what happens when the stop wins.

The 13–16 day ruling stands and these do not move it materially; they are text, one column, and one branch.

---

## B. MY TEN PRIOR BLOCKING CONDITIONS

**B1 — "Stop width is 25%, and it is a module-level constant, not a config key… Test: `config.yaml` containing `programs.trend.stop_pct` must fail strict Pydantic."**
→ **DISCHARGED IN TEXT.** §2 table ("a **module-level constant**, never a config key"); §6 (`strategy/trend.py` — "`SPY` and `TREND_STOP_PCT = 25.0` are module constants here"; "**No `programs.trend.stop_pct` field and no `programs.trend.ticker` field**"); §7.6 carries the strict-Pydantic test; §17 D3 upholds it against three lenses. Verified the premise still holds: no `programs` key exists in `config.yaml` or `core/config.py` today (grep returns nothing), and `MIN_TRAILING_STOP_PCT = 15.0` / `MAX_TRAILING_STOP_PCT = 20.0` are still module constants at `strategy/risk_manager.py:21-22` with the comment at `:19-20`.

**B2 — the six-step exit, cancel-first, with step 2 NULLing the stop id.**
→ **DISCHARGED IN SUBSTANCE, REVERSED ON STEP 2.** §2 carries cancel-first, the confirm-poll ("Do not proceed on the API call returning. Fire-and-forget here is the whole defect"), the `qty_available` assert, the close record, and both failure branches. Step 2 is reversed by §17 D2. See **part D** — I accept the reversal of my step and reject the reason given for it, and I require a post-condition the CH does not have.

**B3 — "The exit is not gated on `trading_halted`. §6 is struck on the sell side."**
→ **DISCHARGED IN TEXT, and better than I asked.** §6.2 strikes it explicitly and supplies the seven-row gate table I did not ask for. The mechanism it cites is correct: `trading_halted = True` at `core/pipeline.py:223`, cleared only on a successful equity fetch *and* drawdown check, with the fail-closed `except` at `:264-266`, and set again by `_enforce_stop_coverage` at `:283-284`. §7.6 carries the bite test ("the IN→OUT **sell executes** and the OUT→IN **buy does not**").

**B4 — "`process_closed_positions` is not safe unscoped… Fix at the model."**
→ **DISCHARGED IN TEXT, at the model, as required.** §6.1 and §17 D4 relax `TradeRecord.signal_id` (`core/models.py:229`, still `signal_id: int`) to `int | None` and add the per-row `try/except`. Verified the blast radius: `update_trade_close` at `execution/position_tracker.py:602` runs *before* `TradeRecord(...)` at `:604`, with no per-row guard, inside a loop whose only protection is the step-level `except` at `core/pipeline.py:585`. §6.1 names "close it by scoping `process_closed_positions`" as my DECLINE trigger and refuses it. §7.6 carries the same-batch test.

**B5 — "A CH-036 condition-coverage table, all twenty rows, before code."**
→ **DISCHARGED IN TEXT.** §18 maps all twenty with dispositions, flags 16 as a lapsed precondition rather than smoothing it, and defers only 18 with the condition's own words as the reason. Condition 9's external-reference check is correctly marked still owed — I have now partly performed it, see part E5.

**B6 — bar-fetch specification, six items.**
→ **DISCHARGED IN TEXT, with one justification that does not hold and two omissions.** §6's spec row carries SIP, `end = now − 20min`, `Adjustment.SPLIT`, lookback ≥ 400 days, drop-the-current-calendar-month, ≥12 month-ends, the close-to-close assertion, "it raises; it never returns `None`", and the P3-not-silent-skip rule. The close-to-close justification is defective and the spec is missing two assertions STORY_MAP S14.1 already requires — **B19**.

**B7 — the hand validation, pre-committed before the code exists.**
→ **DISCHARGED IN TEXT AND INDEPENDENTLY CONFIRMED — but already stale.** §7.7 carries the ten closes, SMA10 712.96, state IN, +7.59%, 6 shares. I reproduced all ten closes **to the cent** from a non-Alpaca source today (part E5). It is nonetheless a frozen fixture whose window rolled three weeks ago — **B20**.

**B8 — "§9 rewritten against the actual source."**
→ **DISCHARGED IN PART.** §9 now quotes `docs/RISK_RESEARCH.md:28` and `:91` verbatim and correctly — I checked both lines character by character — and states plainly that "the CH cited a criticism as an endorsement." Two of my three sub-requirements are met elsewhere rather than in §9: the enforcement point (`strategy/risk_manager.py:21-22`) is cited in §17 D3 but not in §9, and the `resolve_stop_pct` non-traversal appears only as a test row in §7.6 with no reasoning. And §9 keeps one clause the amendment's own correction has already disowned — **B23**.

**B9 — "The trend row persists `trailing_stop_pct = 25.0`."**
→ **DISCHARGED IN TEXT, and the CH found the better argument for it than I did.** §3.4 and §17 D3; §7.6 test row; STORY_MAP S14.2 carries it. Verified: `_place_recovery_stop` reads `trade["trailing_stop_pct"]` at `execution/position_tracker.py:504` and passes it to `place_trailing_stop` (`execution/broker.py:199-220`), which applies **no clamp**. I can now put a number on why this matters — see part E2.

**B10 — "`ai/post_trade_reflection.py:33` gets an explicit disposition in §3, not a question in §10."**
→ **DISCHARGED IN TEXT.** §3.7 row 12, §10 Q2 and §17 D4 dispose of it: no scoping, no suppression, the WARNING demoted to debug for program rows, the no-op pinned by a test and written into S14.2 as an acceptance criterion. Verified the INNER JOIN that makes it a no-op: `get_trade_with_context` joins `signals` at `data/database.py:601`, and `_PAST_TRADES_QUERY` does the same at `:290`. The WARNING-not-ERROR correction at `ai/post_trade_reflection.py:34-38` is verified and stands.

**Tally: eight discharged in text, one discharged-and-reversed (B2), one discharged in part across two sections (B8). None restated unbindingly, none deferred, none ignored.**

---

## C. MY DECLINE TRIGGERS

| Trigger | Fired? | Evidence |
|---|---|---|
| **1 — a `programs.trend.stop_pct` key appears in the config model** | **No** | §6 forbids the field; §7.6 tests that a `config.yaml` carrying it fails strict Pydantic; §17 D3 upholds it against the Architect, Developer and Reviewer |
| **2 — the width is set to 30% without a published anchor** | **No** | 25%, at the ceiling of the `docs/RISK_RESEARCH.md:28` spectrum (7–25%). The Reviewer's 30% dissent is recorded unsmoothed in §9 and not adopted |
| **3 — the exit is shipped gated on `trading_halted`** | **No** | §6.2 strikes it; the gate table makes the exit ungated on all three halt sources, on `execution.enabled`, on the authorization marker and on `programs.trend.enabled`. No code exists yet, so "shipped" cannot have fired; the text is now correct |
| **4 — `TradeRecord.signal_id` closed by scoping `process_closed_positions`** | **No** | §6.1 fixes at the model and names the scoping as a DECLINE trigger in its own text |

**Stop-the-program trigger** (automated SMA10 and the hand computation disagree by more than a cent) — **not reachable**: no paper phase, no code, no computation. It has been promoted into `docs/TREND_PROGRAM_AMENDMENT.md` §7b and into CH-038 §19.3 as a falsification condition, which is what I wanted. But as written it will fire on venue differences rather than defects unless the reference source is named — **B21**.

---

## D. §17 D2 — RE-RULED

**My ruling: I accept the reversal of my B2 step 2. I reject the reason the CH gives for it, which is wrong against the CH's own placement. And "never nulled" alone is not sufficient — I require a third element, a post-condition on the exit, as B15.**

### The CH's stated reason is false by one cycle

§17 D2: *"`retry_missing_stops` runs at `core/pipeline.py:104` and `detect_unprotected_positions` at `:117` — **inside the same function, in the same cycle.** A NULLed row does not wait for a crash to be re-protected; it gets a fresh stop placed immediately, in the same cycle, on a position mid-exit. The window is live every cycle, not theoretical."*

Both line numbers are right — I verified `retry_missing_stops` at `core/pipeline.py:104` and `detect_unprotected_positions` at `:117`, both inside `_enforce_stop_coverage` (`core/pipeline.py:58`). But `_enforce_stop_coverage` is **called at `core/pipeline.py:283`**, and §6.2 places the trend exit *after* it: *"The step **splits in two**, both placed immediately after `_enforce_stop_coverage` (`core/pipeline.py:283-284`)."*

So within one cycle the order is `:104` retry → `:117` detect → return → `:283` → **Step 0.6 writes the NULL**. The guard has already run. There is no same-cycle re-placement and no "position mid-exit" to place a stop on. The soonest a NULL written at Step 0.6 can be seen by `retry_missing_stops` is the **next** cycle — by which time the exit has either completed (row `closed`, outside `CONFIRMED_OPEN_STATUSES = (FILLED, STOP_PLACED)` at `core/models.py:201-204`, so no match) or failed. Re-protecting a position whose exit failed last cycle is not the guard fighting the exit; it is the guard doing its job.

The same sentence appears at §4.4 about the entry window, where it is also one cycle out. It is load-bearing in D2, so I am naming it.

### My step 2 was nonetheless wrong, for a reason neither lens found

My B2 put the NULL **before any broker call** — i.e. before the cancel. A crash in that window destroys the only durable pointer to a stop order that is still live at the broker. Next cycle, `get_trades_missing_stops` matches the row (status `stop_placed`, stop id `NULL` — `data/database.py:419-423`) and `retry_missing_stops` places a **second** trailing stop. `detect_orphan_stops` will not clean it: `symbol in db_tickers` → *"likely missing DB linkage, not a stranded stop. Not classified as orphan"* (`execution/position_tracker.py:245-250`), and cancellation is opt-in behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS=1` in any case. Two live full-size SELL stops on one position: the first to trigger sells the position, the second **opens a short**. That is the identical outcome to the CH's own "sell succeeds, cancel fails" branch, reached from the opposite direction, and it is worse than the hole I was trying to close. **My ordering is withdrawn.**

### But "never nulled" leaves a real hole, and the CH's answer to it is circular

§17 D2: *"The TE's goal is met by the guard working as designed: `detect_unprotected_positions` fires on broker truth, the halt is loud, the sell is ungated by `trading_halted` (§6.2) and retries until flat (CH-036 condition 14)."*

After a **confirmed** cancel (§2 step 3) the position is genuinely naked and the row carries a stop id pointing at a dead order. `detect_unprotected_positions` compares broker positions against broker open orders (`execution/position_tracker.py:296-340`) and will see it — loudly, correctly, halting Steps 1–5. `retry_missing_stops` will **not** see it, because the row still records an id. So the only path back to protection is the exit itself. The CH's defence is that the exit retries until flat — which is sound while the exit path works, and is exactly nothing when the exit path is what broke. The guard that exists to re-protect positions is deliberately blinded in the one state where the position is naked, and the argument for blinding it is that the broken component will fix it.

It is also not true that leaving the stale id is the neutral choice. After a confirmed cancel, that id is a lie about broker state, and the repo has eleven entries and an eighteen-day IBP incident arguing that a DB that disagrees with the broker is this project's defect class #1. Both options steer the guard; one steers it by telling the truth and one by leaving a falsehood in place, in the fail-open direction.

### Third ordering — ruled

Keep the CH's mechanism (**never null the shared column**), and close the hole inside the program instead of inside the guard:

1. Write the `trend_decisions` claim row.
2. **Re-read `alpaca_stop_order_id` from the row at the top of every attempt.** Never cache it across cycles — the guard may have replaced the stop since.
3. `cancel_order_by_id(stop_id)`, row unchanged.
4. Poll to a **terminal** state and branch on which one (B14).
5. Bounded poll on `position.qty_available >= qty` — the reservation release is not instantaneous.
6. Market sell the **broker's current position quantity**, not the row's recorded quantity. Poll for fill.
7. Write the close record.
8. **Post-condition, and this is the new requirement (B15): the exit may not return — normally or by exception — with a program position held and uncovered.** On any handled failure after step 4's confirmed cancel, the exit re-places its own 25% trailing stop through `place_trailing_stop` and writes the new id to the row before returning.

With (8), the guard's retry is reached only after a hard process kill, which is the case `retry_missing_stops` was written for and the case in which one cycle of exposure plus a loud halt is the right answer. No guard is modified, no guard's behaviour changes, no shared column is mutated to steer anything, and the naked window is bounded by the program's own code rather than by an assumption about the component that just failed.

**Disposition: D2's conclusion upheld, D2's reason rejected, B15 added as the price of upholding it.**

---

## E. THE OTHER QUESTIONS

### E1 — §3.3's mutual-exclusion validator. Right trade, with one hole.

**Right trade.** Disjointness in time dissolves all three broker-derived inputs of §3.2 — the max-5 slot at `core/pipeline.py:438` / `strategy/risk_manager.py:259`, the ticker-exposure cap at `:445`, and the heat inputs — for five lines of Pydantic, with no attribution machinery anywhere near a guard. It is also strictly conservative under VISION §7's directional rule: it can only ever be resolved toward fewer programs running. And §3.3's reversal of the first draft is correct and important — scoping `calculate_open_position_risks` would have sent SPY down the `else` branch at `strategy/risk_manager.py:130-131` to `default_stop_pct = 15.0`, understating heat (the fail-open direction its own docstring at `:103-108` names) and logging *"The DB has lost track of a position the broker holds"* (`:132-136`) every cycle forever. That correction is right and I verified every line of it.

**At a transition — the hole.** §3.6's honest qualification states the defence in terms of the **switch**: *"under §3.3's mutual-exclusion validator no congressional entry can exist while the trend program is enabled."* The contamination is caused by the **position**, and the position outlives the switch. `programs.trend.enabled: false` does not flatten SPY — correctly, since the gate table makes the exit ungated by that switch. So there is a legal configuration in which congress is enabled, trend is disabled, and an open `program='trend'` SPY row is still being exited, during which `count_trades_this_week` is scoped away from a live program's orders. A config-load validator cannot see positions. **B24.**

**For the account-level drawdown — immaterial at paper scale, and the CH over-worries it while under-worrying the right thing.** $4,640 of SPY against `equity_hwm = 120,811.24` is 3.8% of the account; a 25% SPY decline moves account equity 0.96% against a 20% halt threshold, and the HWM ratchet is the same order. The drawdown halt is not meaningfully perturbed. §5.1 identifies the thing that *is* perturbed — the equity series behind `docs/BENCHMARK_COMPARISON.md` — and its sentence is the correct one: putting SPY into the account whose return is being compared to SPY does not corrupt a count, it dissolves the comparison. The pre-trend baseline freeze and the stamped contamination date are the right remedy and I endorse them unchanged.

### E2 — §17 D3's substitute for a bounded Pydantic key. Yes, it closes the loop — and I can now show what it is protecting against.

The loop closes on three legs, all verified:
- **Recovery:** `_place_recovery_stop` reads `trade["trailing_stop_pct"]` at `execution/position_tracker.py:504` and passes it unclamped to `place_trailing_stop`, which applies no clamp of its own (`execution/broker.py:214-220`). A row carrying 25.0 is recovered at 25%.
- **Heat:** `calculate_open_position_risks` reads the same column at `strategy/risk_manager.py:117`, so the trend position is charged to heat at its true width rather than the 15% fallback.
- **Close:** `TradeRecord.trailing_stop_pct` is a plain `float` with no bound, so the close path carries it through.

**What it protects against, with a number.** I re-derived the rule over 2015-01 → 2026-10 from an external split-adjusted SPY series, at the CH's exact convention (evaluate on the first trading day of the month over the ten completed month-end closes; trail anchored at the entry day's intraday high; tested against intraday lows). **23 transitions. Zero stop firings while IN at either 25% or 30%. Closest approach 8.4pp at 25% and 13.4pp at 30%, both on 2018-12-26** — i.e. the deepest drawdown from the trailing high while the rule was IN, in eleven years, was **16.6%**.

So a **15% stop would have fired on 2018-12-26**, three weeks after the 2018-12-03 OUT→IN entry, converting the backstop into the primary exit on real data inside the last eleven years. A 20% stop survives by 3.4pp; 25% by 8.4pp; 30% by 13.4pp. B9's requirement is not hygiene — it is the difference between the program the amendment describes and a different program. This belongs in §9, which currently argues the width without a single number about headroom (**B23**).

*Note: these figures differ from the ones in my own first-panel position (11.2pp / 19.1pp, same date) and supersede them; the date and the zero-firings conclusion reproduce exactly. My earlier run must have anchored the trailing high differently. 23 transitions, not the 21 I previously reported.*

### E3 — §17 D1, `program TEXT NOT NULL DEFAULT 'congress'` in SQL, no Python default. Correct, and I confirm my Q3 answer unchanged.

The SQL default is what makes `ALTER TABLE trades ADD COLUMN program TEXT NOT NULL DEFAULT 'congress'` a single atomic statement that backfills the eight existing rows correctly — §6.4 is right that this is the one-statement path, and `_ensure_column_exists` (`data/database.py:216`) called from `init_db()` (`:225`) is the right machinery. The Reviewer's objection is about the Python call site and is met by making `program` a required positional in `create_trade` and renaming the accessors rather than defaulting a kwarg. The direction-of-error reasoning stands: an un-attributed row landing in the congressional bucket *inflates* a number the operator reads; landing in the trend bucket would *deflate* `count_completed_cycles` silently, and silent-wrong is the failure mode this project has eleven entries about.

§6.4's migration warning is the most useful paragraph in the revision and I verified it: `tests/conftest.py` builds `tmp_db` with `conn.executescript(SCHEMA)` and **never calls `init_db()`** — so editing `SCHEMA` alone leaves the whole suite green while every scoped query on the live database raises `OperationalError`. (Two test modules call `init_db`, not one as §6 implies; `tests/conftest.py:57` is the `executescript` line, not `:59`. Neither changes the conclusion.)

### E4 — §9's rewritten risk-envelope section. The correction mostly holds; one clause does not.

**Holds.** The two quotations are verbatim-accurate against `docs/RISK_RESEARCH.md:28` and `:91` — I checked both character by character. The "cited a criticism as an endorsement" admission is correct and is stated in the CH's own voice. The published spectrum 7%→25% is correctly read, correctly places 25% at the ceiling, and correctly places 30% outside every number in the document. §4's prohibitions are enumerated rather than gestured at. The fixed-dollar argument is sound and is the strongest ground available: `floor(allocation_usd / price)` does not contain the stop width, so the width never enters the `(equity × 0.02) / (entry − stop)` sizing that the 15–20% band was validated for, and `config.risk.trailing_stop_pct` (`config.yaml:51`, clamped 15–20 by the model validator at `core/config.py:118-120`) is genuinely untouched.

**Does not hold.** §9 writes: *"It is defensible on the position-trade argument `RISK_RESEARCH` §3.2 itself makes."* `docs/RISK_RESEARCH.md:42` says our 15–20% *"is closer to position-trade / trend-follow territory"* — which classifies **15–20%** as the position-trade band. Invoking it to justify **25%** is not merely redundant, it cuts the other way: if the program is a trend-follow program, §3.2's own taxonomy says 15–20% is already its category. And the amendment has already disowned exactly this clause — `docs/TREND_PROGRAM_AMENDMENT.md:125`: *"The reading of §3.2 above points the wrong way, and CH-038 §9 inherited the error… The deviation remains defensible — the program is fixed-dollar… — but it must be argued on **that** ground, not by citing a criticism as an endorsement."* The amendment's corrected text drops the clause; CH-038 §9 keeps it grafted onto the fixed-dollar argument. **B23.**

### E5 — §2's 1987 paragraph and §7.7's hand validation, re-derived independently

Market data was available to me only through a public external source (daily OHLC from Yahoo's chart endpoint, split-adjusted closes, ET-grouped). No Alpaca credentials and no bar cache exist in this worktree, so I could not reproduce anything *through the system's own path* — what follows is an **external-reference** check, which is the half of CH-036 condition 9 that §18 correctly records as still owed. I am discharging part of it here.

**§7.7 — reproduces exactly.** All ten month-end closes match to the cent:

> 683.39, 681.92, 691.97, 685.99, 650.34, 718.66, 756.48, 746.77, 747.03, 767.05

Sum 7,129.60 → **SMA10 = 712.96**, last completed month-end **767.05**, margin **+7.586% → +7.59%**, state **IN**. `floor(5000/773.38) = 6` and `floor(5000/763.25) = 6` at today's price; 6 × 767.05 = $4,602.30 and 6 × 773.38 = $4,640.28, so the 92–93% deployed figure is right. **Every number in §7.7 is confirmed from a source outside Alpaca.** That is a genuinely good result and the strongest evidence in the CH.

**But it is already stale, and that is a defect in a pre-commitment.** September 2026 completed on 2026-09-30 at **762.63**. Under §6's own spec (drop the current calendar month) the live window today is Dec-2025 → Sep-2026: **SMA10 = 720.88**, last month-end **762.63**, state **IN**, margin **+5.79%**. The fixture §7.7 pre-commits and amendment §7 P1 names as *"the pre-committed first fixture"* is for a window that rolled three weeks before this panel sat. The first automated run will not reproduce it and must not be expected to. **B20.**

**§2 / §14's 1987 figures — three results.**

*Confirmed exactly.* Peak close **1987-08-25 = 336.77** (intraday high 337.89). 25% trigger **252.58**; 30% trigger **235.74**. Month-end **1987-10-30 = 251.79**; Nov 2 open and close **255.75**, so "~255 at our execution" is right. Nine trading sessions from Oct 19 to Oct 30 (Oct 20, 21, 22, 23, 26, 27, 28, 29, 30), ten to the Nov 2 execution — **E2's correction is confirmed**. Both widths fire on Oct 19 (low 224.83 < 235.74 < 252.58).

*Does not reproduce.* §14's SMA10 figures. I get **294.49** at Sep-30-1987 (Dec-86 → Sep-87) and **295.45** at Oct-30-1987 (Jan-87 → Oct-87), against the CH's **294.91** and **295.87** — both 0.42 low, which means one month in the shared Jan–Sep 1987 span differs by 4.20 between the two series. The *conclusions* are unaffected and robust (IN by 27 points at Sep 30, OUT by 44 points at Oct 30), but these are my own numbers from the first panel being corrected, in the section whose entire purpose is correcting numbers that were quoted rather than derived.

*Wrong date.* "SPX low Oct 19 = 216.46" (my first-panel text, carried into §14's reasoning). **216.46 is 20 October's low.** 19 October's low was **224.83**, close 224.84. Both triggers still fire on the 19th; the attribution is wrong.

*And the cost framing is understated — this is the one that matters.* §2, §9, §14 and `docs/TREND_PROGRAM_AMENDMENT.md:116` all carry *"the 25% trigger (252.58) lands essentially on the rule's own exit (251.79, ~255 at our execution) — **0–4pp**. The 30% trigger (235.74) is **8–12pp** below it."* Those numbers price the **trigger**, not the **fill**. On 19 October 1987 the tape ran 282.70 → 224.83 in one session. A trailing stop is a market order on trigger; a stop triggered at 252.58 inside that waterfall fills somewhere between 252 and 225, not at 252.58. Both widths trigger on the same session. The honest statement is that the 1987 event prices the two widths within a few points of fill of each other, inside a collapse where the fill is not knowable from the trigger — not a clean 8pp separation that makes 30% look uniquely expensive. The ranking survives (25% still triggers earlier and higher than 30%), but the quantitative case for 25%-over-30% is much weaker than three binding documents now say it is, and the real grounds are the published ceiling at `:28`, the fixed-dollar sizing independence, and the 16.6% headroom derivation in E2. **B22.**

Scale check, for honesty about what is being argued over: at 6 shares, 25% vs 30% moves maximum loss from $1,160 to $1,392 — **$232, or 0.19% of a $120,811 account**. The width question is not a capital-risk question at paper scale. It is a question about whether the backstop becomes the exit, which is why E2's 16.6% is the number that should decide it.

---

## F. NEW BLOCKING CONDITIONS

**B11 — Amendment §7's P3 artifact must be a query that can run.**
`SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')` references two columns that do not exist: `system_events` is `id, event_type, details, created_at` (`data/database.py:118-123`). CH-038 §6 adds `program` to `trades` only. Either add `program` and `severity` to `system_events` in §6's new-code table with their own migration and bite test, or re-specify P3 against an artifact that exists. Written *into* a section rewritten to eliminate unverifiable claims, and found by trying to run it rather than by reading it.

**B12 — `docs/TREND_PROGRAM_AMENDMENT.md:56` must be corrected in place.**
*"**No trailing stop**, no per-trade sizing, no Claude call, no technical filter. The rule *is* the exit."* D-B was reversed on 2026-09-11; §1 was edited on 2026-10-16 twelve lines above this sentence. The binding statement of the rule currently says the opposite of what is being built. Same treatment as the SPLIT correction: a dated in-place correction block. While there, `:23-24` ("on the first pipeline cycle of a new calendar month") is superseded by CH-036 condition 12 and STORY_MAP S14.1 already strikes it; the amendment does not.

**B13 — STORY_MAP S14.1 and §17 D8 contradict each other, and the Story Map is the spec.**
S14.1: *"fetched by a **new trend-only function**; `data/market.py::fetch_historical_bars` **is not modified**, being the congressional technical path's only bar source."* §17 D8 rules the opposite — extract `_fetch_daily_bars`, make `fetch_historical_bars` a thin wrapper. S14.2 was updated on 2026-10-16 to cite CH-038 §17 D3, D4 and §2; S14.1 was not. Critical Rule 6 says new scope updates the doc first. Update S14.1 in the same change set, or D8 is building against a spec that forbids it. (I agree with D8 on the merits — two bodies is how the next CH-001 silently fixes one of them.)

**B14 — §2's cancel-poll must branch on *which* terminal state, and the sell must use the broker's quantity.**
Step 3 says "poll until the broker reports a terminal canceled state." A stop that **fills** during the poll is terminal and not canceled; as written the poll never exits and step 4's assert cannot be reached. Required branches:
- `canceled` → proceed;
- `filled` → the backstop won: do **not** sell (that opens a short). Re-read the broker position; if flat, write the close record from the stop fill and finish the month;
- `partially_filled` then terminal → the position is **reduced**. Sell the broker's current quantity, never the row's recorded quantity. This is the only ordering in which §2's "sell the entire program position" is safe;
- not terminal within a bounded budget → abort the cycle, touch nothing, escalate, retry next cycle. The stop is still live, so the safe abort is the one that does nothing.
Step 4's `qty_available >= qty` must likewise be a bounded poll — the reservation release is not instantaneous — not a one-shot assert whose failure silently costs a month.

**B15 — The exit's post-condition (the price of upholding §17 D2).**
The trend exit may not return, normally or by exception, with a program position held and uncovered. On any handled failure after a confirmed cancel it re-places its own 25% trailing stop via `place_trailing_stop` and writes the new id to the row before returning. And it must **re-read `alpaca_stop_order_id` from the row at the top of every attempt**, never cache it across cycles, because `retry_missing_stops` may have replaced the stop in between. Test: force a sell failure after a confirmed cancel; assert the position is covered at 25% at the end of the cycle and that the next cycle's exit cancels *that* stop rather than the dead one.

**B16 — Specify what happens when the backstop fires while the rule is IN.**
`docs/TREND_PROGRAM_AMENDMENT.md:46` prescribes `IN | IN | none`. After a stop-out the program is flat with recorded state IN and does nothing until the rule prints OUT then IN — from the 23 transitions I re-derived, intervals of two to three years occur (2016-04 → 2018-11, 2023-02 → 2023-11). The 25% stop is the thing option (ii) added; this is the state it creates and no document defines it. Rule it explicitly, both branches stated and one chosen: either (a) the stop-out ends the program's participation until the next OUT→IN transition (state forced to OUT on a stop fill, which re-arms the rule and is my recommendation, because it is the conservative reading and it makes the recorded state true), or (b) the rule re-enters at the next evaluation while IN — which is a re-entry decision nobody has made and which §1's table currently forbids. Whichever is chosen, it is an S14.2 acceptance criterion with a test, and the stop fill must set the recorded state in the same transaction as the close record.

**B17 — `trend_decisions` needs an execution-state column; UNIQUE(month_key) and "retry until taken" are currently in tension.**
§4.1: *"The INSERT **is** the claim that this month has been acted on."* §18 condition 12: *"the month's evaluation **retries on every subsequent cycle until taken**."* Once the claim row exists, `UNIQUE(month_key)` blocks a second INSERT and nothing distinguishes *claimed but unexecuted* from *executed*. Drill A — *"kill between the claim INSERT and submission; expect zero orders and exactly one on the next cycle"* — cannot pass without that distinction. Add an explicit state column (`claimed → submitted → filled → exited`) advanced in the same transaction as each broker acknowledgement, with the retry keyed on it, and name it in §4.1 rather than leaving it to implementation.

**B18 — Seed the previous state explicitly as OUT.**
§7.7 concludes *"The program's first action is therefore a BUY"* — which only follows if an absent persisted state is read as OUT (flat). Neither §4, §6, S14.1 nor S14.2 says so. If an absent state were read as "unknown → no action", the program would sit flat until the next OUT→IN transition; the rule has been IN since 2026-05-01 on my re-derivation, so that could be years. One sentence, one test.

**B19 — Three fixes to §6's bar specification.**
- **The close-to-close justification does not hold.** §6 justifies *"assert no abs close-to-close move > 25%"* with the SPY 2026-02-02 SIP bar whose `low = 69.005` against `close = 695.41`. A close-to-close assertion cannot see a bad **low** — the close is fine. (This is my own B6 wording inherited verbatim; I am correcting myself.) Keep the close-to-close gate, which is the right gate for a decision computed on closes, and justify it as such; **add** an intrabar assertion (`low ≤ close ≤ high` and `low ≥ 0.75 × close`, `high ≤ 1.25 × close`) which is what actually catches the 2026-02-02 print, and which matters the moment any bar field other than `close` is used — the hand reconciliation of the stop being the obvious case.
- **Restore S14.1's staleness assertion**, which §6 drops: the newest retained month-end must be the last session of the **immediately preceding** calendar month, or the evaluation aborts. ≥12 month-ends alone does not catch a feed that stopped two months ago. Note 400 calendar days yields exactly 12–13 completed month-ends, so "≥12" has no slack by construction — state that, so a future reader does not mistake it for a margin.
- **State the tie rule in the CH.** S14.1 says IN if *strictly* above, ties → OUT. §2's table says only "IN above, OUT below". On a monthly close equal to the SMA to the cent the two readings differ, and the direction matters under VISION §7's directional rule.
- **Pin the adjustment in the characterization test correctly.** `fetch_historical_bars` (`data/market.py:44-88`) passes **no `adjustment` argument at all** — the congressional path runs on Alpaca's default. §17 D8's framing ("differs only in argument values — feed, end offset, lookback, adjustment") implies both sides pass one. The characterization test must assert the congressional request is byte-identical to today's, which means `adjustment` must remain **absent**, not set to an enum believed equivalent. I could not verify alpaca-py's default in this environment — no `alpaca` package and no venv in this worktree — so the test must establish it rather than the CH asserting it.

**B20 — Re-specify §7.7 as a rule plus a dated recomputation, not a frozen fixture.**
The ten closes are confirmed exactly (part E5) and that is worth recording as achieved. But September 2026 completed on 2026-09-30 and the live window today is Dec-2025 → Sep-2026: **SMA10 = 720.88, last month-end 762.63, IN, margin +5.79%**. Amendment §7 P1 names the Aug-2026 figures as *"the pre-committed first fixture"*; the first automated run will not and must not reproduce them. Pre-commit the **window definition** (ten completed month-ends, current calendar month dropped, ET grouping, split-adjusted) plus a dated hand computation filed on the day of the first automated run, with the Aug-2026 and Sep-2026 figures both retained as unit-test fixtures.

**B21 — Name the reference-source class for the one-cent criterion, or it fires on venue differences rather than defects.**
Amendment §7b and CH-038 §19.3 both make a >1¢ disagreement between the automated SMA10 and an independent hand computation a program **stop**. One cent on a ~713 SMA is 0.14 bp. An independent source must be independent to be worth anything, and I measured SIP against IEX month-end closes at 0.3–3.5 bp in the first panel — an SMA10 difference around 13¢, which would fire this trigger every month on a correct instrument. Today's check cuts the other way and is the reason the criterion is salvageable: an external **consolidated** source reproduced all ten Alpaca SIP closes **exactly**. So specify it: the hand computation must use an official-closing-price / consolidated-tape series; a single-venue series (IEX) or a last-trade convention is not admissible evidence under §7b. Without that sentence the project's own stop-the-program trigger is a false-positive generator.

**B22 — Correct §14's 1987 arithmetic and its cost framing, in all three documents that carry it.**
(a) SMA10 294.91 → **294.49** and 295.87 → **295.45**, or reconcile the 0.42 discrepancy and say which series is authoritative; conclusions unchanged. (b) "SPX low Oct 19 = 216.46" is **20 October's** low; 19 October's low was **224.83**. (c) Replace "0–4pp vs 8–12pp" with the honest statement: both widths trigger on the same session (19 Oct) into a 282.70 → 224.83 waterfall, a trailing stop is a market order on trigger, and the realized cost is a fill nobody can derive from a trigger price. The three documents are CH-038 §2/§9/§14 and `docs/TREND_PROGRAM_AMENDMENT.md:116`. §14 exists to stop numbers being quoted rather than derived; it must survive its own standard.

**B23 — Rewrite §9's deviation argument on the grounds that hold.**
Strike *"the position-trade argument `RISK_RESEARCH` §3.2 itself makes"* — `docs/RISK_RESEARCH.md:42` classifies **15–20%** as position-trade/trend-follow territory, so the clause argues against the ruling, and `docs/TREND_PROGRAM_AMENDMENT.md:125` has already disowned it in the same change set. Replace with the four grounds that survive: (i) 25% is the ceiling of the published spectrum at `docs/RISK_RESEARCH.md:28` and 30% is outside every number in the document; (ii) the allocation is fixed-dollar, so the width never enters `(equity × 0.02) / (entry − stop)`; (iii) `MIN_TRAILING_STOP_PCT`/`MAX_TRAILING_STOP_PCT` (`strategy/risk_manager.py:21-22`, comment at `:19-20`) are untouched and the trend path does not traverse `resolve_stop_pct` because there is no Claude suggestion to clamp — cited in §9 itself, not only in §17 D3 and a test row; (iv) **the headroom derivation of part E2** — maximum drawdown from the trailing high while the rule was IN, 2015–2026, was **16.6%** on 2018-12-26, so 15% would have fired, 20% survives by 3.4pp and 25% by 8.4pp. That is the only empirical argument in the file that distinguishes a backstop from an exit, and §9 currently contains no headroom number at all.

**B24 — Close the position-vs-switch gap in the mutual-exclusion defence, and answer the comment that forbids per-ticker gates.**
(a) §3.3's validator runs at config load and cannot see positions. A trend position outlives `programs.trend.enabled: false`, so the §3.6 defence — stated in terms of the switch — does not cover the changeover window during which congressional entries would be gated by counters scoped away from a live program's orders. Add a runtime precondition: congressional entries do not resume while an open `program = 'trend'` trade row exists, with a bite test. (b) `core/config.py:158-160` says of `execution.enabled`: *"This is deliberately ONE global gate evaluated once per cycle. It must never become per-signal or per-ticker: a selective execution flag would be a D3 VIP-bypass wearing the opposite costume."* CH-038 adds two per-program gates and one of the programs is a single ticker. I believe the distinction holds — the new switches only ever subtract permission and `execution.enabled` remains the global gate above both — but the CH must quote that comment and make the argument, with a bite test proving neither program switch can authorize what `execution.enabled` denies. A reviewer in 2027 will find that comment before they find this CH.

---

## G. ERRORS OF FACT

Verified against the tree at `8c2620f`. Everything not listed here that I checked was accurate, including every `file:line` in §3.1, §3.2, §3.4, §5, §6.2, §6.3 and §6.4 — and §0's two self-corrections (`_enforce_stop_coverage` at `:283`) are right.

| # | Claim | What the source says |
|---|---|---|
| **G1** | §17 D2 / §4.4: a NULLed stop id *"gets a fresh stop placed immediately, **in the same cycle**, on a position mid-exit… The window is live every cycle"* | `retry_missing_stops` (`core/pipeline.py:104`) and `detect_unprotected_positions` (`:117`) both run inside `_enforce_stop_coverage`, which is **called at `:283`** — and §6.2 places both trend steps *after* `:283-284`. The exposure is the **next** cycle, not the same one. Load-bearing in D2 |
| **G2** | §14 / §2: 1987 SMA10 = 294.91 (Sep 30) and 295.87 (Oct 30) | I derive **294.49** and **295.45** from an external S&P 500 daily series; one shared month differs by 4.20. Conclusions (IN, then OUT) unaffected |
| **G3** | §14 reasoning: "SPX low Oct 19 = 216.46" | 216.46 is **20 October's** low. 19 Oct: high 282.70, low **224.83**, close 224.84 |
| **G4** | §9: *"defensible on the position-trade argument `RISK_RESEARCH` §3.2 itself makes"* | `docs/RISK_RESEARCH.md:42` places **15–20%** in position-trade/trend-follow territory; the clause argues against 25%. `docs/TREND_PROGRAM_AMENDMENT.md:125` has already withdrawn it |
| **G5** | §6: *"the SPY 2026-02-02 bad print… a close-to-close check does [catch it]"* (my own first-panel wording, inherited) | The bad value is a `low`; the `close` is sound. A close-to-close assertion cannot see it |
| **G6** | §7.7 presented as the fixture the first automated run is checked against | The window rolled on 2026-09-30. Live window today: SMA10 **720.88**, last month-end **762.63**, IN, +5.79% |
| **G7** | §6.4: conftest calls `conn.executescript(SCHEMA)` at `:59`; *"the ADD COLUMN path is exercised by exactly one test"* | `:57`; `:59` is `return db_path`. Two test modules call `init_db` (`tests/test_sprint4_integration.py`, `tests/test_politician_seeding.py`). Conclusion unaffected |
| **G8** | §4.4: `on_submitted` invoked at `execution/broker.py:100-102` | `:101-103`. Trivial |
| **G9** | §8 / §13 and the header: `count_completed_cycles()` = 7, eight `program='congress'` rows, `clean_config_hash = 6a44f4aa185a93df`, `equity_hwm = 120,811.24` | **Unverifiable here** — `captrader.db` is not in this worktree. The *mechanism* §6.3 builds on them is verified: with `current_hash != clean_hash` and `equity < hwm`, `check_tinker_lockout` reaches the locked branch at `strategy/drawdown.py:252` and `save_clean_config` does not fire (`:237-250`). The lockout is confirmed advisory-only — its result only reaches `alert_tinker_lockout` and gates nothing |
| **G10** | §4.2: `client_order_id` accepted on `MarketOrderRequest` and `TrailingStopOrderRequest`; `get_order_by_client_id` present in alpaca-py 0.43.4 | **Unverifiable here** — no `alpaca` package and no venv in this worktree; `requirements.txt:1` pins `alpaca-py>=0.30.0,<1.0`. Must be established by a test, not asserted. §4.3's narrow-404 requirement is correct and is the right place to be paranoid |

---

## H. WHAT WOULD CHANGE MY MIND

> *"I would move to DECLINE on any of five findings, four of them unchanged from the first panel — a `programs.trend.stop_pct` key in the config model; the width set to 30% without a published anchor; the exit shipped gated on `trading_halted`; or the `TradeRecord.signal_id` defect closed by scoping `process_closed_positions` to congress. The fifth is new and comes out of §17 D2: I would DECLINE if the exit ships with neither a cleared stop id nor the B15 post-condition, because that combination leaves the one guard capable of re-protecting a naked position deliberately blind in the only state where the position is naked, with the broken exit named as its own remedy. 'Never null the column' is a defensible mechanism; 'never null the column and nothing else' is not, and the difference is one `finally` block.*
>
> *What would move me the other way — toward withdrawing conditions rather than adding them — is evidence against the two empirical claims I am now resting on. If someone re-derives the 2015–2026 trend state machine at the CH's convention and finds the maximum drawdown-from-trailing-high while IN is materially below 16.6%, then B23(iv) and most of the case for 25% over 20% goes with it, and the Reviewer and I are both arguing about a parameter that never binds. And if an independent consolidated-tape series disagrees with the ten §7.7 closes anywhere, the hand validation stops being the strongest evidence in this CH and becomes the first instrument artifact of the trend program — which, on this project's record, is the more likely of the two.*
>
> *I will also say what I got wrong, because the panel is worth nothing if the lead smooths its own file. My B2 step 2 was defective: NULLing the stop id before the cancel orphans a live broker order from its row and lets the guard place a second full-size SELL stop on the same shares, which is the short-opening failure the CH's own §2 branch names, reached from the other direction. My first-panel 1987 SMA figures do not reproduce and are 0.42 out. My '216.46' was the wrong session. My '11.2pp closest approach' is 8.4pp at the convention the CH actually specifies. My close-to-close justification cites a bad low that a close-to-close check cannot see. Five of the twenty-four errors in this review are mine, and four of them reached binding documents because the CH quoted a lens instead of re-deriving it — which is the finding §14 was written to make and then repeated."*

---

**Verdict restated: AUTHORIZE WITH CONDITIONS. B1–B10 discharged (B2 reversed on one step, upheld on the rest; B8 discharged in part). Fourteen new blocking conditions, B11–B24. Effort ruling 13–16 days unchanged — these are text, one column, and one branch. Live is not requested and is not authorized.**

---

# 💻 Developer lens — second panel, CH-038 revision (`docs/ch-038-revision`, `8c2620f`) — verbatim

Run from a detached checkout of `8c2620f` in an isolated worktree. Baseline re-established before any analysis: **`607 passed, 1 xfailed` in 49.88 s** (venv at `/home/operator/projects/trader/venv`, sqlite3 runtime 3.50.4, alpaca-py 0.43.4). No file in the repository was modified. Every `file:line` below was opened or executed, not inferred.

---

## A. VERDICT

**AUTHORIZE WITH CONDITIONS.**

The revision is a real piece of work. It discharges eight of my ten conditions in the text, it corrects errors that were mine as well as the lead's, and every figure I could re-measure against the live system came back exactly right — `count_completed_cycles() = 7`, 8 trades, NVDA the only open row, `clean_config_hash = 6a44f4aa185a93df`, current `d9554cb5118753fd`, `equity_hwm = 120,811.24`, `tinker_lockout_advisory_active = 1`, `journal_mode = wal`. The `:279 → :283` correction is correct. The alpaca-py API claims in §4.2 are all true, including the method name I got wrong last round.

But it is not implementable as it stands, for five reasons found by tracing rather than citing — the method the CH itself prescribes:

1. **`docs/project/STORY_MAP.md:524` still binds the opposite of §17 D8.** The same change set that ruled "extract `_fetch_daily_bars`, `fetch_historical_bars` becomes a thin wrapper" left standing the acceptance criterion "*`data/market.py::fetch_historical_bars` is **not modified***". The Story Map is the spec and the documents win. D8 cannot be built.
2. **§3.6 says `_enforce_stop_coverage` is "Never touched, under any circumstance" and §3.1 + §17 D1 require it to be edited in two places.** It imports `count_untraceable_trades` at `core/pipeline.py:75` and calls it at `:144`, inside the function that spans `:58-157`.
3. **§3.3's mutual-exclusion validator is a startup abort in a service whose own code forbids startup aborts, on CH-032 condition 4 grounds.** `load_config` ends every validation failure in `sys.exit(1)` (`core/config.py:240`); the unit is `Restart=on-failure`, `RestartSec=30`, `StartLimitBurst=5` → `failed`. NVDA's reconciliation stops with it.
4. **Amendment §7 P3's durable artifact queries two columns that do not exist** and that nothing in CH-038 creates. `system_events` is `(id, event_type, details, created_at)`.
5. **The identifier that prevents a double sell is undefined.** `-sell-<NN>` — `NN` is never defined anywhere in the CH, and whether it increments decides whether §2's escalate-until-flat satisfies or violates §19's falsification criterion 5.

My DECLINE trigger does not fire (§C). The effort has **gone up** (§D).

---

## B. MY TEN PRIOR CONDITIONS, VERIFIED AGAINST THE SOURCE

### C1 — "§2's exit sequence is backwards and will be rejected by the broker"

> *Required:* "The order **must** be: cancel → poll to terminal (`pending_cancel` → `canceled`) → sell… one must be written with a confirm-poll, not fire-and-forget. Rewrite §2 and state the two failure branches."

**DISCHARGED IN THE TEXT, and improved on.** §2 now gives six ordered steps with the poll as step 3 and both failure branches stated. The underlying facts check out: `execution/broker.py` has no cancel function of any kind (`grep -n "cancel\|def place_" execution/broker.py` returns only `place_market_buy:67`, `place_trailing_stop:199`, and two comment hits); the only cancel in the repo is `execution/position_tracker.py:271` — the revision corrected my own `:268` to `:271`, correctly. `Position.qty_available` exists in alpaca-py 0.43.4. `data/database.py:421` is the `IS NULL OR = ''` predicate, so §2's "`retry_missing_stops` will **not** re-protect it" is true.

Residual, now C14: §2 has no terminal-rejection branch. `place_market_buy` returns `OrderResult(success=False)` for both a submit failure (`execution/broker.py:96-98`) and, by the same shape, a poll timeout. For a **sell**, those two are not the same event: a timeout with a live order means a retry can sell the position twice and open a short. "Retries every cycle until flat" needs to distinguish them, and the thing that would distinguish them is the `client_order_id` whose format is undefined.

### C2 — "§4's idempotency is not implementable with what §8 deleted"

> *Required:* a `trend_decisions` table with `UNIQUE(month_key)`; a deterministic `client_order_id` re-introduced purely as an idempotency key; `get_order_by_client_order_id` with the not-found branch catching `APIError` narrowly on 404.

**DISCHARGED, and the CH is more accurate than my condition was.** §4.1–4.4 adopt all three. I verified the API surface in the installed package:

```
order methods: ['cancel_order_by_id', 'cancel_orders', 'get_order_by_client_id',
                'get_order_by_id', 'get_orders', 'replace_order_by_id', 'submit_order']
client_order_id in MarketOrderRequest: True
client_order_id in TrailingStopOrderRequest: True
qty_available in Position: True
```

The method is `get_order_by_client_id` — **the CH has it right and I had it wrong last round** (`get_order_by_client_order_id`). Recorded.

§4.4's window claim verified: `place_market_buy` takes `on_submitted` (`execution/broker.py:72`, invoked `:100-102`); `place_trailing_stop` (`:199`) does not; `retry_missing_stops` is called at `core/pipeline.py:104` and `detect_unprotected_positions` at `:117`, both inside `_enforce_stop_coverage` (`:58-157`), which is called once at `:283`. The window is live every cycle, as stated.

**Not discharged: `NN`.** §4.2 writes `captrader-trend-<YYYY-MM>-buy`, `-sell-<NN>` and never says what `NN` is. This is not cosmetic. If `NN` increments per retry, every cycle of §2's escalate-until-flat submits a new identity and §19 criterion 5 ("more than one order per side per month reaching the broker") is tripped by the design's own recovery path. If it does not increment, a sell that the broker *terminally rejected* can never be resubmitted and the position never goes flat. One of those two must be chosen in the text. **C15.**

### C3 — "the consumer list is incomplete, and §3's completeness claim must be withdrawn"

> *Required:* add `core/pipeline.py:438`, `core/pipeline.py:445`, `research/studies/benchmark_comparison.py:70`, `get_daily_stats`. Strike *"the two maps agree."*

**DISCHARGED.** The claim is withdrawn in §3 ("Two maps built by the same method agreeing is not coverage"), and all four appear — the two broker-derived ones correctly relocated to §3.2 rather than listed as scopable. Verified: `core/pipeline.py:438` `current_positions = len(positions)`; `:445` `calculate_ticker_exposure(positions)`; `research/studies/benchmark_comparison.py:70-71` is verbatim the SQL quoted; `data/database.py:638` `get_daily_stats`.

One new consumer the revision still does not have, same family: **`authorizing_change_id()`** (`strategy/phase_gate.py:191`, called at `core/pipeline.py:419`). It reads the same `.execution_authorized` marker that §6 makes per-program, and it is not scoped. With a trend-only marker it will log *"Entries are ENABLED and authorized by CH-038"* over a congressional entry path. **C16.**

### C4 — "§3.1's `calculate_open_position_risks` row mis-locates the fix"

> *Required:* "The exclusion must happen on the `positions` side before heat is computed. Its bite test must assert **both** the heat figure and the absence of that warning."

**DISCHARGED, and the CH reaches a better answer than my condition did.** §3.3 verified line by line: `calculate_open_position_risks` iterates `positions` at `strategy/risk_manager.py:125`; the fallback to `default_stop_pct` is `:131`; the *"The DB has lost track of a position the broker holds"* warning is `:132-136`; the fail-open docstring is `:103-108`. The CH declines to scope it and goes to the config layer instead. §7.6 keeps my warning assertion and names it as the one that bites. I accept the relocation — see C11 for the layer it is relocated to.

### C5 — "§3.1's `get_trades_by_ticker` row states a failure mode that cannot occur"

> *Required:* "Either restate the row as a pin on that invariant or drop it."

**DISCHARGED.** §3.1 removes it from the scoping table and keeps it as a pin, and §7.6 lists the pin. `_PAST_TRADES_QUERY` at `data/database.py:286-296` with `JOIN signals s ON t.signal_id = s.id` at `:291` — INNER, as stated.

### C6 — "§6 omits `core/models.py`, and the omission breaks Step 6 for congressional trades"

> *Required:* "relax to `int | None`, plus a per-row try/except inside `process_closed_positions`… plus a test that a raising trend row still lets a congressional row close."

**DISCHARGED, with the right fix and the right prohibition.** §6.1 verified: `core/models.py:229` is `signal_id: int`; `update_trade_close` runs at `execution/position_tracker.py:602` and the `TradeRecord(...)` constructor at `:604-606`; there is no per-row try/except in the `:587-621` loop; the only guard is `core/pipeline.py:581-587`. §6.1 records that two lenses made "scope `process_closed_positions` to congress" a DECLINE trigger and refuses it. §7.6 carries the mixed-batch test. NVDA is in that batch — confirmed, it is `id 7, status 'stop_placed'`, the only open row.

### C7 — "§6 omits `strategy/phase_gate.py` and CH-038 has no condition-coverage table"

> *Required:* "Reinstate the CH-036 twenty-condition coverage table and land the Architect's per-program `validate_execution_authorization(program)` in this CH's text before the first line of code. I cannot write unit 6 without it."

**PARTIALLY DISCHARGED — the table is there, the wiring is not.** §18 is a complete twenty-row table and only condition 18 is deferred, with a reason. `strategy/phase_gate.py` is in §6's table with `validate_execution_authorization(program)` and condition 17's replacement.

What is still missing is the part I said I could not write without: **where the switch is read.** §6's `core/pipeline.py` row says "**two** ~8-line calls" — the trend exit and the trend entry. It does not list:

- the congressional skip that `docs/project/STORY_MAP.md:551` makes an acceptance criterion — *"The congressional entry path is skipped **before Step 5** when its switch is off, regardless of `execution.enabled`"*;
- the argument change at `core/pipeline.py:394`, which today reads `unauthorized = validate_execution_authorization()`;
- `main.py:157`, the second production call site, which the CH never mentions.

And the two binding documents now disagree about what the three controls are. §18 condition 6 says *"Today's count is **two**… the design keeps two and adds the mutual-exclusion validator as a third."* `STORY_MAP.md:553` says the three are *"`execution.enabled`, the marker's congress attestation line, `programs.congress.enabled`"* — and does not count the validator at all. Those enumerations do not overlap on their third element, and `STORY_MAP:553`'s bite test is keyed to its enumeration. **C17.**

### C8 — "the migration procedure, and the fact that the test suite cannot see it"

> *Required:* "(a) both `SCHEMA` and `_ensure_column_exists` edited in the same commit; (b) a test that runs `init_db()` against a pre-migration fixture…; (c) the live procedure written into the CH."

**DISCHARGED, and the defect is reproduced in the CH's own words.** `tests/conftest.py:52-61` builds `tmp_db` with `conn.executescript(SCHEMA)` at `:59` and never calls `init_db()`; `init_db()` is at `data/database.py:225` and `_ensure_column_exists` at `:216`; the ADD COLUMN path is exercised by exactly one test, `tests/test_politician_seeding.py:41`. All three sub-conditions are in §6.4.

Two corrections to §6.4, one of which is a correction to **my own** prior wording that the revision inherited:

- §6.4 says the `OperationalError` would be *"swallowed by `_enforce_stop_coverage`'s `except` into a `logger.warning`."* That is true of the **traceability** sub-block (`core/pipeline.py:154-155`, `logger.warning("Traceability check failed: %s", e)`) and **false of the coverage sub-block** (`:132-138`), which logs ERROR and sets `halt = True`. I wrote the same imprecision in C8 and it propagated. Corrected on the record.
- §6.4 never names **what performs the ALTER in production**. It is `init_db()` at `main.py:82` (the only other caller is `setup.sh:90`). So step 3's "Restart" *is* the migration, and the procedure should say so, and should verify `trend_decisions` and `idx_trades_program` as well as the column.

### C9 — "the bless path cannot execute under current conditions, and §6 drops `execution` from the hash"

> *Required:* "The CH must say which it is: the override file, an explicit bless step, or a recorded acceptance that the clean snapshot stays stale. Do not leave it to be discovered at merge."

**DISCHARGED — the CH chooses, and chooses correctly.** §6.3 picks the explicit attestation step and rejects the override file for the right reason. Every number re-measured and exact. The mechanism is confirmed at `strategy/drawdown.py:243` — when `hwm > 0` and `equity < hwm` and the hash differs, control reaches `:287-305` and `save_clean_config` is never called.

Two things §6.3 does not carry, both new:

- **Nothing in the suite tests which sections are in the hash.** `tests/test_tinker_lockout.py:80-99` compares two constructed configs and never asserts membership; `strategy_config_json` has **zero** test references. So adding `programs` and forgetting `execution` — precisely what the first draft did — ships 607 green. §7.6 has no hash-membership test. **C18.**
- **The attestation path must be re-invocable, and §19 needs it to be.** Once `programs` is in the hash, the termination clause's *"any P-gate miss sets `programs.trend.enabled: false`"* is itself a hash change, taken in exactly the circumstance (something went wrong) where equity is likely below the HWM — so turning the program **off** leaves the lockout permanently un-blessed. §6.3 describes the attestation as "invoked once at merge." **C13.**

### C10 — "§6's pipeline placement contradicts binding CH-036 condition 4"

> *Required:* "a gate-by-gate table in the CH text. **Entry** gated on `trading_halted`, `execution.enabled`, `validate_execution_authorization`, `programs.trend.enabled`. **Exit** gated on none of them."

**DISCHARGED in substance.** §6.2 strikes the old sentence, restores condition 4, and gives exactly the gate-by-gate table I asked for with step numbers 0.6 and 5.5. The mechanism it cites is right: `trading_halted = True` at `core/pipeline.py:223`, cleared only at `:262`, fails closed at `:264-266`, and is re-set by `_enforce_stop_coverage` at `:283-284`.

But the **placement argument is inverted**, and it governs the one step that opens a position:

> §6.2: "both placed immediately after `_enforce_stop_coverage` (`core/pipeline.py:283-284`)… **Not before it** — opening a position after a cycle has asserted coverage creates a naked window inside a cycle that declared itself clean."

The reason given describes the placement that was **chosen**, and is offered as the reason against the one that was **rejected**. Placing the entry *before* `_enforce_stop_coverage` is what would let the same cycle's `detect_unprotected_positions` see the new position and halt if its stop failed. Placing it *after* is what creates the naked window, and that is where the CH puts it. The real reason the entry must go after `:284` is that `trading_halted` is not final until then — which is a good reason, and the CH does not give it. The consequence it then owes: an entry at `:285` leaves a failed stop undetected until the next scan, which on `schedule.scan_times` is hours. **C19.**

Two further placement facts §6.2 gets wrong by compression:

- "in the same always-runs tier as Steps 6–7 (`:578-601`)" is a property, not a location, and it is **false of Step 5.5**, which the same sentence places there and which the gate table says is gated by four things.
- Position `:285` is **before** `sync_positions_from_alpaca` (`:435`) and before `equity` is used for sizing. §6.2 explicitly forbids reusing Step 5's `equity_for_risk` and its position snapshot. So Step 5.5 must do its own broker position fetch, its own quote for `price` in `floor(allocation_usd / price)`, and its own copy of the `:391-396` gate. That is not "~8 lines."

**Score: 8 of 10 discharged in the text, C7 and C10 partially.** No condition is restated unbindingly and none is ignored.

---

## C. MY DECLINE TRIGGER AND MY TWO HARD REFUSALS

### The DECLINE trigger

> *"On mechanism I would move to DECLINE if this CH acquires any program-shaped condition inside `detect_unprotected_positions`, `_enforce_stop_coverage`, `retry_missing_stops` or `check_stop_orders`, or a `programs.trend.ticker` key."*

**It does not fire — but only on a reading I have to state, because the CH's own text would mislead a later reader into thinking the question never arose.**

`_enforce_stop_coverage` **will be edited** by this CH. It imports `count_untraceable_trades` at `core/pipeline.py:75` and calls it at `:144`, and §3.1 requires that consumer scoped while §17 D1 requires scoped accessors to be **renamed** rather than given a defaulted kwarg. So two lines inside the guard change, to read `count_congress_untraceable_trades`.

My trigger does not fire because it says *condition*, and this is not one: nothing branches on program, the traceability block is explicitly *"Reported, not halted"* (`core/pipeline.py:140-142`), and the property the design rests on — *"Coverage is checked broker-truth against broker-truth… so a wrong DB row cannot hide a naked position"* (`:69-70`) — is untouched. The coverage assertion at `:117-138` acquires nothing.

But **§3.6 says `_enforce_stop_coverage` is "Never touched, under any circumstance"** and that is false as written, and §7.3's invariant — *"the token `program` appears nowhere in `detect_unprotected_positions` or `_enforce_stop_coverage`"* — **would pass vacuously** under D1, because D1's rename puts the token `congress` there, not `program`. The test the CH offers as proof that this never happened would stay green through it happening. That is the `feedback_verify_tests_bite` failure in its purest form, inside the section written to fix it. **C12.**

`programs.trend.ticker`: not present; §6 requires strict Pydantic to reject it and §7.6 tests it. Clean.

### Hard refusal 1 — "I will not discount a single unit for a promise that something is 'simple'"

**Pressed, not violated.** §3.3's *"Five lines; fails at load"* is that promise in its canonical shape, and it is load-bearing: it is the entire argument for a design change that the CH says "makes every input in §3.2 moot." I have not discounted for it. I have priced the honest version, which is larger and in a different layer (§E1, C11).

### Hard refusal 2 — "I will not reprice unit 4 downward for any reason short of an executed paper round trip showing a market sell filling while a full-size trailing stop is open"

**Not fired, and the CH moves the other way.** §2 now agrees with the measurement and adds a second broker primitive. Unit 4 stays at 2.0 and gains the terminal-rejection branch of C14.

---

## D. THE EFFORT RULING — RE-RULED

**19–22 days, point estimate 20.25. BINDING.** Up from 13–16 / 14.5.

I am saying plainly what the brief asks me to say: **it has gone up, by about six days.** The scope was not narrowed — §0.3 and §8 confirm that explicitly and on the record, which is the form my first ruling required — and the revision then *added* work in eleven places. The project's recorded failure is an estimate the invoice contradicted; this is me declining to repeat it in the direction that feels more cooperative.

| # | Unit | Prior | Now | Why it moved |
|---|---|---|---|---|
| 1 | Trend bar fetch + fixture + hand reconciliation | 0.75 | **1.0** | D8 converts greenfield into an extraction on the congressional path's only bar source (`data/market.py:44-88`), plus the `StockBarsRequest` characterization test. Note `fetch_historical_bars` passes **no** `adjustment` kwarg today, so "byte-identical" must be asserted on the serialized request, not the call |
| 2 | `strategy/trend.py` + `et_month_key()` | 0.5 | 0.5 | `core/timeutil.py:19` confirmed; unchanged |
| 3 | Schema + `Program` enum + `trend_decisions` + `create_trade` + `TradeRecord` + migration test | 1.25 | **1.75** | D1's renames and mandatory `program`. **37 `create_trade(` call sites in `tests/` across 6 files** plus `core/pipeline.py:508`, each positional |
| 4 | `cancel_order_by_id` + confirm-poll + `place_market_sell` + reconciler + escalate-until-flat, all-five | 2.0 | 2.0 | Held. Refusal 2 |
| 5 | Measurement scoping, every consumer, bite test + recorded neutering each | 2.5 | 2.5 | Held, and it is light: **five of the seven scoped accessors have zero test references today** (`count_trades_this_week`, `count_untraceable_trades`, `count_completed_cycles`, `get_weekly_trades`, `get_open_position_count` — 0 hits each in `tests/`). Each is a fixture from scratch |
| 6 | Pipeline placement + gates + hash + bless path | 1.5 | **2.5** | +0.5 the implemented attestation path (§6.3); +0.25 the congressional skip (`STORY_MAP:551`) and `authorizing_change_id`; +0.25 Step 5.5's own position sync, quote and gate copy at `:285` |
| 7 | Idempotency state machine + reconcile-on-entry + order key | 1.25 | 1.25 | Held; `NN` must be defined but defining it is free |
| 8 | `ProgramsConfig` Pydantic, `le=5000`, SPY/stop constants | 0.5 | **0.75** | + the mutual-exclusion validator and its sub-models |
| 9 | Condition-17 invariant + repo-root path fix | 0.5 | **0.75** | `validate_execution_authorization(program)` churns 7 test call sites (`tests/test_phase_gate.py:149,159,168,179,187,195,207`) + `main.py:157` + `core/pipeline.py:394` |
| 10 | Alerts, close record, raise-guard, Layer-2 pin | 0.75 | 0.75 | Held |
| 11 | Live smoke + two drills + a real 6-share paper round trip | 1.5 | 1.5 | Held |
| 12 | Live DB migration execution | 0.5 | 0.5 | Held; verified executable |
| 13 | Docs backlog | 1.0 | **1.25** | S14.1 and S14.3 amendments are now also owed (C12, C17) |
| **14** | **`get_trades_since` column list + dashboard repo schema + component + separate deploy** | — | **0.75** | NEW. §3.4 brings it in scope; my first table excluded it as uncosted |
| **15** | **The §7.6 tests that are not consumer-scoping** | — | **1.0** | NEW. Halted-pipeline sell-executes/buy-blocked; failed-cancel escalation with a broker fake that never reaches terminal; mixed-batch `process_closed_positions`; `_place_recovery_stop` restores 25%; and the §7.3 scratch-worktree neutering **run and recorded**, both directions |
| **16** | **Relocating mutual exclusion off the load-time abort (C11) + its restart-loop regression test** | — | **0.5** | NEW |
| **17** | **Amendment §7 P3's detector: `system_events.program` + `severity`, `log_system_event` signature, 20 production call sites, migration** | — | **1.0** | NEW. The gate as written cannot be evaluated against any schema this CH creates |
| | **Total** | **14.5** | **20.25** | |

### What would move it down, and by how much — each requiring an explicit on-the-record strike, not an omission

| Struck explicitly | Δ |
|---|---|
| Amendment §7 P3's program-tagged query, replaced by an artifact that exists | −0.75 |
| The dashboard-repo change (accept unlabelled fills, as the CH already accepts unlabelled positions) | −0.75 |
| The documentation backlog | −1.25 |
| The four missed consumers of C3 | −1.00 |
| The governance work of C7/C9 | −1.50 |
| **Floor with every one of them struck** | **15.0** |

That is the sentence the operator needs: **even striking everything my first ruling said could come off, plus two new items, the number does not return to the midpoint of 13–16.** The revision did not make the work cheaper by discharging the conditions; it made it visible.

---

## E. THE QUESTIONS PUT TO THE PANEL (§20)

### E1 — §3.3's mutual-exclusion validator. Is it really five lines? What does it do to the existing config tests and to `tests/conftest.py`?

**Three answers, and the third is blocking.**

**(a) Is it five lines?** The `@model_validator(mode="after")` body is five to seven lines. What it rests on is not: `ProgramsConfig`, `TrendProgramConfig` and `CongressProgramConfig` as `_StrictModel` subclasses, the field on `CapTraderConfig` (`core/config.py:185-191`), and the `default_factory` without which 67 call sites break. ~25 lines, all of it already inside unit 8. The "five lines" framing is accurate about the validator and misleading about the change, and it is used to carry a design argument.

**(b) What it does to the existing config tests: nothing, and that is the problem.** All 67 `CapTraderConfig(` constructions in `tests/` are zero-argument. With a `default_factory` and both switches defaulting `false` — which `docs/project/STORY_MAP.md:550` already mandates, *"both defaulting to `false`"* — every one stays green, and **the validator can never fire in any of them**, because it only fires when both are true. The only test that exercises it is the one §7.6 names. It is a control that is invisible to 607 tests by construction.

**What it does to `tests/conftest.py`: nothing at all.** `conftest.py` contains no `Config` reference of any kind (grep: zero hits). There is no config fixture in the suite. That is the same shape as the defect I found last round: `conftest` builds a DB and never calls `init_db()`; `conftest` builds no config at all, so nothing central would notice a new required section. A `programs` section written **without** a `default_factory` would be 607 green and a production `sys.exit(1)`. Say `default_factory` in the text.

**(c) It is in the wrong layer, and this is C11.** `load_config` ends every validation failure in `sys.exit(1)` (`core/config.py:240`). `deployment/captrader.service` is `Restart=on-failure`, `RestartSec=30`, `StartLimitIntervalSec=300`, `StartLimitBurst=5` — five restarts in five minutes, then `failed`, and the service stays down. The service being up is not optional right now: CH-032 conditions 3 and 4 keep it running so `position_tracker.py` records NVDA's fill, and the repository has already ruled on exactly this question, in code, in a comment I will quote in full because it is dispositive:

> `strategy/phase_gate.py:141-146` — *"Deliberately NOT a startup abort. CH-032 condition 4 requires the service to stay up until IBP/NVDA/UBS close so position_tracker records their fills; a process that exits on misconfiguration would strand open positions with no reconciliation. The failure mode is therefore 'entries stay off and say so loudly', which is also what Critical Rule 5 (fail safe, not fail open) asks for: the safe direction here is not trading, not crashing."*

CH-038 §3.3 proposes a startup abort on a misconfiguration. It calls it "free today." It is not free; it is the only control in the design that can take the service down, and it takes it down by the mechanism the repo wrote that comment to forbid.

And the amendment **relies** on the abort: §7a switch-off condition 5 says *"The congressional program is re-opened — the mutual-exclusion validator (CH-038 §3.3) makes this mechanical, not a judgement."* It is not mechanical. It is a crash loop ending in `failed`.

**Is the trade right?** The *principle* is right — disjoint in time is a stronger statement than attribution, and I prefer it. The *claim* is overstated and the *layer* is wrong:

- Overstated: §3.3 says it "makes every input in §3.2 moot" and then, two paragraphs later, "It does **not** fix the account-level equity series." The equity series **is** §3.2's third row. It moots two of three, not three of three. Say two.
- Wrong layer: it belongs where CH-033 already put the equivalent decision — at `core/pipeline.py:391-396`, as a reason string in `entries_blocked`, loud every cycle, with the service up. That is C11.

### E2 — §17 D2, the exit never NULLs `alpaca_stop_order_id`. Does the reasoning hold, and is escalate-until-flat implementable as described?

**The reasoning holds, and it holds for the reason D2 gives, which I had not stated in full.** Verified: `retry_missing_stops` is called at `core/pipeline.py:104` and `detect_unprotected_positions` at `:117` — both inside `_enforce_stop_coverage`, `:58-157`, invoked once per cycle at `:283`. A NULLed row therefore does not wait for a crash; it is re-protected at `:104` of the very next cycle, on a position mid-exit, and `_place_recovery_stop` reads `trade["trailing_stop_pct"]` straight off the row (`execution/position_tracker.py:501-507`) and `place_trailing_stop` applies no clamp (`execution/broker.py:214-220` passes `trail_percent` through untouched), so it would place a **fresh 25% stop** on the position we are selling. The TE's step 2 would have made the two paths fight monthly. D2 is right and I am glad it was written down.

**What D2 costs, and does not state.** With the stop id retained, the row asserts protection it does not have for the whole interval between a successful cancel and a filled sell. `get_trades_missing_stops` (`data/database.py:421`) is blind to it by construction. So for that interval the only recovery path in the system is the program's own retry — there is no guard behind it. The CH frames this as a feature ("the halt is the guard working"); the honest framing is that D2 trades *a guard that fights the exit every cycle* for *a guard that cannot see the exit at all*, and takes that trade knowingly. Put that sentence in §17 D2.

**Is escalate-until-flat implementable as described?** Almost. Two gaps, both C14/C15:

1. **No terminal-rejection branch.** "Retries every cycle until flat" with no distinction between *submit failed* (retry is correct) and *submitted, poll timed out, order may be live* (retry sells twice and opens a short) is not implementable without the second branch. `place_market_buy` collapses both into `OrderResult(success=False)` (`execution/broker.py:96-98`); `place_market_sell` must not copy that shape.
2. **`NN` is undefined**, and it is the only thing that makes the retry safe. See C15.

With those two specified, yes — implementable, and placed at Step 0.6 it runs through the halt as §6.2 requires.

### E3 — §17 D3, `TREND_STOP_PCT = 25.0` as a module constant. Accept or press.

**I accept the mechanism and withdraw `Field(ge=25.0, le=30.0)`. I press on one point, with a fix that fires nobody's trigger.**

The precedent is exactly on point and I verified it reads as quoted — `strategy/risk_manager.py:18-22`:

> *"this is a specification bound, not an operator dial. Exposing it in config.yaml would create a tinker surface on the exact parameter the 2026-08-01 strategy review ruled must not be loosened, and would change the strategy config hash."*

A bounded Pydantic field is still a dial Pydantic will accept a new value for, and `RiskConfig.trailing_stop_pct` is the object lesson: it carries `ge=5.0, le=30.0` at `core/config.py:99` *and* a model-validator at `:103-125` clamping it to 15–20, i.e. two bounds on one dial, which is what you get when a band lives in config. The TE is right.

**Where I press.** `docs/project/VISION.md:86` — a source-of-truth document, and by CLAUDE.md the documents win over a CH — says the program *"carries a **server-side trailing stop of 25–30%**."* 25.0 is inside the band, so there is no conflict on the number; but VISION states the governed object as a **band**, and D3 removes the band from code entirely, replacing it with a bare float. My original `Field(ge=25.0, le=30.0)` existed to put VISION's band *in code*, not to create a dial.

**The resolution that satisfies both and fires nobody's DECLINE trigger:** keep `TREND_STOP_PCT = 25.0` a module constant in `strategy/trend.py`, and add immediately beneath it a module-level bound with a test —

```python
TREND_STOP_PCT = 25.0
assert 25.0 <= TREND_STOP_PCT <= 30.0, "VISION §5 Amendment A2 band"
```

— so the band is in code, governed by git and the all-five perimeter, with no config key for Pydantic to accept a new value for. The TE's trigger fires on a `programs.trend.stop_pct` key; it does not fire on a constant with an assertion. **Accepted with that addition. I do not press further and I do not join the Reviewer's 30%** — §14's re-derivation that "~6pp prices a 30% stop" and 25% lands at 0–4pp is the argument, and it was written after the dissent.

### E4 — §17 D1. Verify the SQLite behaviour claim and the §6.4 migration procedure.

**The SQLite claim is TRUE. Executed against the venv's sqlite3, which reports 3.50.4 — the exact version the CH names:**

```
sqlite3 runtime version: 3.50.4
rows after ALTER: [(1,'NVDA','congress'), (2,'IBP','congress')]
PRAGMA table_info: ('program','TEXT', notnull=1, dflt="'congress'")
omitted-program insert -> ('SPY','congress')
NULL insert rejected: IntegrityError NOT NULL constraint failed: trades.program
```

A constant `NOT NULL DEFAULT` populates pre-existing rows in the single `ALTER`. Explicit NULL is rejected. **And an INSERT that omits the column silently gets `'congress'`** — so the Reviewer's fail-open surface is real at the SQL layer and is closed only by the Python side. D1's reconciliation is therefore sound in structure: the SQL default is what makes the migration atomic, the Python mandate is what closes the hole, and nobody could see both halves because the lenses were independent.

**But the Python half as specified is not literally implementable.** D1 says *"a required positional in `create_trade`."* `create_trade`'s signature ends `prompt_version: str | None = None` (`data/database.py:364`). You cannot append a required positional after a defaulted parameter. Inserting `program` *before* `prompt_version` silently re-binds every positional call — and `tests/test_post_trade_reflection.py:119` passes `"v1"` positionally as the 8th argument, so it would bind `"v1"` to `program` and the test would still pass type-checking. The implementable form is **keyword-only and required**:

```python
def create_trade(signal_id, claude_log_id, ticker, quantity, entry_price,
                 trailing_stop_pct, stop_price, prompt_version=None,
                 *, program: Program) -> int:
```

Say "keyword-only and required," not "positional." Thirty-seven test call sites, all keyword-additive from there. **C20.**

**§6.4's procedure, verified against the live database:**

| §6.4 claim | Measured |
|---|---|
| `SELECT COUNT(*) FROM trades WHERE program='congress'` = **8** | 8 rows exist; all would read `'congress'` ✓ |
| `count_completed_cycles()` = **7**, unchanged | 7 ✓ (panel's 6 was stale; UBS closed 2026-09-24 ✓, IBP 2026-09-09 ✓) |
| NVDA still reconciles | `id 7, status 'stop_placed', trailing_stop_pct 15.0, stop id 00000000…` — the only open row ✓ |
| `journal_mode=wal`, so `VACUUM INTO`/`.backup` not `cp` | `PRAGMA journal_mode` → `wal` ✓ |
| No `program` column today | cols = `id, signal_id, claude_log_id, ticker, side, quantity, entry_price, fill_price, trailing_stop_pct, stop_price, status, alpaca_order_id, alpaca_stop_order_id, prompt_version, opened_at, closed_at, close_price, realized_pnl, created_at` ✓ |
| No `trend_decisions` table | `sqlite_master` LIKE '%trend%' → `[]` ✓ |

**Executable as written**, with the two additions in C8 above: name `main.py:82` as the thing that performs the ALTER, and verify the table and the index, not only the column.

### E5 — §6.4's live migration and §7's bite tests: executable as written? Name any step that is not.

Executable: §6.4 steps 1–3 (with C8's additions); §6.4(a) and (b); §7.1 as rewritten, including its effectiveness proof — `GATE_B_REQUIRED = 1` at `scripts/push_state.py:46`, `completed = count_completed_cycles()` at `:143`, `passed = completed >= GATE_B_REQUIRED` at `:145`, live `completed = 7`, so asserting the integer rather than the boolean is the correct repair; §7.2 with the `EXECUTION_AUTHORIZATION_FILE` monkeypatch; §7.5's drills, given the `CAPTRADER_TREND_FAULT` scaffolding; §7.7's fixture.

**Not executable as written:**

1. **Amendment §7, P3.** Its durable artifact is `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')`. Measured: `system_events` is `(id, event_type, details, created_at)`. There is no `program` column and no `severity` column, `log_system_event(event_type, details)` (`data/database.py:237-243`) can set neither, and there are **20 production call sites**. CH-038's new-code table creates `program` on `trades` only. §18 declares condition 16 *"Discharged in the same change set as this revision."* It is not: the discharge installed a gate whose detector does not exist. This is the CH-035 shape — *"condition 6 said the bar caches were backed up"* — reproduced inside the document rewritten to end that shape, and found the same way, by trying to run the claim instead of citing it. **C21.**

2. **§7.3's source-level invariant does not bite under §17 D1.** It asserts the token `program` is absent from `detect_unprotected_positions` and `_enforce_stop_coverage`. D1's rename puts `count_congress_untraceable_trades` at `core/pipeline.py:75` and `:144`, inside `_enforce_stop_coverage` — token `congress`, not `program`. The invariant stays green through the one edit this CH actually makes to that function, and would also stay green if a later CH wrote `if trade["congress"]:` into the detector. **C12.**

3. **§7.6's `research/studies/benchmark_comparison.py` row needs a step the CH does not state.** `DB = REPO / "captrader.db"` is a module constant at `:39` and `:67` opens it `mode=ro`, so the test must monkeypatch `benchmark_comparison.DB`. `research/` is an importable package (`research/__init__.py`, `research/studies/__init__.py` both present) and none of `tests/test_research_isolation.py`'s three invariants forbids `tests/` importing it — the forbidden directions are production→research and research→live-pipeline. So it is writable; say how.

4. **§7.6 has no hash-membership test**, and nothing in the suite has one. See C18.

5. **§6.4(b)'s pre-migration-fixture test has no fixture to build on.** `tests/conftest.py` offers only `tmp_db`, which is post-SCHEMA by construction. The only precedent is `tests/test_politician_seeding.py:41`. Name it.

---

## F. NEW BLOCKING CONDITIONS

**C11 — Move the mutual-exclusion check off the load-time abort.** A `model_validator` reaches `sys.exit(1)` (`core/config.py:240`) and the unit is `Restart=on-failure` / `StartLimitBurst=5` → `failed`, with NVDA's reconciliation as collateral, against `strategy/phase_gate.py:141-146` and CH-032 condition 4. Implement it as a reason string in `entries_blocked` at `core/pipeline.py:391-396`, loud every cycle, service up. Regression test: a config with both programs enabled starts the service and blocks both entry paths. Amend §7a condition 5, which currently calls the abort "mechanical."

**C12 — Resolve §3.6 against §3.1/D1, and make §7.3's invariant bite.** `_enforce_stop_coverage` (`core/pipeline.py:58-157`) will be edited at `:75` and `:144`. Either state that plainly in §3.6 and say why it is not a program-shaped condition, or scope `count_untraceable_trades` inside `data/database.py` without a rename and say that the rename rule has one exception and why. The §7.3 invariant must cover both `program` and `congress`, or be restated as an invariant over the detector's branch conditions.

**C13 — The §6.3 attestation path must be re-invocable, and §19's termination clause must name it.** Once `programs` is in the hash, setting `programs.trend.enabled: false` under a P-gate miss is itself a hash change taken while equity is below the HWM, which leaves the lockout permanently un-blessed. State that turning the program off is an attested act, that the direction is conservative and so permitted by VISION §7's directional rule.

**C14 — `place_market_sell` must distinguish submit-failure from poll-timeout.** `place_market_buy` collapses both into `OrderResult(success=False)` (`execution/broker.py:96-98`). For the one destructive call in the system, a retry on the wrong branch sells twice and opens a short.

**C15 — Define `NN` in `captrader-trend-<YYYY-MM>-sell-<NN>`.** Whether it increments decides whether §2's escalate-until-flat satisfies or violates §19's falsification criterion 5. State it, and state what happens to the identity after a terminal broker rejection.

**C16 — Scope `authorizing_change_id()` (`strategy/phase_gate.py:191`, called `core/pipeline.py:419`) per program**, or state in the text that it is deliberately unscoped and that a trend-only marker will be logged as authorizing congressional entries.

**C17 — Reconcile the control enumerations.** §18 condition 6 and `docs/project/STORY_MAP.md:553` name different third controls. Pick one, state it in both, and key the bite test to it.

**C18 — Add a hash-membership test.** Assert that `strategy_config_json()` contains exactly `{technical, risk, congress, claude, programs, execution}`. Nothing in the suite tests this; `strategy_config_json` has zero test references; the first draft's omission of `execution` would have shipped 607 green.

**C19 — Give the real reason for Step 5.5's placement and pay its cost.** The reason is that `trading_halted` is not final until `core/pipeline.py:284`. The cost is that a failed trend stop is then invisible until the next scan; either re-assert coverage after the entry, or state the exposure window in hours.

**C20 — `program` in `create_trade` is keyword-only and required, not positional.** `prompt_version: str | None = None` at `data/database.py:364` makes a trailing required positional impossible, and inserting before it silently re-binds `tests/test_post_trade_reflection.py:119`.

**C21 — Amendment §7 P3 must name an artifact that exists.** Either add `program` and `severity` to `system_events` with the `log_system_event` signature change across 20 call sites and a migration (priced at 1.0 day, unit 17), or rewrite P3's artifact. A gate whose detector does not exist is the thing CH-038 §19 and `FINAL_RETROSPECTIVE` §7 exist to prevent.

**C22 — Amend `docs/project/STORY_MAP.md` S14.1 and S14.3 in the same change set as the implementation CH.** S14.1:524 binds *"`data/market.py::fetch_historical_bars` is **not modified**"* and *"a **new trend-only function**"*, both of which §17 D8 reverses; S14.3 contains no mutual-exclusion validator, which Critical Rule 6 requires before it is built. The revision edited S14.2 and left both standing.

---

## G. ERRORS OF FACT

| # | Where | CH's claim | Actual |
|---|---|---|---|
| 1 | §3.6, §7.3 | `_enforce_stop_coverage` "Never touched, under any circumstance"; the token `program` appears nowhere in it | It imports `count_untraceable_trades` at `core/pipeline.py:75` and calls it at `:144`, both inside `:58-157`; §3.1 + D1 require both lines edited |
| 2 | §3.3 | the validator "makes every input in §3.2 moot" | It moots two of three. §3.2's third row is the account-level equity series, which §3.3 itself then says it does not fix |
| 3 | §3.3 | "Five lines; fails at load" | Five lines of validator on ~25 lines of model; and "fails at load" is `sys.exit(1)` into a `Restart=on-failure` loop (C11) |
| 4 | §6.2 | "**Not before it** — opening a position after a cycle has asserted coverage creates a naked window inside a cycle that declared itself clean" | The reason describes the placement chosen, offered against the one rejected. Inverted |
| 5 | §6.2 | both steps "in the same always-runs tier as Steps 6–7 (`:578-601`)" | True of Step 0.6; false of Step 5.5, which the same gate table gates four ways. Steps 6–7 are at `:577-602` |
| 6 | §6.4 | the `OperationalError` is "swallowed… into a `logger.warning`" | True of the traceability block (`core/pipeline.py:154-155`); false of the coverage block (`:132-138`), which logs ERROR and halts. **This error is inherited from my own C8** |
| 7 | §17 D1 | `program` is "a required positional in `create_trade`" | Not implementable: `prompt_version: str \| None = None` at `data/database.py:364`. Keyword-only required is the implementable form |
| 8 | §18 cond. 16 | amendment §7 "Discharged in the same change set as this revision" | P3's artifact queries `system_events.program` and `.severity`; `system_events` is `(id, event_type, details, created_at)` |
| 9 | §18 cond. 6 vs `STORY_MAP:553` | the three controls | The two binding documents name different third elements |
| 10 | §3.1 removed-rows bullet | "`core/pipeline.py:440` `calculate_open_position_risks`" | The call opens at `:439`; `:440` is its argument line. **I flagged this last round as cosmetic error #14 and the revision did not correct it** |
| 11 | §2, §3.4 | "the query matches only `alpaca_stop_order_id IS NULL OR = ''` (`data/database.py:409`)" | `:409` is the `def`; the predicate is `:421`. (My own `:415-418` was also wrong.) Same pattern, all benign, at §5's `:981` → SQL at `:985-986`, §10 Q2's `:600` → `JOIN` at `:601`, §3.1's `:638` → trades query at `:650-653` |

**Citations the revision corrected, and corrected correctly:** `_enforce_stop_coverage` called at `core/pipeline.py:283` not `:279` — **verified correct**. `count_completed_cycles() = 7` not 6 — **verified, 7**. The only cancel is `execution/position_tracker.py:271` not `:268` — **verified, :271**; the revision fixed my error. `get_order_by_client_id` not `get_order_by_client_order_id` — **verified, the CH is right and I was wrong**.

**Checked and correct, each against the source or executed:** `docs/RISK_RESEARCH.md:28` and `:91` (both verbatim, including "7–25%" and "Consider *tightening*, not loosening" — §9's correction of the first draft's backwards citation is right and is the best paragraph in the CH); `docs/project/VISION.md:86`; `config.yaml:71`; `.execution_authorized` absent; `strategy/risk_manager.py:21-22`, `:103-108`, `:125`, `:132-136`; `core/models.py:177`, `:229`; `execution/broker.py:72`, `:100-102`, `:199`; `execution/position_tracker.py:31`, `:150-153`, `:271`, `:296`, `:498-510`, `:580`, `:602`, `:604-606`; `core/pipeline.py:58`, `:104`, `:117`, `:144`, `:223`, `:226-227`, `:264-266`, `:283-284`, `:391-396`, `:437`, `:438`, `:445`, `:578-601`, `:581-587`; `data/database.py:216`, `:225`, `:286-296`, `:409/421`, `:638`, `:953`, `:963`, `:971-972`, `:981`; `ai/weekly_reflection.py:88`, `:91`; `ai/reflection.py:32`; `ai/post_trade_reflection.py:29`, `:34-38`; `scripts/push_state.py:46`, `:110`, `:143`, `:145`; `research/studies/benchmark_comparison.py:70`; `dashboard/lib/state.ts:34` (non-strict `z.object`); `tests/conftest.py:52-61`, `:59`; `tests/test_phase_gate.py:200`, `:207`; `strategy/phase_gate.py:148`, `:156`; `strategy/drawdown.py:243`, `:287-305`; `core/timeutil.py:19`; `data/market.py:44-88`.

---

## H. WHAT WOULD CHANGE MY MIND

> *"My ruling is 19–22 days, point 20.25, and it is up from 14.5 because the scope grew, not because I am negotiating. It falls, and I will re-rule it, only on explicit on-the-record strikes, each priced in §D's second table — the P3 detector (−0.75), the dashboard change (−0.75), the documentation backlog (−1.25), the four missed consumers (−1.00), the governance work of C7/C9 (−1.50) — and the floor with every one of them struck is 15.0, not 13. I will not discount a unit for a promise that something is simple; §3.3's 'five lines' is that promise and it is how a startup abort got into a service that must not abort. I will not reprice unit 4 downward short of an executed paper round trip showing a market sell filling while a full-size trailing stop is open, and the CH now agrees with me that it cannot.*
>
> *On mechanism my trigger is unchanged and still has not fired: I move to DECLINE if a program-shaped **condition** — something that branches — appears inside `detect_unprotected_positions`, `_enforce_stop_coverage`, `retry_missing_stops` or `check_stop_orders`, or if a `programs.trend.ticker` key appears. A renamed accessor at `core/pipeline.py:75` and `:144` is not that, and I have said so on the record so that nobody can later cite my authorization as having blessed an edit I think the CH should simply admit to.*
>
> *Three things would move me to DECLINE that are not in my original trigger. First, if C21 is discharged by deleting P3 rather than by making it checkable — the gate exists because this project's eleven instrument defects were all found by someone trying to use a claim instead of citing it, and a gate you delete when it turns out to be unmeasurable is worse than no gate. Second, if C11 is answered by keeping the load-time `sys.exit(1)` and accepting the crash loop; `strategy/phase_gate.py:141-146` already decided that question in this repository's own code and NVDA is still open. Third, if C22 is answered by building D8 against a Story Map that forbids it, on the reasoning that the CH supersedes the spec — it does not, CLAUDE.md says the documents win, and the one thing worse than an unamended spec is a precedent that a CH may quietly outrank one.*
>
> *And one thing would move me toward a cleaner AUTHORIZE with a lower number: an executed spike, on the live paper service, of the §2 six-step sequence against NVDA's existing 15% stop — cancel, poll to terminal, assert `qty_available`, and stop short of the sell. That is an afternoon, it retires the largest remaining unknown in unit 4, and it is the only kind of evidence I have said I would reprice on."*

**Baseline for the record: `607 passed, 1 xfailed`, unchanged, at `8c2620f`. No repository file was modified.**

---

# 🔍 Reviewer lens — CH-038 revision (commit `8c2620f`), recorded verbatim

---

## A. VERDICT

**AUTHORIZE WITH CONDITIONS.**

Neither of my DECLINE triggers fires. Both were tested against the revised text *and* against `config.yaml`, `strategy/risk_manager.py` and `core/pipeline.py`, and both are clean.

My unconditional-AUTHORIZE bar is **not met**, and it misses on exactly one clause — the neutering half of the bite-test requirement. All seven of the named conditions (R1–R5, R7, R9) are discharged in the text, and §3 is now a risk-engine-input map rather than a trade-table map, including one bucket (§3.5) I did not have.

What holds the verdict at conditions is not the old list. It is four new findings, and three of them are the same class as last round's §5 defect — **the design protects a boundary and abandons the mechanism that boundary depends on**:

- amendment §7's P3 gate is a SQL query against two columns that do not exist and that this CH does not create (R15);
- §3.3's mutual-exclusion validator is fatal at config load, and the one operation §7a anticipates (re-enabling congress) therefore kills the service and with it the trend program's only exit (R16);
- §17 D1's "rename the accessors" convention **defeats** §7.3's source-level invariant on the one guard where a program filter genuinely lands (R18);
- the design silently redefines what `execution.enabled: false` means, and says so nowhere (R17).

This revision is substantially better than what it replaces. Every one of my fourteen conditions was engaged rather than deflected, two of them were overruled with reasons I partly accept, and the lead found defects the panel did not. That is the opposite of the failure mode §11 warns about. It is still not done.

---

## B. My fourteen prior conditions, verified against source

Each verified against the working tree at `8c2620f`, not against the CH's claim.

### R1 — "Restore condition 4; bite-test that a halted pipeline still executes an IN→OUT sell and still blocks an OUT→IN buy."
**DISCHARGED IN THE TEXT.** §6.2 strikes the sentence explicitly, names it as a reversal of binding condition 4, gives the step numbers (0.6 / 5.5) and the seven-row gate table, and §7.6 carries the test. Re-verified the mechanism myself: `trading_halted = True` at `core/pipeline.py:223`; fail-closed on any broker exception at `:264-266`; set by `_enforce_stop_coverage` returning True at `:283-284`. CH-036 condition 4 is at `docs/CHANGE_HYPOTHESIS.md:2083` and reads as I quoted it. The CH's correction that the call site is **`:283`, not `:279`**, is right — I checked, and the panel file is wrong.

### R2 — "Amend §3 to a risk-engine-input map, not a trade-table map, and rule on each."
**DISCHARGED IN THE TEXT.** §3.2 contains all three, with my citations and the right ones: `core/pipeline.py:438` → `check_max_positions` (`strategy/risk_manager.py:259`); `:445` `calculate_ticker_exposure`; `:226-227` → `check_drawdown_level` and `equity_hwm` (`strategy/drawdown.py:40`). All four line numbers verified. The "rule on each" half is discharged by §3.3's validator — which is itself the subject of R16 below.

### R3 — "§3.1's heat line is false, and scoping makes it worse. Correct or strike the line, and state the chosen fix."
**DISCHARGED, AND CORRECTLY.** §3.3 states the line was false, that acting on it "would make the system worse," names the fallback to `default_stop_pct` = 15.0, cites the docstring's own fail-open framing, and names the permanent false warning. Verified: `strategy/risk_manager.py:125` iterates `positions`; `:131` is the fallback; `:132-136` is the warning; `:103-108` is the docstring. Exact.

### R4 — "Before the first order: freeze a pre-trend equity/HWM baseline and stamp the contamination date into `BENCHMARK_COMPARISON.md`."
**DISCHARGED IN THE TEXT.** §5.1 carries the finding in the form I wrote it, and `docs/BENCHMARK_COMPARISON.md` now opens with a contamination-boundary block that records `equity_hwm = 120,811.24` and `count_completed_cycles() = 7` as the pre-trend baseline and pre-commits the stamp. I verified both numbers directly against the live database: `equity_hwm` = `120811.24`, closed-with-realized-P&L rows = **7**, total rows = **8**, NVDA open at `stop_placed`, UBS closed `2026-09-24`. The freeze itself is deferred, but deferred *by its own terms* — there is nothing to freeze until an order exists. Accept.

### R5 — "§2's congress row is false in the present tense… say plainly that it turns that gate on, and discharge condition 6."
**DISCHARGED.** §2 carries the correction explicitly and attributes it. Re-verified: `grep -c programs config.yaml` → **0**, `core/config.py` → **0**; the only gate is `core/pipeline.py:391-396`. §18 row 6 discharges condition 6 rather than demoting it.

### R6 — "Replace 'before a single trend order is ever placed' with a code-level precondition plus a git-ancestor check."
**HALF DISCHARGED, HALF RESTATED WITHOUT BINDING.** The no-default-parameter half is a real mechanism — omission is a `TypeError`, which executes. The git-ancestor half ("Not a promise — a check") names **no executor**: no CI job, no test, no merge hook. "It is a check" is the same sentence shape as "the bar caches were backed up." See R24.

### R7 — "Decide the schema question in the CH and test it."
**DISCHARGED.** §3.7 decides it: `signal_id = NULL`, never a fabricated `signals` row. Verified the consequence myself: `_PAST_TRADES_QUERY` (`data/database.py:286-296`) is `JOIN signals` at `:291`, and `get_trade_with_context` is `JOIN signals` at `:601`. Both exclude a NULL-`signal_id` row by construction. §6 relaxes `TradeRecord.signal_id` and §7.6 pins the join.

### R8 — "`program` must be NOT NULL with no default."
**OVERRULED BY §17 D1, with a reason that is partly right and incompletely stated.** See F.4 — the full answer is there, including the fact that SQLite makes my phrasing literally un-implementable and the CH never says so.

### R9 — "The trend exit is invisible to the close path… CH-036 condition 10 requires the program write its own close record; CH-038 omits it."
**DISCHARGED.** §3.5 is a whole new bucket and §2 step 6 carries the close record. Verified: `check_stop_orders` appends only on `OrderStatus.FILLED` (`execution/position_tracker.py:563`); `process_closed_positions` (`:580`) is fed only from there; `reconcile_positions` logs *"Trade in DB but not in Alpaca"* at `:150-153`.

### R10 — "State the retry-until-cancelled path and bite-test a failed cancel; `broker.py` has no cancel function."
**DISCHARGED, AND IMPROVED ON.** §2 inverts the sequence to cancel → poll-to-terminal → assert `qty_available` → sell, and grounds the ordering in a live measurement (`qty_available = 0` with a full-size stop) rather than in preference. Both failure branches are stated. Verified: `execution/broker.py`'s only order calls are `place_market_buy` (`:67`), `place_trailing_stop` (`:199`), `execute_trade` (`:237`) — no cancel; the only cancel in the repo is `execution/position_tracker.py:271` behind `CAPTRADER_RECONCILER_CANCEL_ORPHANS` (`:226`); `ORPHAN_AGE_THRESHOLD_MINUTES = 30` at `:31`.

### R11 — "Pick 25 or 30; bound it in strict Pydantic; state explicitly that `config.risk.trailing_stop_pct` may not be widened."
**TWO THIRDS DISCHARGED, ONE THIRD OVERRULED, AND INCOMPLETE ACROSS DOCUMENTS.**
- Single number: **discharged** (25%).
- "May not be widened": **discharged and verified live** — `config.risk.trailing_stop_pct` = 15.0, `max_open_positions` = 5, `max_trades_per_week` = 3, `max_portfolio_heat_pct` = 10.0, `MIN/MAX_TRAILING_STOP_PCT` = 15.0/20.0, config hash `d9554cb5118753fd`. Nothing touched.
- Strict Pydantic bound: **overruled** by §17 D3. See F.3.
- **Incomplete:** `docs/project/VISION.md:86` — which CLAUDE.md says wins on precedence — **still says "25–30%"**. §14 claims the erroneous phrasing was corrected in three places and does not list VISION. See R21.

### R12 — "Add one bite test each for `count_untraceable_trades`, `get_trades_by_ticker`, `get_weekly_trades`, `get_open_position_count`, and show each neutering is itself effective."
**COVERAGE DISCHARGED; EFFECTIVENESS NOT.** §7.6 is a fifteen-row table and the coverage is there. `get_trades_by_ticker` is correctly converted from a bite test to a pin, on reasoning I verified. But §7.6's preamble asserts "each shown red under a neutering shown effective" and then **specifies a neutering for none of the fifteen rows**. Only §7.1 and §7.3 name the neutering and the effectiveness proof. A preamble is not a specification. This is the clause my AUTHORIZE bar fails on.

### R13 — "A condition-coverage table for all twenty CH-036 conditions. Condition 17 is a scheduled suite failure."
**DISCHARGED.** §18 is a twenty-row table and I checked every row against the verbatim list at `docs/CHANGE_HYPOTHESIS.md:2080-2099`. The abbreviations are faithful. Condition 17's scheduled-failure point is picked up explicitly, including that the replacement must be repo-root-resolved — verified, `EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")` at `strategy/phase_gate.py:148` is CWD-relative, and `tests/test_phase_gate.py:200-207` is the test I named. Two accuracy gaps in the table itself, in H below.

### R14 — "Rows 2 and 12 are disposed of nowhere."
**DISCHARGED.** §3.7 disposes of both, row 2 by a schema decision rather than an assumption.

---

## C. My unconditional-AUTHORIZE condition, checked precisely

> *"if R1, R2, R3, R4, R5, R7 and R9 are discharged in the CH text — not deferred to implementation — with the amended §3 showing every risk-engine input rather than every trade-table reader, and each of the four remaining scoped consumers carrying its own bite test shown red under an effective neutering."*

| clause | met? |
|---|---|
| R1 discharged in text | **yes** |
| R2 discharged in text | **yes** |
| R3 discharged in text | **yes** |
| R4 discharged in text | **yes** |
| R5 discharged in text | **yes** |
| R7 discharged in text | **yes** |
| R9 discharged in text | **yes** |
| §3 as a risk-engine-input map | **yes** — and it found `process_closed_positions`/§3.5, which I missed |
| four scoped consumers, each with its own bite test | **three yes, one correctly converted to a pin** |
| each shown red under an **effective neutering** | **no — no neutering is specified for any of the four** |

**The bar is not met.** It fails on one clause and one clause only. I am not going to wave it through on nine of ten, because the clause it fails on is the one `feedback_verify_tests_bite` exists for, and because §7.3 of this very CH is the lead discovering that three of its own five bite tests could not go red. A CH that names that defect in its own §7 and then ships thirteen assertions with no neutering named has learned the sentence and not the lesson.

**What closes it:** R19. It is cheap — one column in the §7.6 table.

---

## D. My two DECLINE triggers, verified

### Trigger 1 — "if the response to R2 or R3 is to widen `config.risk.trailing_stop_pct`, raise `max_open_positions`, or otherwise re-tune an account-wide risk dial."

**DOES NOT FIRE.** Verified three ways:
- Live config, loaded through `load_config`: `trailing_stop_pct` **15.0**, `max_open_positions` **5**, `max_trades_per_week` **3**, `max_portfolio_heat_pct` **10.0**. Hash `d9554cb5118753fd`, unchanged from CH-036.
- Source: `MIN_TRAILING_STOP_PCT = 15.0`, `MAX_TRAILING_STOP_PCT = 20.0` at `strategy/risk_manager.py:21-22`, with the comment intact.
- Text: §9 enumerates all three as untouched, §7.6 tests that `resolve_stop_pct` still clamps the congressional path to 15–20.

The filing audit is clean: `git diff master...HEAD --name-only` → four files, all under `docs/`; working tree empty; `.execution_authorized` absent in both this worktree and the main tree; no `programs:` key; `execution.enabled` **False**; 608 tests collect, consistent with the claimed 607 + 1 xfail.

### Trigger 2 — "if §6's *'skipped whenever `trading_halted` is set'* survives into the design."

**DOES NOT FIRE.** The sentence is struck in §6.2, by name, with the reversal attributed, and replaced with a gate table in which all three paths to `trading_halted` — drawdown, fail-closed-on-exception, `_enforce_stop_coverage` — are marked **does not gate** for the exit and **gates** for the entry. No code exists to contradict it.

---

## E. My carried test, applied: *"no guard is modified" is not "no guard's behaviour changes."*

The CH adopts the test by name in §1 and asks to be judged on it. Traced through each guard, including the new states.

**`detect_unprotected_positions` — behaviour unchanged.** Re-verified `execution/position_tracker.py:296-341`: `client.get_all_positions()` at `:314` against `fetch_open_stop_orders(client)` at `:319`, coverage compared at `:327`, no DB read anywhere. A stopped trend position satisfies it with no code change. §3.6's claim holds for this function.

**`_enforce_stop_coverage` — BEHAVIOUR CHANGES, and the CH says it does not.** §3.6 lists it under *"Never touched, under any circumstance."* That is **false as written**, and the CH's own §7.6 says so three sections later. `count_untraceable_trades()` is called at `core/pipeline.py:144`, which is **inside** `_enforce_stop_coverage` (`:58`–`:157`). §3.1 scopes that function. After the change, the guard emits the Critical-Rule-3 ERROR and the `untraceable_trades` system event for congressional rows only. The halt decision is unaffected — `halt` is fixed by `:138` and the traceability block at `:143-155` never touches it — so there is no *safety* regression. But a guard's observable output changes, "never touched under any circumstance" is not true, and §7.6's own row for this consumer says *"`_enforce_stop_coverage`'s traceability path is exercised."* Fix the sentence, not the code.

**The same change defeats the test written to catch it — R18.** §7.3's replacement invariant is *"the token `program` appears nowhere in `detect_unprotected_positions` or `_enforce_stop_coverage`."* §17 D1 rules that scoped accessors are **renamed** (`count_congress_untraceable_trades`), never given a kwarg. Under that convention the scoped call inside the guard reads `count_congress_untraceable_trades()` and **the token `program` does not appear**. The invariant passes, green, on the one guard where a program-shaped filter genuinely lands. Two rulings written in different sections, each defensible alone, that cancel each other. No lens could have seen this — D1 and §7.3 were decided independently.

**`retry_missing_stops` — behaviour unchanged, and deliberately so.** Verified `data/database.py:409-425`: matches only `alpaca_stop_order_id IS NULL OR = ''`. A trend row carrying its stop id never matches. §3.4's reasoning is right and its *better* reason — `_place_recovery_stop` reads `trade["trailing_stop_pct"]` unclamped (`execution/position_tracker.py:501-507`) and so restores 25% with zero program knowledge — is the strongest single paragraph in the CH.

**The drawdown halt — behaviour changes, unscopably, and the CH says so.** `equity_hwm` (`strategy/drawdown.py:40-54`) is account-level. The trend allocation ratchets it. §3.2 states this and names D-E as unavailable. Correct and honestly stated.

**The Tinker Lockout — behaviour changes in one direction the CH names and one it does not.** Named: `programs` and `execution` enter `strategy_config_json()`, which today covers only `technical`/`risk`/`congress`/`claude` (`core/config.py:200-205`, verified), so the hash changes and §6.3's bless path is required. Verified the complication too: `clean_config_hash` = `6a44f4aa185a93df`, current hash `d9554cb5118753fd`, `equity_hwm` = `120811.24`, `tinker_lockout_advisory_active` = `1`. The un-blessable state is real. **Not named:** `TREND_STOP_PCT` is deliberately outside the hash (§17 D3), so the program's most consequential risk number is the one parameter the lockout cannot see. D3 says this out loud, which is the right standard; §3.6's guard list should say it too.

### The new states

**1. A position mid-exit, stop cancelled, not yet sold.** Within a cycle, `_enforce_stop_coverage` runs at `:283` and Step 0.6 after it, so that cycle's detector never sees the window. If the sell fails or the process dies, the **next** cycle's detector fires on broker truth, halts Steps 1–5, and the exit retries through the halt because it is ungated. `retry_missing_stops` correctly declines to re-protect because the row still carries its stop id (D2). `check_stop_orders` sees a CANCELED stop and does nothing. That chain is sound and the CH traced it. Good.

**2. A config in which the congressional program is disabled.** This is where the design acquires a new failure, and it is R16.

**3. A `program` column every scoped query filters on.** Two live consequences the CH handles and one it does not. Handled: the migration is invisible to the test suite — verified, `tests/conftest.py:53-61` calls `conn.executescript(SCHEMA)` at `:59` and never `init_db()`, while `_ensure_column_exists` (`data/database.py:216`) is only reached from `init_db()` (`:225`, used at `:231`). §6.4's warning is correct and the required fix is right. Handled: an `OperationalError` from an unmigrated live DB is swallowed into `logger.warning` at `core/pipeline.py:155`. Verified. **Not handled:** `get_open_trades()` stays unscoped, so the SPY leg *is* present in `legs_by_ticker` and heat is charged at the true 25% with no false warning — which means §7.6's `calculate_open_position_risks` row is a **pin**, not a bite test, since there is no scoping to neuter. The CH relabels two tests as pins one section earlier and then mislabels this one.

**Verdict on the carried test:** the design passes on the detector and the halt, and **fails on `_enforce_stop_coverage`** — one guard's behaviour changes, the CH asserts it cannot, and the invariant written to catch exactly this is neutralised by an unrelated ruling in the same document.

---

## F. The five questions put to the panel

### F.1 — The mutual-exclusion validator: measurement fix, or parametric loosening in disguise? Does my first DECLINE trigger reach it?

**Outside the trigger. And it is neither a measurement fix nor a loosening — it is a scope restriction, and the CH should stop filing it under §3 "measurement."**

My trigger's harm model is specific: a new program presses on a risk constraint, and the constraint is relaxed so the pressure disappears, leaving the *congressional* risk engine weaker for *congressional* trades. The validator does the inverse. It relaxes nothing; it empties the population the constraint governs. No congressional order can be placed under a weakened guard because no congressional order can be placed at all. It adds a load-time failure where none existed, it is checkable in one command, and it strictly reduces the set of reachable states. **Not F1, not my trigger.**

It is also the right trade on the merits, for a reason §3.3 states well: it is the honest statement in code of a fact that is currently only in prose. CH-032 closed the congressional program. A validator that refuses to let both run is that closure made mechanical. Five lines against one line of attribution machinery for each of three broker-derived inputs is not close.

**But it is load-bearing in a way §3.3 under-states, and it carries a failure the CH has not traced.** §3.6's "Honest qualification" concedes that two of §3.1's scoped consumers are *guards*, not measurements, and that the only defence is the validator. That makes the validator a safety control, not a config convenience — and a safety control gets traced, not asserted. I traced it. R16.

Two further consequences to record:

- The validator is where the design's safety argument actually lives. "The guards see every position; the measurements see only their own program" is not what the CH does. What it does is: *the guards see every position, the measurements see only their own program, and two guards are scoped on the strength of a validator that makes the other program non-existent.* The second sentence is the true one. §3.6 says it; §1's slogan should not outrank §3.6.
- §7a switch-off condition 5 ("the congressional program is re-opened — the validator makes this mechanical, not a judgement") is the clause that turns the validator from a safety control into a hazard. See R16.

### F.2 — §17 D2, the exit never NULLs `alpaca_stop_order_id`.

**Accept, and the ruling is right for the reason given plus one more.** The Developer's position is correct and the lead's supporting argument is verified: `retry_missing_stops` runs at `core/pipeline.py:104` and `detect_unprotected_positions` at `:117`, inside the same function in the same cycle, so a NULLed row is not waiting for a crash — it is re-stopped immediately, on a position mid-exit, and the two paths then fight every month.

The lead's second reason is mine and it is correctly applied: **NULLing a shared column to steer a guard's behaviour is a guard behaviour change wearing a data costume.** That is precisely the test, used right. This is the cleanest ruling of the five.

The additional reason, which neither lens gave: the Trading Expert's goal — that a crash mid-exit leaves the position re-protectable — is already met without the NULL, because `_place_recovery_stop` reads `trailing_stop_pct` off the row unclamped and the row persists 25.0. If the stop is genuinely gone, `detect_unprotected_positions` fires on broker truth and the operator is told loudly. A NULL buys nothing the broker-truth detector does not already provide, and it costs a guaranteed monthly collision.

### F.3 — §17 D3, the stop width as a module constant, outside `strategy_config_json()` and the lockout hash. Press or accept?

**Accept, and record that the CH convinced me on precedent I had not weighed.**

I asked for `Field(ge=…, le=…)` plus a CH requirement, mirroring condition 15's treatment of `allocation_usd`. The counter-argument is the repo's own: `MIN/MAX_TRAILING_STOP_PCT` at `strategy/risk_manager.py:21-22` are module constants with a comment that says, in terms, that exposing a width in `config.yaml` creates a tinker surface on the one parameter a strategy review ruled must not be loosened. CH-036 condition 13 already forbade a `programs.trend.ticker` key on the same reasoning. My proposal would have created, for the trend program, exactly the surface the congressional program removed. That is the asymmetry I did not see.

Two things make the acceptance safe rather than resigned, and both are in the text:
- the constant is **persisted on the row** as `trailing_stop_pct = 25.0`, so `_place_recovery_stop`'s unclamped read restores 25% and not 15%, with a test (§7.6). Verified the unclamped read at `execution/position_tracker.py:501-507`. Without this the acceptance would be wrong.
- D3 states plainly that a module constant is "governed by git and the all-five perimeter, not by the lockout hash — a weaker control than Pydantic in one respect and a stronger one in another." That is the standard I want. It claims one control, not two.

The answer to the question D3 puts to me — *is "governed by git and all-five review" an acceptable control for a value that cannot be changed without a code commit?* — is **yes, on this repo**, because the all-five perimeter already covers `strategy/` and `execution/` and because the tinker surface the lockout exists to detect is a YAML edit, not a commit. **One condition attaches: R21.** The value is not actually settled across the binding documents yet.

### F.4 — §17 D1. Does the SQL `DEFAULT 'congress'` plus a mandatory Python positional close the fail-open surface I named, or only appear to?

**It closes most of it, it is more necessary than the CH admits, and a surface remains. Named concretely, as asked.**

Three findings.

**(a) My phrasing was un-implementable and the CH does not say so.** I wrote "backfill explicitly, then constrain without a default." SQLite will not do it — I tested on `sqlite3` 3.45.1:

```
ALTER TABLE t ADD COLUMN program TEXT NOT NULL
→ sqlite3.OperationalError: Cannot add a NOT NULL column with default value NULL
```

A NOT NULL column cannot be added to a populated table without a non-NULL default; removing the default afterwards requires a full table rebuild, because SQLite cannot `ALTER` a column constraint. The CH argues for the DEFAULT on grounds of *atomicity*. The real ground is that there is no alternative short of rebuilding `trades` — eight rows, one open position, a WAL database under a live writer. **D1 reaches the right answer and omits its strongest reason.** Record it.

**(b) The Python half genuinely closes the hole I named.** My objection was to a default *inherited at the call site*, and a required positional in `create_trade` makes omission a `TypeError`. Verified the blast radius: `create_trade` has **one** production caller, `core/pipeline.py:508`, and ~30 in `tests/`. That is a cheap, mechanical change with a compile-time failure mode. D1's refusal of a defaulted kwarg, and its insistence on **renamed** accessors rather than `program='congress'`, is correct and is the right general rule — though it is the rule that breaks §7.3's invariant (R18).

**(c) A call path still gets a silent `'congress'`, and it already exists.** The SQL DEFAULT is what makes a raw `INSERT INTO trades` omitting the column legal. There is one today: **`tests/test_reflection.py:40`**. It is a test, so it is not a production fail-open — but it is the existence proof that the pattern is live in this repo, and the DEFAULT is what licenses the next one. The distinction D1 does not draw:

> **The migration needs the DEFAULT. The `CREATE TABLE` does not.**

§6 specifies `program TEXT NOT NULL DEFAULT 'congress'` for `data/database.py` and §6.4 requires `SCHEMA` and `_ensure_column_exists` edited in the same commit, without distinguishing them. If the DEFAULT goes into `SCHEMA`'s `CREATE TABLE` as well as the ALTER, then **every database created from this commit forward** — every `tmp_db` fixture, every fresh install, every restored test harness — carries a permanent fail-open default on the column §5 calls the most consequential item, in order to solve a one-time migration problem on eight rows.

**So: the surface is narrowed, not closed, and it can be closed.** Put the DEFAULT in the `ALTER` only; omit it from `SCHEMA`'s `CREATE TABLE`. The migration stays a single atomic statement that backfills eight rows correctly, and from the next commit onward any writer that omits `program` — including a raw INSERT, including one in a test — fails with `IntegrityError` instead of silently becoming congressional. That costs one line of divergence between two definitions of the same column, which §6.4 already has to test for anyway. **This is R22, and with it I consider D1 fully resolved in the lead's favour.**

### F.5 — My Q1 dissent for 30%. Maintained?

**WITHDRAWN. Not deferred, not softened — withdrawn, and the record should say why, because the reason matters more than the number.**

My dissent rested on two claims. §14 refutes one and inverts the other.

- *"The once-in-forty-years figure covers the band."* False, as §14 says, and worse than merely false — the figure prices a 30% stop specifically. The CH attached one number to a band, I read the band off that number, and I built an argument on it. Exactly the error I spent fourteen conditions objecting to in someone else's prose.
- *"30% costs essentially nothing."* **It is the opposite.** A stop that fires lower sells lower. §14's arithmetic has the 25% trigger landing at 252.58 against the rule's own exit at 251.79 — within a percent, i.e. the backstop and the rule exit at the same place — while the 30% trigger at 235.74 sells **8–12pp worse than the rule would have.** The wider stop is the expensive one in the only event either would have fired in.

And my substantive worry — that 25% is close enough to the rule's worst in-state drawdown to become "a second, undisclosed exit" — is answered empirically: 2016-01 → 2026-09 at this exact convention, **zero** firings at either width, closest approach **11.2%** at 25%. Fourteen points of margin in the worst decade available.

Two things remain on the record alongside the withdrawal:

1. **`docs/RISK_RESEARCH.md:28` gives the published spectrum as 7% → 25%.** The ruled 25% sits exactly at the ceiling; **my 30% would have been outside every number in the envelope document.** Neither my dissent nor the panel noticed. That alone settles it.
2. **§14's derivation is not admissible under my own rule.** The 1987 figures, the trigger prices and the 2016–2026 sweep are a lens's arithmetic over an external series with no `file:line` and no cited source. I am withdrawing a dissent on evidence I cannot check in one command, and I am saying so. CH-036 condition 9 already requires the ten month-end closes to be validated against an external reference, and §18 records that check as owed. **The same obligation must attach to §14** — see R23. Until then the 25% ruling is right on the envelope citation (which *is* checkable) and provisional on the 1987 re-derivation (which is not).

---

## G. New blocking conditions, R15 onward

**R15 — amendment §7's P3 gate queries two columns that do not exist, and this CH does not create them.** `docs/TREND_PROGRAM_AMENDMENT.md:300` specifies P3's durable artifact as `SELECT * FROM system_events WHERE program='trend' AND severity IN ('error','warning')`. The `system_events` schema is `data/database.py:118-123` — `id`, `event_type`, `details`, `created_at`. **There is no `program` column and no `severity` column**, and `log_system_event(event_type, details)` (`:237-243`) writes two fields. CH-038 §6's new-code table adds `program` to `trades`, creates `trend_decisions`, and adds `idx_trades_program` — nothing touches `system_events`. As written, P3's detector raises `OperationalError`, which means P3 can be neither passed nor failed; it is unevaluable, discovered at gate-evaluation time, after the paper phase has already run. This is condition 16's "durable program-tagged artifact" satisfied by a query shape instead of a column. **Required:** either add `program` and `severity` to `system_events` in §6's new-code table with the convention for which events carry which severity and the trend path writing them, or re-specify P3 against an artifact that exists. Either way the work is unpriced — see R25.

**R16 — the mutual-exclusion validator is fatal at config load, and the one operation §7a anticipates takes the trend exit down with the service.** `load_config` calls `sys.exit(1)` on any Pydantic `ValidationError` (`core/config.py:231-240`). `deployment/captrader.service` sets `Restart=on-failure`, `RestartSec=30`, `StartLimitBurst=5`, `StartLimitIntervalSec=300` — five failed starts in 150 seconds, then the unit enters **failed** and stays there. So: an operator sets `programs.congress.enabled: true` without first setting `programs.trend.enabled: false` — which is precisely the sequence `docs/TREND_PROGRAM_AMENDMENT.md:352-353` contemplates as a routine switch-off trigger — and the service is permanently down inside three minutes, with an open trend position whose only remaining protection is the −25% broker backstop and whose monthly exit will never run again until someone notices. That is the Architect's second clause, which this CH adopts in §1: *"no program's normal operation may set a state that suspends another program's exit."* It is also, structurally, last round's §5 defect: a control that protects a boundary and abandons the availability of the mechanism the boundary depends on. **Required:** the validator must not be load-fatal in the direction that disables the trend program's exit. Acceptable shapes — (a) it rejects only *enabling congress while a trend position is open*, resolved at runtime with a loud alert and congressional entries blocked, service up; or (b) the re-enable procedure is specified as an ordered two-step with the trend position flat first, written into §7a condition 5 and into the runbook, with the ordering enforced by the validator's error message. Whichever is chosen, §7a condition 5's "mechanical, not a judgement" must be re-worded: as it stands the mechanism is a crash.

**R17 — the design redefines `execution.enabled: false` and says so nowhere.** §6.2's gate table rules that `execution.enabled` **does not gate** the trend exit. After this CH, `execution.enabled: false` means "no new congressional entries and no trend entries"; it no longer means "no orders reach the broker." The trend exit is two broker calls, one of them destructive, and §6 itself notes it is "the **first un-gated destructive broker call in the system**." CLAUDE.md describes `execution.enabled` as a governed state enforced in code (CH-033) and VISION §7 binds it. The ruling may well be right — a governed pause should not suspend a rule whose only alternative exit is a −25% backstop — but a binding document's meaning cannot change silently. **Required:** state the redefinition explicitly in §6.2 and in §18 row 8, record it against CH-033 and VISION §7, and reconcile it with `feedback_destructive_defaults_forbidden` by stating why the opt-in pattern (`CAPTRADER_RECONCILER_*`) cannot apply here — namely CH-036 condition 14, which forbids the exit from being skippable. Say the conflict and rule it; do not leave it to a gate-table cell.

**R18 — §17 D1's rename convention defeats §7.3's source-level invariant, and §3.6 asserts a guard is untouched when it is not.** `count_untraceable_trades()` is called at `core/pipeline.py:144`, inside `_enforce_stop_coverage` (`:58`–`:157`). §3.1 scopes it. §3.6 lists `_enforce_stop_coverage` as *"Never touched, under any circumstance."* §7.3's replacement invariant tests for the token `program` in that function — and D1 mandates renamed accessors, so after the change the guard calls `count_congress_untraceable_trades()` and the token never appears. The invariant passes on the one guard where a program filter actually lands. **Required:** (a) strike or qualify §3.6's "never touched" — the honest statement is that the guard's *halt decision* is untouched (verified: `halt` is final at `:138`; `:143-155` never writes it) while its traceability output is scoped; (b) strengthen §7.3's invariant so the rename cannot defeat it — assert on the **set of callees** of `_enforce_stop_coverage` and `detect_unprotected_positions` against a pinned allow-list, not on a token; (c) add the neutering that proves it: in a scratch worktree, add a program-shaped skip to the detector *using a renamed helper* and show the invariant goes red.

**R19 — specify the neutering and its effectiveness proof for every row of §7.6, not two of seventeen.** §7.6's preamble claims "each shown red under a neutering shown effective (CH-036 condition 5)" and names no neutering for any of its fifteen rows. §7.1 and §7.3 do it properly and are the model. **Required:** a third column — *neutering* — on every row, plus the trend-free-fixture effectiveness proof §7.1 already carries. **This is the clause my unconditional-AUTHORIZE bar fails on and the only one.**

**R20 — pin tests for §3.4's deliberately-unscoped consumers.** §3.4 argues that scoping `get_trades_missing_stops` *"would be a defect"*, and the argument is right (verified `data/database.py:409-425`). Nothing stops a later CH from doing it anyway. CH-036 condition 5 names `get_open_trades`, `get_trades_missing_stops`, `retry_missing_stops`, `reconcile_positions` and `check_stop_orders`' missing-stop path; §18 row 5 declines them with a reason but §7.6 has no test for any. A declined scoping needs a pin exactly as much as an applied one needs a bite test — that is §7.3's own taxonomy. **Required:** one pin per declined consumer, red if a `program` filter is ever added. Also fix §7.6's `calculate_open_position_risks` row, which is labelled a bite test and is a pin: the CH declines to scope it, so there is nothing to neuter.

**R21 — the 25% ruling is not reconciled across the binding documents, and one of them wins on precedence.** `docs/project/VISION.md:86` still reads *"a server-side trailing stop of **25–30%**"*. §14 claims the erroneous phrasing appears in three places and that all three are corrected; VISION is not among them, and CLAUDE.md says VISION wins on precedence over everything in `config.yaml`. Separately, `docs/TREND_PROGRAM_AMENDMENT.md:123` still argues the deviation is licensed because *"§3.2 already records that 15–20% is loose for swing and sits 'closer to position-trade / trend-follow territory'"* — which is the **exact inversion** §9 identifies and corrects in the CH and in STORY_MAP S14.2. I checked the source: `docs/RISK_RESEARCH.md:42` is headed *"Our trailing stops are **loose**, not tight"* and continues *"meaning we're giving back avoidable open profit on winners… the system **is** taking more risk than the literature recommends."* The amendment cites a criticism as an endorsement, in a binding document, after the CH has ruled that reading wrong. `:111`'s replacement text also still says "at 25–30% rather than 15–20%, small and rare," keeping the band framing §14 refutes. **Required:** correct VISION:86 to 25%, and correct amendment `:111` and `:123` in the same change set, marked as corrections. This is the "plan-scope completeness" defect — the same scope swept twice and one document left behind.

**R22 — put the SQL `DEFAULT` in the `ALTER` only, not in `SCHEMA`'s `CREATE TABLE`.** Full reasoning in F.4(c). The migration needs it; every database created afterwards does not. One line of deliberate divergence between two definitions of the same column, tested by the fixture §6.4 already requires. With this, §17 D1 is resolved and I withdraw R8 entirely.

**R23 — §14's 1987 re-derivation needs the same external reference CH-036 condition 9 demands of the ten month-end closes.** The trigger prices (252.58, 235.74, 251.79), the nine-session gap and the 2016–2026 zero-firing sweep carry no source and no `file:line`. They are load-bearing: they are the whole basis on which I just withdrew a dissent and on which the 25%-vs-30% ruling rests. §18 row 9 already books the external-reference check for the SMA series as owed at implementation. **Required:** book §14's series the same way, in the same reconciliation, named in §18. Until it clears, §14 is marked provisional in the text.

**R24 — name the executor of §5's git-ancestor check.** "The scoping commit must be a git ancestor of the commit that introduces `place_market_sell`. Not a promise — a check" names no checker. **Required:** either a CI step (`git merge-base --is-ancestor`) in `.github/workflows/ci.yml`, or a test that asserts `place_market_sell` does not exist unless `count_completed_cycles` takes a required `program` argument — which is strictly better, because it is a property of the code rather than of the history and cannot be lost in a squash.

**R25 — the §7 rewrite added work that the BINDING 13–16 day ruling does not contain.** §0 and §8 say the scope is not narrowed and the estimate stands. But the estimate was ruled on 2026-09-22 against the *first draft*, and the amendment §7/§7a/§7b rewrite happened in this change set. R15's `system_events` work (two columns, a severity convention, a writer, a migration, tests), P1's monthly hand-reconciliation artifact, and P4's two drills-on-the-live-paper-service are new or newly-specified since the ruling. **Required:** either the Developer lens re-prices on the current scope, or the CH states explicitly that these fall inside the existing 13–16 and says where. An estimate that is declared binding and then has scope added to it silently is how the last two of these went.

**R26 — §19's falsification conditions, audited for detectability.** The section is new and it is a real improvement — I confirmed CH-037 carried one at its §5 and CH-038's first draft did not, so the regression was real and this restores it. Three of the six have genuine detectors (1, 2, 5). Three do not, as written:
- **#1's detector** is §7.3's invariant, which R18 shows is defeatable; and "runs in CI on every commit" is not accurate — `.github/workflows/ci.yml` triggers on `push: branches: [master]` and `pull_request: branches: [master]`, not on every commit.
- **#3's detector** is "the monthly hand reconciliation of amendment §7 P1." P1 requires it for **two** months. Nothing creates a standing monthly obligation after P1 clears, so from month three the one-cent falsification condition has no detector at all. **Required:** make the hand reconciliation a standing monthly obligation with its ledger artifact, for the life of the program, or say plainly that #3 is detectable only during P1.
- **#6's detector** is §7.1, a unit test on a fixture. That detects a *code regression*, not a *live contamination*. It is the right test; it is not a detector for the stated condition. Name the live detector — the frozen baseline of §5.1 plus a periodic re-check — or re-word #6 as a regression condition.

**R27 — state that `programs.congress.enabled: false` gates entries only.** `docs/project/STORY_MAP.md:551` says *"the congressional **entry** path is skipped before Step 5."* CH-038 never repeats it. The mutual-exclusion validator means enabling trend **requires** congress off, while NVDA is still open and the entire reason the service is running is to record its close and its Layer-2 reflection (CH-032 condition 3; n is 7 of 8). If the switch is ever read as gating Steps 0.5, 6 or 7, turning the trend program on costs the eighth cycle. **Required:** CH-038 states the blast radius of `programs.congress.enabled` explicitly — entries only; Steps 0.5, 6 and 7 run for both programs unconditionally — with a test that a congressional stop fill closes and reflects while `programs.congress.enabled` is false.

**R28 — two accuracy fixes in §18.** (a) Row 5 says CH-036's condition-5 list names *three* consumers §3.4 declines to scope. It names eight, and this CH declines to scope **seven** of them — `get_open_trades`, `get_trades_missing_stops`, `retry_missing_stops`, `reconcile_positions`, `check_stop_orders`' missing-stop path, `calculate_open_position_risks` (§3.3, fixed at the config layer) and `process_closed_positions` (§6.1, fixed at the model). Only `count_untraceable_trades` is scoped. The declines are each reasoned somewhere in the CH; the coverage table should say seven, not three, so a reader checking condition 5 against the table gets the right number. Note also that `get_open_trades` has no disposition anywhere in §3. (b) Row 6 counts the three controls as `execution.enabled` + the marker + the mutual-exclusion validator; `STORY_MAP.md:553` counts them as `execution.enabled` + the marker's congress attestation line + `programs.congress.enabled`. Two binding documents, two different threes, on a condition that is about a count. Pick one set and make both documents say it. (For the record, the per-program marker **format** does exist — `STORY_MAP.md:552` requires a `program: <name> — CH-NNN` line — and CH-038 §6 should cite that rather than only `VISION.md:86`.)

---

## H. Errors of fact — `file:line` that does not say what the CH says it says

Everything load-bearing was re-checked. The citation discipline in this revision is high; what follows is what did not survive.

| # | claim | what the source says |
|---|---|---|
| F1 | §3, *"Two rows the first draft… removes: **`core/pipeline.py:440`** `calculate_open_position_risks`"* | `:439` is `open_risks = calculate_open_position_risks(`; `:440` is the argument line `positions, get_open_trades(), config.risk.trailing_stop_pct,`. This was **E3** last round and is uncorrected. |
| F2 | amendment `:300`, P3's artifact `SELECT * FROM system_events WHERE program='trend' AND severity IN (…)` | `system_events` is `(id, event_type, details, created_at)` — `data/database.py:118-123`. Neither column exists; `log_system_event` (`:237-243`) writes two fields. **R15.** |
| F3 | §3.6, `_enforce_stop_coverage` *"Never touched, under any circumstance"* | `count_untraceable_trades()` is called at `core/pipeline.py:144`, inside the function (`:58`–`:157`), and §3.1 scopes it. The CH's own §7.6 row says the traceability path is exercised. **R18.** |
| F4 | §14, *"The erroneous phrasing appears in `TREND_PROGRAM_AMENDMENT.md`, the CH-036 REVISED entry, and CH-038 §2. All three are corrected."* | `docs/project/VISION.md:86` still reads "25–30%" and is not listed; `TREND_PROGRAM_AMENDMENT.md:111` still reads "at 25–30% rather than 15–20%, small and rare". **R21.** |
| F5 | §9, *"The CH cited a criticism as an endorsement"* — corrected in CH-038 and STORY_MAP | `TREND_PROGRAM_AMENDMENT.md:123` still makes the same move, citing `RISK_RESEARCH.md:42`'s "loose… closer to position-trade / trend-follow territory" as licensing the widening. The correction swept two documents of three. **R21.** |
| F6 | §6, `data/market.py`, *"`fetch_historical_bars` becomes a thin wrapper keeping… its current kwargs **byte-identical**"* | today's request (`data/market.py:56-62`) passes **no** `adjustment` at all and hardcodes `feed=DataFeed.IEX`. `StockBarsRequest.adjustment` defaults to `None` (verified against installed alpaca-py 0.43.4). The wrapper must pass `adjustment=None`, **not** `Adjustment.RAW` — they do not serialise alike, and getting it wrong silently changes the prices the congressional technical filters read. The characterization test would catch it; the CH should name the value. Also the function runs `:44-88`, not `:44-86`. |
| F7 | §18 row 5, *"CH-036's own list names `get_open_trades`, `reconcile_positions` and `check_stop_orders`, which §3.4 declines to scope"* | the list at `:2084` names eight; seven are declined. `get_open_trades` is dispositioned nowhere in §3. **R28(a).** |
| F8 | §18 row 6, the three controls | disagrees with `STORY_MAP.md:553`'s three. **R28(b).** |
| F9 | §19 #1, the invariant *"runs in CI on every commit"* | `.github/workflows/ci.yml` triggers on `push: branches: [master]` and `pull_request: branches: [master]`. |
| F10 | §17 D1's case for the SQL DEFAULT, argued on atomicity | the binding reason is omitted: SQLite **refuses** `ADD COLUMN … NOT NULL` without a non-NULL default (verified, 3.45.1), and cannot `ALTER` the constraint out afterwards. **F.4(a).** |

**Verified correct, against the source, and worth recording because several reverse the panel:**
`_enforce_stop_coverage` is called at `core/pipeline.py:283` (the panel file's `:279` is wrong). `count_completed_cycles()` = **7** and `trades` = **8** rows, NVDA the only open one at `stop_placed`, UBS closed 2026-09-24 — read directly from the live database. `equity_hwm` = `120811.24`, `clean_config_hash` = `6a44f4aa185a93df`, current `strategy_config_hash()` = `d9554cb5118753fd`, `tinker_lockout_advisory_active` = `1` — all four as stated, and the un-blessable-hash complication of §6.3 is real. `strategy_config_json()` covers only `technical`/`risk`/`congress`/`claude` (`core/config.py:200-205`), so D-H is false as written. `tests/conftest.py:53-61` calls `executescript(SCHEMA)` at `:59` and never `init_db()` — §6.4's "all 607 tests stay green while every scoped query on the live database raises" is correct and is the most useful operational finding in the revision. `validate_execution_authorization()` takes no argument (`strategy/phase_gate.py:156`) and `EXECUTION_AUTHORIZATION_FILE` is CWD-relative (`:148`). `tests/test_phase_gate.py:200-207` is the scheduled failure. `data/database.py:409-425`, `:286-296`, `:600-601`, `:963-978`, `:981-988`, `:638` — all as cited. `dashboard/lib/state.ts:34` is a non-strict `z.object`, so an unknown `program` key is silently stripped. `ai/post_trade_reflection.py:34-38` logs WARNING, `:29` ERROR. `RISK_RESEARCH.md:28` and `:91` are quoted exactly, including the published spectrum of 7%→25%. alpaca-py 0.43.4 has `get_order_by_client_id` and accepts `client_order_id` on both `MarketOrderRequest` and `TrailingStopOrderRequest` — §4.2's claim is true. 608 tests collect, consistent with 607 + 1 xfail. Filing audit clean: doc-only diff, empty working tree, no marker in either tree, no `programs:` key, `execution.enabled` False.

---

## I. What would change my mind

**To plain AUTHORIZE:** R15, R16, R17, R18, R19, R21, R22 and R27 discharged in the text. R19 alone closes my standing bar; the other seven are the new findings and all but R15 and R16 are cheap. R20, R23, R24, R25, R26 and R28 I would accept as conditions carried into the implementation CH rather than as blockers on this document, provided R25's re-pricing is on the record before code starts.

**To DECLINE** — both of my original triggers stand unchanged, and I add one:

> If the response to R16 is to keep the validator load-fatal and manage the hazard with documentation — a runbook note, an ordering instruction, an operator checklist — rather than with a mechanism. The lesson this project has paid for more than once is that **a claim in a binding document is not evidence**: condition 6 said the bar caches were backed up and they were not; VISION §7 said `execution.enabled` was governed and it was not. A procedural fix to a crash-loop that strands an open position with no automated exit is the same instrument. The validator is a safety control now — §3.6 concedes it is the only defence for scoping two guards — and a safety control whose failure mode is "the operator remembers the order" is not one.

**What would change my mind about the stop width again:** R23 clearing — §14's 1987 series reconciled against a source outside this repo. If that reconciliation moves the trigger prices materially, the 25-vs-30 question reopens and I will re-argue it, this time against `RISK_RESEARCH.md:28`'s 7%→25% ceiling, which I should have read the first time.

**One note on the count, since §20 asks for it.** This is my second AUTHORIZE WITH CONDITIONS on this CH and the conditions have gone from fourteen to fourteen. That is not a failure of the revision — eleven of the first fourteen are genuinely discharged and two were correctly overruled. It is what happens when a document gets good enough that the next layer of defects becomes visible. Three of my four new blocking findings (R15, R16, R18) exist *only because* the revision added the mechanisms they are defects in. That is the expected shape, and it is the argument for a third pass rather than against the second.

**Recorded verbatim and unsmoothed.** No file was modified.

---
