# Phase 1 Retrospective — CapTrader

**Window:** 2026-04-22 (Phase 1 kickoff) → 2026-05-08 (window close)
**Duration:** 14 trading days
**Mode:** Paper trading (Alpaca paper API, $0 capital at risk)
**Authoritative sources:** `docs/PHASE1_OBSERVATIONS.md` (daily journal); CH-001/002/003/004 in `docs/CHANGE_HYPOTHESIS.md`
**Author lens:** PM + Architect + Trading Expert + Reviewer (per CLAUDE.md "money-critical changes require all five to weigh in"; Developer not in scope — no code changes authored in this artifact)
**Authored:** 2026-05-11

---

## 1. Window & primary-metric verdict

VISION.md §7 Phase 1 primary metric:

> *"10 consecutive trading days of uninterrupted paper trading with fully traceable decisions."*

**Verdict: MET.**

- 14 consecutive trading days observed (4 over the 10-day bar).
- `NRestarts=0` across the full window post-CH-003 — the service restarted once on 2026-04-24 09:31:53 CDT for the CH-003 ship, then ran 14 continuous days.
- 0 `WARNING`/`ERROR` lines in `journalctl --user -u captrader` post-CH-003 across the full window.
- All 28 scheduled scans (14 days × 2 scans/day at 07:00 + 12:00 CDT) fired on time.
- Traceability preserved: even with `captrader.db` lost in the CH-004 wipe, the daily journal carries scan-by-scan filter rates, candidate counts, and the only two organic Claude consults of the window (both GLW WATCH @ confidence 0.40 on 2026-04-28). Every decision is reconstructable from the journal alone.

## 2. The 0-trade outcome — separate infrastructure from strategy

"Primary metric MET" is an *infrastructure success*. The system shipped, ran, observed, and crashed zero times.

The *strategy outcome* is a separate axis: **0 trades placed.** The buy → trailing-stop → exit cycle has never been exercised end-to-end. Unit tests cover the execution path (`tests/test_broker.py`, `tests/test_position_tracker.py`); the paper-mode `--live` confirmation flow covers the live-trading gate; nothing covers an actual end-to-end fill.

This is the load-bearing finding for the Phase 2 gate decision (§8).

## 3. Funnel reality

| Stage | Pass rate | Notes |
|---|---|---|
| Stage 1 — Congressional screening (Purchase + ≥$15K + ≤7d disclosed) | ~7.5% | ~92.5% rejected as Sales, sub-$15K, or stale |
| Stage 2 — Technical filters (atr · earnings · rsi · trend · volume) | ~9% combined all-pass | Volume the dominant gate at 9.2% cumulative pass; ATR informational |
| **Combined funnel** | **~99.5% rejection** | Yields ~0–1 organic Claude consults per scan |

The lever for trade volume in Phase 1-extended lives in **Stage 1 thresholds** (screening), not Stage 2 calibration. H6 evidence (§4) names the specific lever.

## 4. Hypothesis scorecard (H1–H6, from journal entries 2026-04-27 onward)

| H# | Hypothesis | Verdict | Evidence |
|---|---|---|---|
| H1 | Volume filter mid-session bias suggests reducing 12:00 CDT scan weight | **Weak** | Subsumed by H3 — mid-session bias is a function of the IEX feed (CH-001), not of scan timing per se. Acting on H1 would over-correct what an H3 fix would already address. |
| H2 | Politician track-record gate (`win_rate ≥ 0.55` OR `total_trades_tracked < 5 → skip`) would pre-filter zero-edge politicians | **Strong** | 11 of the 12 distinct tickers reaching technical filtering came from Maria Elvira Salazar, who has zero track record. Both organic Claude consults (GLW 2026-04-28) cited "politician 0-trade record" as a meaningful negative. Acting on H2 would have saved 2 Claude calls this window with no change in outcome. |
| H3 | Volume threshold 1.0× too strict for IEX-only feed (~2–3% of SIP consolidated volume) | **Strong** | Cumulative volume pass-rate 8/87 (9.2%) — single largest technical gate. Distribution of failures is not borderline (median 0.3–0.5×). Mid-session failures are structural to IEX, not strategic weakness. |
| H4 | Trend filter (10MA > 30MA AND price > 50MA) catches downtrending tickers correctly | **Confirmed — DO NOT loosen** | HON (price $214 < SMA50 $233), AMGN, ULTA, WHR, and 2026-05-07 TDG (10/30 inverted, $1251 against falling 10MA) all caught for legitimate weakness. Loosening would catch falling knives. TDG is the textbook example. |
| H5 | 7-day disclosure-freshness window too tight for bursty disclosure cadence | **Strong** | 22 of 28 scans had 0 candidates after screening. The 2026-04-29 → 05-01 drought (5 consecutive 0-candidate scans) was driven mostly by staleness + Sales bias, not amount. 2026-05-01 +46-disclosure burst was still 27 Sales + 19 sub-threshold Purchases; H5 alone (extended to 10–14 days) would have rescued some older qualifying signals from H6's amount cliff. |
| H6 | $15K amount-minimum is the dominant screening gate, not staleness | **Strong** | The single strongest piece of evidence: Jared Moskowitz 2026-05-04 disclosed 19 Purchases — every one in the $1,001–$15,000 range. None passed amount. If threshold were $1K, all 19 would have entered the technical layer that day. Cumulative ~1477 amount rejections is the largest single rejection class in the journal's screening-breakdown. |

**Aggregate read:** H6 first, H3 second, H5 third are the most actionable. H4 is a guardrail to preserve. H2 is real but deferrable. H1 is absorbed by H3.

## 5. What worked (post-mortem positives)

- **CH-001 (IEX feed fix, 2026-04-23):** unblocked the entire pipeline. Without it, Phase 1 would have produced zero `filter_results` rows for 14 days.
- **CH-002 path-a (Alpha Vantage key, 2026-04-23 evening):** the operational payoff arrived 2026-05-07 — TDG was correctly rejected for a 5-day earnings blackout (earnings on 2026-05-12). First time the earnings filter blocked a real organic candidate. "Path (a) just paid off operationally, not just hypothetically."
- **CH-003 (Opus 4.7 + model-ID typo fix, 2026-04-24):** quality of reasoning on the only two organic Claude calls (GLW 2026-04-28 07:00 and 12:00) shifted intelligently between scans — RSI was re-read live (59.4 → 48.3), not stale-anchored. Opus's chain-of-reasoning called out the "no politician track record" edge case on its own without explicit prompting. Textbook analyst output at ~$0.03/call.
- **Service stability:** 14 continuous days post-CH-003 with `NRestarts=0`, 0 warnings, 0 errors. The systemd + `systemd-inhibit --what=sleep:idle` deployment did its job during the operator's idle days (e.g., 2026-05-05 had no operator session but the bot ran cleanly — Telegram tick is decoration, not infrastructure, as the 2026-05-06 journal entry put it).
- **Journal discipline:** the append-only daily-observation pattern in `PHASE1_OBSERVATIONS.md` paid off — see §6.

## 6. Analysis-depth caveat (CH-004)

Some time between 2026-05-08 EOD and 2026-05-11 the operator's machine was wiped. `captrader.db` (and all row-level evidence — ~1023 signals, ~87 filter_results rows, 5 claude_logs rows, 2 reflections rows) was lost. Code, all of `docs/`, and the daily journal were recovered from git.

This retrospective therefore relies on **the journal as the authoritative source**, not on the database. The journal's cumulative scoreboard and per-hypothesis evidence references are detailed enough for the verdicts in §4 to stand, but a future retrospective should not have to operate under this constraint. CH-004 in `docs/CHANGE_HYPOTHESIS.md` documents the wipe and proposes a daily SQLite backup story so the next retrospective can reason from row-level evidence again.

## 7. Recommendations

Two CH entries are drafted in `docs/CHANGE_HYPOTHESIS.md`, awaiting operator authorization to ship:

- **CH-005 (drafted):** funnel-stage breakdown in the weekly reflection prompt. Code change to `ai/weekly_reflection.py::build_weekly_prompt` + new `prompts/claude_weekly_reflection.v2.md`. Addresses the attribution blind spot surfaced by the 2026-05-03 weekly reflection (Opus diagnosed "100% rejection — technical validation acting as hard gate," but ~92.5% of that rejection actually happened upstream at screening). Cheap, no strategy lever, low risk. Low-risk first ship.
- **CH-006 (drafted):** lower `min_purchase_amount` from $15,000 to an operator-chosen smaller value (suggested target range: $1,000 to $5,000 — operator picks). Touches `config.yaml` (silence-window protected; window closed). First post-Phase-1 strategy lever. Strongest H-evidence (H6). The choice of target value is a meaningful strategy-intent decision (§3 of CH-006) and is left to the operator.

**Deferred** (need more data, evaluate during Phase 1-extended):
- **H2** politician track-record gate — real signal, but the sample is one window dominated by one politician (Salazar). Want to see whether high-edge politicians appear in the funnel before adding a gate that might filter them too aggressively if their track record is also thin in our DB.
- **H5** freshness-window extension (7 → 10 or 14 days) — would smooth the disclosure-cadence drought but trades off against the "follow recent buys" strategy intent. Want to see whether CH-006 + a changed signal density makes the freshness window less binding before tuning it.

## 8. Phase 2 gate recommendation: DO NOT ENTER

VISION.md §7 Phase 2 primary metric:

> *"Survive 4 weeks live with no software-caused losses (market losses are fine — bugs are not)."*

We cannot validate "no software-caused losses" on an execution path that has never completed a single trade cycle. Going live now would risk discovering a bug in the buy → trailing-stop → exit chain *with real money on the table*. This is the exact scenario the phase-gate discipline exists to prevent.

**Recommended path:**

1. Operator reviews this retrospective + CH-005/006 drafts.
2. Ship CH-005 (low-risk, code/prompt only).
3. Ship CH-006 with operator-chosen threshold value.
4. Re-arm systemd: `./deployment/install.sh` → `loginctl enable-linger $USER` → `systemctl --user enable --now captrader`.
5. **Phase 1-extended:** 10 additional trading days targeting **≥1 completed buy → trailing-stop → exit cycle on paper**. Daily journal continues.
6. At Phase 1-extended close: second retrospective. If ≥1 completed cycle observed cleanly, evaluate Phase 2 entry. If still 0 trades, re-evaluate strategy levers (H2, H5) and continue paper.

**Phase 2 entry decision is owed to the next retrospective, not this one.**

---

*Authored by the agent team (PM + Architect + Trading Expert + Reviewer) on 2026-05-11, post-machine-wipe recovery. Source materials: `docs/PHASE1_OBSERVATIONS.md`, `docs/CHANGE_HYPOTHESIS.md` (CH-001/002/003/004), `docs/project/VISION.md`, `docs/project/PERSONAS.md`, `CLAUDE.md`.*
