# Phase 1-Extended Retrospective — CapTrader

**Window:** 2026-05-11 (Phase 1-extended kickoff) → 2026-06-05 (window close, Workstream D checkpoint)
**Duration:** 18 trading days (~3.5 calendar weeks)
**Mode:** Paper trading (Alpaca paper API, $0 capital at risk)
**Authoritative sources:** `docs/PHASE1_EXTENDED_OBSERVATIONS.md` (daily journal); CH-005/006/007/008/009/010/011/013/014/015/017/018/019/020 in `docs/CHANGE_HYPOTHESIS.md`; `captrader.db` row-level evidence (intact this window, CH-004 backup story still open)
**Author lens:** PM + Architect + Trading Expert + Reviewer (per CLAUDE.md "money-critical changes require all five"; Developer not in scope — no code changes authored in this artifact)
**Authored:** 2026-06-05

---

## 1. Window & primary-metric verdict

`PHASE1_RETROSPECTIVE.md §8` line 96 defined the Phase 1-extended primary metric:

> "**≥1 completed buy → trailing-stop → exit cycle on paper.**"

**Verdict: MET, 2/1.**

- 2 completed buy → trailing-stop → exit cycles observed (both MRVL legs, 2026-06-04).
- `SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL` → **2**.
- Reflections on file (`reflections` table, `reflection_type='post_trade'`) for both legs.
- Stop-trigger → DB-sync chain executed via CH-019 hardened reconciler on its first real-world exercise. Zero false-positive WARNs, zero orphan classifications, zero NameError-class regressions.
- Reconciliation arithmetic: `(286.00 − 169.71) × 73 + (286.33 − 165.07) × 73 = $8,488.84 + $8,852.01 = $17,340.85` ✓ matches DB `SUM(realized_pnl)`.

**Gate B (≥1 cycle per `PHASE1_RETROSPECTIVE.md §8`) is decisively cleared. Phase 2 entry is structurally unlocked.**

That sentence is true. The next section explains why we are not acting on it yet.

---

## 2. The 2-trade outcome — separate execution from strategy

Like the first retrospective, this one separates two axes deliberately:

**Execution axis (validated this window):**
- ✓ Buy → trailing-stop → exit chain works end-to-end on a real fill.
- ✓ CH-019 hardened reconciler exercised cleanly on its first real-world exercise (4 days after ship).
- ✓ Position-tracker, trailing-stop placement, fill-detection, reconciliation, post-trade reflection — all components ran without operator intervention for the full 16-day MRVL hold.
- ✓ Risk engine never engaged Tinker Lockout, never breached drawdown thresholds.
- ✓ Both legs exited at-or-near the trailing-stop reference price; no slippage event.

**Strategy axis (NOT validated this window):**
- ✗ n = 2. Both winners. Sample-size literature (Bailey & López de Prado 2014, cited in `RISK_RESEARCH.md §51`) sets the inference floor at 30 trades, with 100-200 needed for "limited reliability" and 200-500 for institutional-grade. 2 trades — both on the same ticker, both driven by the same underlying catalyst (Marvell's late-May earnings beat on AI infrastructure demand) — is not n=2 independent samples. It is essentially n=1.
- ✗ The Quiver disclosure signal that triggered the entry has not been disentangled from the fundamental catalyst that drove the price action. We do not know whether the signal had predictive power or coincidentally fired on a stock that was going to move anyway.
- ✗ No downside event observed. The trailing stop has only been tested on a winner that ran 71% before reversing. Its behavior on (a) a sharp reversal, (b) an overnight gap, (c) a low-volatility chop — all untested.
- ✗ Single-ticker concentration. ~25% of equity in MRVL at the peak. This was a pre-window position; the bot did not size up via the 2%-risk formula because the entry pre-dated Phase 1-extended.

**Translation:** the system *works*. We have no idea yet whether the *strategy* works.

---

## 3. Funnel productivity — the bigger concern

The strategy hypothesis is "Quiver congressional disclosure → tradeable alpha." Whether that alpha exists is empirically unanswerable when the funnel produces near-zero at-bats.

**Funnel rates this window (per `PHASE1_EXTENDED_OBSERVATIONS.md` Days 1-23):**

| Stage | Count | Rate |
|---|---:|---|
| Cycles run | 36 (~2/day × 18 trading days) | — |
| Raw Quiver signals fetched | ~32,000 | ~900/scan after dedup-within-day |
| Unique tickers reaching screener | ~75 | ~0.2% of raw |
| Reached technical filters | ~12 | ~16% of screener output |
| **Reached Claude** | **0** | **0%** for the full window |
| Trades initiated by this window | **0** | (the 2 MRVL legs were pre-window) |

The 2 MRVL trades that closed this window were inherited positions from 2026-05-19, which was during the prior Phase 1-extended sub-window before CH-018 shipped. **The bot has not initiated a single new position in 18 trading days.**

**This is the diagnostic finding of this retrospective.** Gate B was cleared by exits, not entries. The system has demonstrated it can manage a position to completion. It has not demonstrated it can produce positions.

CH-018 (`volume_ratio_min` 1.0 → 0.7, shipped 2026-06-01) was specifically authored to unblock this. Across the 4 trading days since CH-018 ship, the funnel has produced 0 additional Claude calls. CH-018's verdict is leaning "**inconclusive — not enough flow to falsify the hypothesis either way**," which is itself a negative finding: a strategy parameter intended to widen the funnel hasn't visibly widened anything.

---

## 4. Per-CH verdicts (CHs whose verdicts were owed to this retrospective)

Verdicts already recorded inline in `docs/CHANGE_HYPOTHESIS.md` are reaffirmed; nothing overturned. Verdicts owed here:

| CH | Title | Verdict (this retro) | Rationale |
|---|---|---|---|
| **CH-005** | Funnel-stage weekly reflection v2 prompt | **CONFIRMED** | 3/4 reflections shipped on schedule. Final (Sun 6/07) carries; doesn't affect this verdict. The funnel-stage data has been useful for diagnosing the choke. |
| **CH-006** | `congress.min_amount` $15K → $1K | **CONFIRMED with caveat** | The threshold change increased the candidate pool as predicted; the downstream technical filters then rejected most. Strategy-tuning hypothesis sound; the secondary finding is that the bottleneck has moved downstream. |
| **CH-018** | `volume_ratio_min` 1.0 → 0.7 | **OBSERVATION-OPEN, leaning INCONCLUSIVE** | 4 trading days post-ship, 0 new Claude calls observed. Verdict due ~6/15 per CH text. Today's retrospective extends observation; the verdict belongs to CH-018's window, not this retro's. |
| **CH-019** | Hardened reconciler (CH-017 re-author) | **CONFIRMED** | Exercised cleanly on the real MRVL fill events 4 days post-ship. False-positive WARN gone, no orphan classifications, no NameError-class regression. Falsification criteria (a)–(d) all not triggered. CH-019's full window closes 2026-06-15; preliminary verdict stands. |
| **CH-020** | Read-only operator dashboard | **OBSERVATION-OPEN** | Shipped this morning; verdict due ~6/12. Smoke test green, push hook non-blocking. No falsification signal yet. |

H1–H6 hypothesis-level scoring from the first retrospective is not re-litigated here — the underlying data has not changed enough to update those verdicts. **H6 (amount threshold was the binding constraint)** is reaffirmed indirectly: CH-006 ship moved the binding constraint downstream to technicals, exactly as H6 predicted.

---

## 5. Trading-expert assessment

(This section condenses the longer analysis authored in conversation 2026-06-05 PM. The PERSONAS.md Trading Expert lens speaks in its own voice for this section so future operators can re-read it as evidence-not-narrative.)

**On the trade behavior:** the bot did what disciplined system-trading is supposed to do — held a winner past the natural "take profit" temptations, let the trail manage the exit, never overrode. **This is the rarest thing in retail trading. The system replaced operator judgment with a rule, and the rule worked.** That is real.

**On the trade results:** 100% win rate on n=2 is statistically meaningless. The Kelly criterion, win-rate priors, profit-factor signals — none of them have enough data to even compute. The MRVL run was driven by Marvell's late-May earnings beat. The Quiver disclosure signal that triggered the entry has not been disentangled from the catalyst. Academic context (Christophe et al. 2007; Ziobrowski et al. 2004, 2011; post-STOCK-Act ETF performance of NANC and KRUZ) sets the prior on this strategy at "modest alpha that may have already been arbed away by 2026." MRVL doesn't update that prior in either direction.

**On the trailing stop:** 15-20% trailing is position-trade territory, not classic swing-trade territory. CAN SLIM uses 7-8%. We've validated the wide trail captures runners. We have **not** validated:
- Behavior on an overnight gap (trail becomes a market-open sell at whatever level the gap opens — potentially well below the intended trigger).
- Behavior on a sharp intraday reversal (price moving faster than the trail can update).
- Behavior on a chop pattern (the trail might bleed P&L through repeated almost-triggers).

**On position sizing:** the MRVL position was ~25% of equity. The 2%-risk-per-trade formula was bypassed because the position pre-dated Phase 1-extended. Going forward, the formula will size new positions correctly — but it has not been tested on a real entry either.

**On the funnel:** the diagnostic question of this strategy is "is the funnel capable of expressing the thesis?" The first retrospective answered "barely; amount threshold blocks most of it." This retrospective answers "still barely; we widened amount and the bottleneck shifted to technicals, where the gate is held by `volume_ratio_min`. CH-018 lowered that and we still have 0 Claude calls in 4 days of post-ship observation." **At some point the answer is "the strategy as parameterized cannot express itself frequently enough to be statistically evaluated."** We are not there yet, but we are closer than we should be 23 trading days in.

**On the Phase 2 entry decision:** the trading-expert lens recommends **defer**. The justification:

1. Going live on n=2 wins is the textbook overfitting-to-recent-success bias (Khaneman & Tversky's "law of small numbers").
2. The dashboard going live this weekend lowers the cost of staying paper longer (passive monitoring becomes phone-glanceable).
3. The funnel needs to demonstrate it can produce at-bats. Without at-bats, live trading produces neither alpha evidence nor strategy invalidation — it just sits idle.
4. The trailing stop has not been tested at its weakness. Live trading should not be the first place we discover what an overnight-gap stop-out looks like for this system.

---

## 6. Phase 2 entry decision: **DEFER**

**Decision:** Phase 2 entry is structurally unlocked but deliberately deferred. The bot remains in paper mode.

**Gate set for the next checkpoint** (next retrospective writes when ANY of these triggers, whichever fires first):

1. **Primary (funnel-productivity) gate:** ≥**10 Claude calls observed** in `claude_logs` since 2026-06-05. Rationale: 10 calls is the minimum threshold where we can start to see whether Claude's BUY/PASS/REJECT distribution looks sensible. Not enough to validate strategy; enough to validate the *system is alive*.
2. **Secondary (time) gate:** **30 additional calendar days** elapsed (target window-close 2026-07-05). Whichever fires second between primary and time.
3. **Kill-switch gate:** if CH-018 verdict resolves REJECTED (~2026-06-15) AND the funnel still shows 0 Claude calls, this retrospective is invalidated and the operator-Architect must convene to author a strategy-review CH. Don't let the bot sit idle indefinitely.

**Bot stays running.** No code changes, no parameter changes, no live mode. Pure observation continues.

---

## 7. Pre-flight residuals (still to resolve before any future live entry)

These do not block paper observation but must close before Phase 2 entry is reconsidered:

- [ ] **CH-004 off-machine `backups/` rsync.** Still open. The Phase 1 hardware-wipe incident remains the canonical reason this is non-negotiable for live mode. ([[feedback_reviewer_step]] applies.)
- [ ] **CH-018 verdict resolution** (~2026-06-15). Either confirmed (funnel materially widened) or rejected (no impact). If rejected, see §6 kill-switch gate.
- [ ] **CH-019 verdict resolution** (~2026-06-15). Currently trending confirmed.
- [ ] **CH-020 verdict resolution** (~2026-06-12). Currently observation-open.
- [ ] **Dashboard end-to-end smoke test on production.** Requires the three remaining operator actions (paste RESEND_API_KEY, push commit `9abaa37`, `vercel --prod`). Should complete before the next retrospective so the dashboard is verified-working during the observation window, not after.
- [ ] **GitHub Actions Node 20 deprecation.** Mechanical bump; low-urgency for the bot but should be done before live mode for CI hygiene.
- [ ] **Telegram daily-report wiring.** Operator-provided bot token + chat_id required. Not blocking, but is a hard-to-add-later capability.
- [ ] **Logo asset for dashboard.** Aesthetic only; not blocking.

---

## 8. Recommended path forward

1. **Today (2026-06-05):** complete dashboard deploy (RESEND_API_KEY paste → push `9abaa37` → `vercel --prod`). End-to-end smoke. Append `PHASE1_EXTENDED_OBSERVATIONS.md` Day 23 entry pointing to this retrospective.
2. **Through 2026-06-15:** CH-018 / CH-019 / CH-020 observation windows continue. Daily journal in `PHASE1_EXTENDED_OBSERVATIONS.md` continues. No parameter changes.
3. **~2026-06-15:** CH-018 and CH-019 verdicts resolve inline in `CHANGE_HYPOTHESIS.md`. If CH-018 is rejected with 0 Claude calls, §6 kill-switch gate fires.
4. **Through 2026-07-05 (target):** monitoring continues. Operator reviews daily via dashboard. If primary gate (≥10 Claude calls) fires earlier, the third retrospective writes immediately at that point.
5. **Third retrospective:** writes when primary or secondary gate fires. Evaluates whether Phase 2 entry conditions are now met. **The trigger for that retrospective is owed to data, not to a calendar appointment.**

**Phase 2 entry decision is owed to the third retrospective, not this one.**

(That sentence is borrowed verbatim from `PHASE1_RETROSPECTIVE.md §8` and applies equally here. The discipline of "owing the decision to the next retrospective" is exactly the multi-layer gate that keeps the operator from making a one-good-week decision they'll regret in three months.)
