# Trend Program — VISION Amendment A2, proposed text and operator decisions

> # ⛔ NOT IMPLEMENTED — DROPPED 2026-10-17
>
> **This amendment was never built and no longer will be under this design.**
> The implementation CH (CH-038) and its standalone alternative (CH-038b) are
> closed `superseded` under the §21 stopping rule pre-registered before the
> third revision. The full reasoning, the eight findings that closed it and the
> falsification conditions for the closure itself are in
> `docs/CHANGE_HYPOTHESIS.md` §24.
>
> **No S14 code exists. `execution.enabled` was never turned on, no `programs:`
> key was ever added, and no marker file was ever written.** The operational
> gates in §7 below are moot. Everything below this banner is retained as the
> record of what was decided and why, not as a specification to build from.
>
> A future trend program is a **new** VISION amendment under §24.7, designed
> from a blank page, not a fourth revision of this one.

**Filed:** 2026-09-04, on the operator's choice of `docs/NEXT_THESIS_SCREEN.md`
§5.2, option 3 ("Option 3 it is").
**Status:** CONFIRMED 2026-09-04 (§3). The text in §4–§6 has been applied to
`VISION.md`, `STORY_MAP.md` and `CLAUDE.md`. **Execution for the program is
not authorized**: no S14 code is written and no order can be placed before the
strategy review in §8 concludes and its cool-off passes.
**What this is:** the *adopt-not-test* path. The operator is choosing to run a
century-tested allocation rule on published evidence, with the explicit
understanding that its edge cannot be demonstrated from this account
(`NEXT_THESIS_SCREEN.md` §3.5: 3.5 decisions a year; the sample-size math says
never). **This program makes no claim of beating the market.** Its deliverable
is a smaller worst-case loss and an automated, traceable, governed way to hold
one index position.

---

## 1. The rule, exactly

**Asset:** SPY. One position, long-only, cash otherwise.

**Signal, evaluated once a month:** on the first pipeline cycle of a new
calendar month (NYSE calendar, taken from SPY's own bars), take the last ten
**month-end closes** — the close of the final session of each of the ten most
recent completed months — and their simple mean, SMA10. The state is
**IN** if the most recent month-end close is strictly above SMA10, **OUT**
otherwise. Bars are split-adjusted (`Adjustment.SPLIT`), because a
contemporaneous trader saw splits and not future dividends; SPY has never
split in the window, so this is a declaration, not a live concern.

**Action, at that same cycle (09:35 ET scan):**

| previous state | new state | action |
|---|---|---|
| OUT | IN | market buy `floor(allocation_usd / price)` shares |
| IN | OUT | market sell the entire program position |
| IN | IN | none — the position is **not** topped up or trimmed |
| OUT | OUT | none |

At most one order per side per month. If the service restarts on a decision
day, the program reads its persisted state and the broker position before
acting, so a decision is never taken twice.

**No trailing stop, no per-trade sizing, no Claude call, no technical filter.**
The rule *is* the exit. See §3 for why each of those absences is a decision.

**Source:** Faber, "A Quantitative Approach to Tactical Asset Allocation"
(2006, updated 2013). Figures in `NEXT_THESIS_SCREEN.md` §3.5.

## 2. What the evidence supports, and what it does not

Supports: a materially smaller maximum drawdown (−50% vs −84% on the S&P since
1901; −9.5% vs −46% on a five-asset version since 1973) with a return edge
under 1%/yr and three to four trades a year. Out-of-sample 2006–2012 held.

Does not support: outperformance in any particular year or decade; the
2013–2025 stretch, which contained several V-shaped recoveries that punish
this rule, is **unverified** here and should be assumed to have lagged
buy-and-hold. Selling three to four times a year has tax consequences in a
taxable account that can exceed the rule's return edge; that is an
account-type decision the operator makes outside this repository.

**This program is therefore excluded from every performance gate in VISION
§7.** A Phase-3 "positive P&L, Sharpe > 0.3" test on a rule that tracks the
index would pass or fail on beta alone and would tell the operator nothing.
The gates for this program are **operational only** (§7 below).

## 3. Decisions for the operator — each changes a binding document

> **CONFIRMED 2026-09-04, all eight as recommended** (D-A remove Claude; D-E live after the paper positions close; D-B, D-C, D-D, D-F, D-G, D-H as written). §4–§6 were applied to the binding documents in the same PR. Execution remains unauthorized pending §8.

Recommended choice first. Confirm, change, or strike each one.

**D-A. Claude is not in the loop.** CLAUDE.md Critical Rule 5 says *"Never
trade without AI validation."* The rule was written for a judgment-bearing
pipeline. This program has no judgment in it; a Claude call over a
deterministic monthly comparison would be theater, and a Claude veto would
introduce discretion into a rule chosen precisely because it has none.
*Recommended:* amend Rule 5 to scope AI validation to judgment-bearing
decisions (§6). *Alternative:* keep Claude as a veto-only sanity check that
can block but never enable (consistent with Rule 1). Twelve calls a year, no
value the tests do not already provide.

**D-B. No trailing stop.** `RISK_RESEARCH.md` §3.2 and STORY_MAP §6 assume
every position carries a server-side stop. The trend rule's exit is the
monthly signal; a stop is a second, untested exit rule layered on a tested
one, and in a V-shaped recovery it sells at the bottom the month before the
rule would have re-entered. *Recommended:* no stop; the 20% portfolio
drawdown auto-halt (`risk.drawdown_halt_pct`) still applies account-wide and
T7 still convenes a review if it fires. *Documented deviation from the
envelope*, cited in the implementation CH.

> **FOUND FALSE AS WRITTEN by CH-036 (2026-09-04), all five lenses independently.** A stop-less position trips `detect_unprotected_positions` every cycle, which halts Steps 1–5 — including this program's own exit — and the drawdown halt blocks the exit the same way; `retry_missing_stops` would silently re-place a stop. D-B must be **re-confirmed by the operator** with this knowledge, choosing among the three options in CH-036's "split" section. Left in place so the record shows what was confirmed and on what.
>
> **RESOLVED 2026-09-06 — the operator re-confirmed D-B and chose (i), the program-attributed exemption**, with the PM's and Reviewer's DECLINE triggers disclosed before the re-confirmation. The recommendation above therefore stands *as a recommendation* — no stop — but it is **not true that the guards apply unchanged**: `detect_unprotected_positions` must be taught a program attribution, bite-tested so a naked congressional position still halts, and the sell path must sit outside the `trading_halted` gate (CH-036 conditions 4–5). The exemption is program-attributed, never ticker-attributed. Two lenses are on record against this mechanism; the implementation CH inherits that split.
>
> **WITHDRAWN 2026-09-11 — D-B is reversed. The program carries a stop.** The operator moved the D-B choice from (i) to (ii) after the CH-037 sign-off panel priced (i): 13–17 days rather than 6–8, thirteen guard consumers rather than eight, and a new failure mode (attribution drift in broker order history) inside the one detector that catches naked positions. **The recommendation above no longer stands.** The program carries a **server-side trailing stop of 25–30%**, no detector is modified, no exemption exists, and `detect_unprotected_positions` is left exactly as the IBP incident left it.
>
> The quantified cost of the reversal, from the CH-037 Trading Expert lens: a 25–30% stop fires while the rule is still IN roughly **once in forty years** — 19–20 October 1987, one session before the rule would have gone OUT at month end, about 6pp. The original objection in the paragraph above (*"in a V-shaped recovery it sells at the bottom the month before the rule would have re-entered"*) is real but, at 25–30% rather than 15–20%, small and rare.
>
> **What the stop is and is not.** It is a **backstop, not the primary exit** — the monthly signal still exits the position, and `place_market_sell` is still written. The stop exists so the exit does not depend solely on a code path inside our own process. That is the whole argument: this project's most transferable output is eleven *instrument* defects, IBP sat unprotected for 18 days because our DB and the broker disagreed, and the best realized outcome in the book came from a stop the operator set by hand.
>
> **Envelope position, restated.** Under (i) this was a deviation from `docs/RISK_RESEARCH.md` **§4** (*"No removing the trailing stop or changing the stop-on-execution semantics"*) — a prohibition, not a range. Under (ii) the program **complies** with §4 and deviates only on **width**, from §3.2's 15–20% to 25–30%. §3.2 already records that 15–20% is loose for swing and sits "closer to position-trade / trend-follow territory", which is exactly what this program is. That is a defensible documented deviation rather than a prohibited one, and the implementation CH states it as such.


**D-C. Fixed-dollar allocation, not the 2% rule.** The program holds one
allocation, `programs.trend.allocation_usd`, not a risk-sized position:
$500 in Phase 2, $2,000–$5,000 in Phase 3, per VISION §9. It is not a
percentage of equity, so paper and live behave identically and the three
open congressional paper positions do not interact with it. `max_open_positions`,
portfolio heat and trades-per-week do not apply to it. *Recommended as
stated.*

**D-D. The congressional entry path is hard-off, independently of
`execution.enabled`.** Today one flag gates all entries. Re-authorizing
execution for the trend program would revive congressional BUYs unless the
congress path has its own switch. *Recommended:* `programs.congress.enabled:
false`, enforced in `core/pipeline.py` before Step 5 and covered by a
bite-tested guard, so that CH-032's `stop` cannot be undone as a side effect.

**D-E. Live mode waits for the paper positions to close, or runs as a second
instance.** The service runs one mode. Flipping it to `--live` stops tracking
IBP / NVDA / UBS in the paper account, which CH-032 condition 4 forbids until
they close. *Recommended:* the trend program's paper phase (§7, at least two
monthly decisions, so roughly two months) runs in the existing paper service;
live begins only after the three positions have closed. *Alternative, if
they have not closed by then:* a second systemd unit for live with its own
database path, filed as a CH.

**D-F. Execution timing.** The paper's rule is evaluated and traded at the
month-end close. The bot evaluates at the first 09:35 scan of the new month
and trades then — one session's slippage against the published series.
*Recommended as stated;* the alternative (a 15:55 scan on the last session)
adds a schedule change for a difference no one can measure.

**D-G. Asset.** SPY. The evidence is on the S&P 500. *Recommended.* A
total-market fund is equivalent in every way that matters and different in
every way that would make the evidence not apply.

**D-H. The Tinker Lockout is honoured, not bypassed.** Adding a
`programs:` section to `config.yaml` changes the config hash while the paper
account is below its high-water mark (D2). CH-034 established that the
lockout is correct, not stuck. *Recommended:* the strategy review in §8 is
the authorization the lockout requires; the implementation CH records the
bless under that authority and the transition is logged. No workaround is
built.

> **FOUND FALSE AS WRITTEN by CH-036:** `strategy_config_json()` does not hash a `programs:` section, so no lockout would fire, and no bless mechanism exists. CH-036 condition 8 requires both to be built.

## 4. VISION.md — text to apply on confirmation

**§2, new bullet after Amendment A1:**

> **Amendment A2 (2026-09-04) — the Trend Program.** On the operator's
> decision, the system adds a second, independent program: a monthly
> 10-month-SMA trend rule on SPY (Faber 2006/2013), held as a fixed-dollar
> allocation. **This is an adopt-not-test decision.** Its edge cannot be
> demonstrated from this account (`docs/NEXT_THESIS_SCREEN.md` §3.5) and the
> program makes no outperformance claim; its purpose is drawdown control and
> governed automation. It is excluded from §7's performance gates and
> governed by operational gates only (`docs/TREND_PROGRAM_AMENDMENT.md` §7).
> It does not reopen the congressional program, whose entry path is hard-off
> by its own switch. Specification: `docs/TREND_PROGRAM_AMENDMENT.md` §1.

**§5, after the core pipeline block:**

> **Second program — Trend (Amendment A2).** Runs inside the same scheduler
> and shares the execution, reconciliation, logging, alerting and phase-gate
> layers. It has no screener, no technical validator, no Claude call and no
> per-trade risk sizing: one deterministic monthly decision over one
> allocation. The risk engine's account-wide guards (drawdown halt, Tinker
> Lockout, execution authorization, live gate) apply to it unchanged.

**§6, amend the first non-goal:**

> - Not a day-trading system (the congressional program held days to weeks;
>   the trend program holds months)

**§7, add under Phase 2:**

> - **Trend Program (A2) — operational gates only.** Paper: two monthly
>   decision dates executed correctly (§7 of the amendment). Live small:
>   four weeks, no software-caused loss. Earned scale: one full
>   exit-and-re-entry cycle executed correctly live. **No P&L or Sharpe
>   criterion applies to this program at any phase**, by design.

**§9, add to Phase 2 and Phase 3:** the allocation ladder $500 → $2,000–$5,000
for `programs.trend.allocation_usd`.

**§10:** no change. No new dependency.

## 5. STORY_MAP.md — section 14, to apply on confirmation

### 14. TREND PROGRAM (the second program — Amendment A2)

**S14.1 — Monthly trend signal.** *As the operator, I want the 10-month SMA
state of SPY computed once a month from the bot's own bars, so that the
decision is reproducible from logged inputs.* Acceptance: month-end closes
derived from SPY daily bars with `Adjustment.SPLIT`; SMA10 over the ten most
recent completed months; state IN/OUT persisted with the ten closes, the
mean, the price and the timestamp in a `trend_decisions` table; evaluated
only on the first cycle of a new month; a unit test reproduces a hand-computed
fixture to the cent.

**S14.2 — Allocation and orders.** *…so that the position follows the state
with at most one order per side per month.* Acceptance: buy
`floor(allocation_usd / price)` on OUT→IN; sell the entire program position
on IN→OUT; no action on no transition; the program's shares are tracked
separately from congressional positions; order placed through
`execution/broker.py`'s existing market-order path; fill reconciled by
`position_tracker`; a restart on a decision day cannot produce a second
order (test: simulate a restart after the order, before the state write).

**S14.3 — Program switches.** *…so that enabling one program cannot enable
the other.* Acceptance: `programs.congress.enabled` and
`programs.trend.enabled` in config, strict Pydantic; the congressional entry
path is skipped before Step 5 when its switch is off regardless of
`execution.enabled`; a bite test neuters the guard and confirms the test goes
red; `validate_execution_authorization()` applies to both programs.

**S14.4 — Traceability and alerts.** Acceptance: every monthly evaluation
writes a row even when the action is none; the row links to any order and
fill ids; a Telegram message is sent on every decision day stating state,
action and inputs.

**S14.5 — Tests.** Acceptance: rule math, state machine, idempotency, the
congress hard-off, and the config model; smoke test of the live service
before commit (memory: `feedback_smoke_test_live_service`).

**S14.6 — Operational gates.** The pre-registration in §7 of the amendment,
copied into `strategy/phase_gate.py` as checks where they are checkable
(decision count, error count, first live trade timestamp).

**Cut list:** unchanged. The trade-simulation engine stays cut; the program's
evidence is external and is not re-derived here.

## 6. CLAUDE.md — text to apply on confirmation

Critical Rule 5 becomes:

> 5. **Fail safe, not fail open.** If any component fails (API down, parse
>    error, timeout, Claude unreachable), the correct response is to skip the
>    trade, not to trade without that component. **Never trade a
>    judgment-bearing decision without AI validation.** The Trend Program
>    (VISION A2) contains no judgment-bearing decision by construction and
>    makes no Claude call; adding one would introduce the discretion the
>    rule exists to remove.

The header paragraph gains one sentence: *"A second program, the Trend
Program (VISION A2, adopt-not-test), was authorized on [date of the §8
review]; it does not reopen the congressional program."*

## 7. Operational pre-registration — the gates, declared before the code

**Paper phase** (in the existing paper service; `programs.trend.enabled:
true` requires the §8 authorization even for paper, because
`execution.enabled` gates all entries):

- **P1.** At least **two** monthly decision dates pass. On each, the logged
  SMA10 and state match an independent hand computation recorded in the CH
  ledger the same day.
- **P2.** Any order placed is filled and reconciled with the correct share
  count; any no-action month writes its row.
- **P3.** Zero errors attributed to the program in `logs/captrader.log`.
- **P4.** One deliberate service restart on a decision day, after the order
  and before the state write is confirmed, produces no second order.
- **Failure branch:** any P1–P4 miss → `programs.trend.enabled: false`, a
  CH with the defect, and the paper clock restarts.

**Live small** ($500, per D-E only after the paper positions have closed):

- **L1.** Four weeks with **no software-caused loss** — VISION Phase 2's
  original primary metric. Market losses are expected and are not a failure.
- **L2.** The 14-trading-day silence rule (D5) applies from the first live
  order.
- **Failure branch:** any software-caused loss or duplicate order →
  execution off, CH, back to paper.

**Earned scale** ($2,000–$5,000): only after **one complete exit-and-re-entry
cycle** has executed correctly live, however long the market takes to
provide it. No calendar shortcut.

**No performance criterion at any gate.** Declared so that a strong or weak
year cannot be read as evidence about the program.

## 8. Sequence, and what needs a strategy review

1. **Operator confirms §3** (this PR).
2. **Apply §4–§6** to the binding documents. One commit.
3. **Strategy review, T5.** VISION §7 and STRATEGY_REVIEW §4: *"No
   un-pausing execution outside a strategy review."* This applies to the new
   program. The operator writes a **neutral** invocation (§4's last bullet —
   it must not state the verdict); the Reviewer classifies the trigger; all
   five lenses; **24-hour cool-off** before acceptance. The panel's question
   is whether the amended VISION may authorize execution for the Trend
   Program while the congressional path stays off. *Recommendation:* run the
   five lenses as independent subagents this time (memory:
   `feedback_panel_independence`); every review this week was inline and
   disclosed as weaker.
4. **Implementation CH** with all-five sign-off (touches `core/pipeline.py`,
   `execution/`, config): built on a branch, merged only with the review's
   authorization, `.execution_authorized` naming that CH. Worktree discipline
   per memory `v1_worktree_pending_ship`.
5. **Paper phase** per §7. **Live** per D-E and §7.

Estimated effort: documents one day; review one to two days including the
cool-off; implementation and tests three to four days; paper phase about two
months by the calendar.

## 9. Sign-offs — inline, weaker than the panel-independence rule requires

- **🎯 PM** — In scope only after §4–§6 are applied (Rule 6: the story map
  is the spec). Confirms the program is excluded from performance gates so
  it cannot be mistaken for a tested edge, and that nothing here reopens
  CH-032.
- **🏗️ Architect** — No new dependency. A second program inside the same
  scheduler, sharing execution and monitoring layers, with its own switch;
  no god module. Flags D-E as the one real structural question.
- **📈 Trading Expert** — The rule is specified exactly and matches the
  published one up to a single session's timing. Records that D-B (no stop)
  is a genuine envelope deviation and that the account-wide drawdown halt
  remains. States again for the record: this program is not expected to beat
  the index, and a year in which it does is not evidence that it will.
- **💻 Developer** — Idempotency on restart (S14.2) is the money-critical
  behaviour; it gets the bite test. Estimates three to four days.
- **🔍 Reviewer** — Every binding-document change is quoted in full here
  rather than paraphrased, and none is applied before confirmation. D-A is
  a change to a Critical Rule and is surfaced as such. The §8 invocation
  must be written by the operator, not drafted by the orchestrator. **No
  trigger is classified here.**
