# Benchmark comparison — CapTrader vs SPY buy-and-hold

**Filed:** 2026-09-02, alongside the operator's acceptance of CH-032 `stop`.
**Status:** EVIDENCE. Measurement only; no verdict, no recommendation.
**Scope:** read-only. `captrader.db` opened `mode=ro`; Alpaca IEX daily bars,
`Adjustment.ALL`. No config, prompt, code, DB or trading-path change.

---

## Why this exists, and what it is not

This project has had five months of "is it working?" conversations without ever
computing the comparison that answers the question. `S10.2` (SPY comparison) was
deferred to Phase 3 in `STORY_MAP.md` and never built, so the number did not exist.

**This is a one-off measurement, not the deferred feature.** Nothing was added to
the pipeline, no scheduled job computes this, and `STORY_MAP.md` is unchanged.
`S10.2` remains deferred and unbuilt.

The comparison is the one VISION itself names: Phase 2's secondary metric is
*"not worse than SPY buy-and-hold over the same period."*

---

## 0. REFRESH — 2026-10-17, at n=7, and the owed n=8 is released

**This is the refresh CLAUDE.md and `docs/PROJECT_CONTEXT.md` recorded as owed
"when the last position closes". It is filed at n=7 instead, deliberately.**

NVDA has been open since **2026-07-22** on a 15% trailing stop. "When the last
position closes" is not a date, and an owed document with no due date is a
document that never gets written — the same shape as the stale archive
condition CH-035 and CH-039 each had to re-close. So the figures below are
computed now, with the position marked open, and **the n=8 obligation is
discharged by this section rather than deferred again.**

Numbers recomputed from `captrader.db` and live Alpaca bars on 2026-10-17, not
carried forward from an earlier pass.

### The seven completed cycles (paper)

| Ticker | Opened | Closed | Entry | Exit | Realized | % |
|---|---|---|---|---|---|---|
| MRVL | 2026-05-19 | 2026-06-04 | 169.71 | 286.00 | **+8,488.84** | +68.52% |
| MRVL | 2026-05-19 | 2026-06-04 | 165.07 | 286.33 | **+8,852.01** | +73.46% |
| TSM | 2026-06-29 | 2026-07-17 | 452.73 | 391.54 | −1,958.10 | −13.52% |
| META | 2026-07-17 | 2026-07-30 | 650.21 | 528.53 | −2,798.74 | −18.71% |
| CCEP | 2026-07-22 | 2026-08-03 | 105.90 | 110.51 | +663.16 | +4.35% |
| IBP | 2026-07-14 | 2026-09-09 | 230.13 | 212.54 | −1,143.03 | −7.64% |
| UBS | 2026-07-22 | 2026-09-24 | 52.76 | 47.52 | −1,514.36 | −9.93% |
| | | | | **Total** | **+10,589.78** | |

**Two winners out of seven, and both are the same MRVL event.** MRVL
contributed **+17,340.85**; the other five trades total **−6,751.07**. Over
100% of all realized profit came from one event, exited on a stop the operator
set by hand — which is why `CLAUDE.md` says the +14% is the strongest argument
*against* trusting this system, not for it.

### Post-MRVL window, recomputed

The `equity_snapshots` series begins **2026-06-05**, the day after both MRVL
positions closed, so it measures the system without its one lucky event.

| | |
|---|---|
| Window | 2026-06-05 → 2026-10-17 (93 snapshots) |
| Account | 117,340.81 → 110,582.21 — **−5.76%** |
| SPY | 737.45 → 763.34 (last bar 2026-10-16) — **+3.51%** |
| **Delta** | **−9.27 pp** |
| Current drawdown | **8.47%** from the 120,811.24 high-water mark |

> **CORRECTION, and the two documents said it slightly differently.**
> `CLAUDE.md` read **"post-MRVL −4 to −7 pp vs SPY"**; `PROJECT_CONTEXT.md` §3
> read **"−2.71% vs SPY +1.34% to +4.02%, i.e. −4.05 to −6.73 pp"**. Recomputed
> on the full 93-snapshot series it is **−9.27 pp**. Both are corrected at
> source.
>
> The earlier pass was not wrong when written — it was **stale for a knowable
> reason**: IBP (−1,143.03) closed 2026-09-09 and UBS (−1,514.36) closed
> 2026-09-24, both after it was computed on 09-02. Their sum, −2,657.39, is
> exactly the gap between the old realized book (+13,247.17) and the real one
> (+10,589.78). §2 below already discloses that this figure is
> endpoint-sensitive; this is the endpoint that exists today.
>
> **Full life moved too:** +14.16% vs SPY +4.54% becomes **+10.58% vs +4.02%**,
> a +6.56 pp edge rather than +9.62. **The conclusion does not change — both
> numbers got worse.**

### What the n=8 cycle would have added

One more completed trade on a position opened in July, exited at an unknown
date. At n=7 the sample is already dominated by a single event; an eighth
observation changes no inference that matters, and **CH-032's terminal finding
is that no n this system can reach resolves the question at all.** Waiting for
it was never going to turn this document into evidence — which is the honest
reason to stop waiting.

**NVDA remains open and is not force-closed** (CH-032 conditions 3 and 4). When
it closes, its realized P&L and Layer 2 reflection are recorded automatically
by `position_tracker.py`; no further refresh of this document is owed.

---

## 1. Headline

| Window | CapTrader | SPY | Difference |
|---|---:|---:|---:|
| Full life — first trade 2026-05-19 → 2026-09-02 | **+14.16%** | +4.54% | **+9.62 pp** |
| Post-MRVL — 2026-06-05 → 2026-09-02 | **−2.71%** | +1.34% to +4.02% | **−4.05 to −6.73 pp** |

The two rows say opposite things. Section 3 explains why only one of them
carries information.

---

## 2. The post-MRVL window is endpoint-sensitive — disclosed, not resolved

**The SPY leg of the second row depends on a choice of entry date, and the choice
moves the answer by 2.7 percentage points.** This is disclosed rather than
resolved because both entry points are defensible and the conclusion does not
depend on which is taken.

The account closed both MRVL legs on **2026-06-04** and sat in cash: the
`equity_snapshots` rows for 06-05, 06-08 and 06-09 are all exactly
`117,340.81`. Then:

| Date | SPY close | Move |
|---|---:|---:|
| 2026-06-04 | 755.03 | — |
| 2026-06-05 | 735.56 | **−2.58%** on 1.8× average volume |

A benchmark that bought SPY at the 06-04 close ate that drop; one that bought at
the 06-05 close did not.

| SPY entry | SPY return to 09-02 | CapTrader | Difference |
|---|---:|---:|---:|
| 06-04 close (755.03) | +1.34% | −2.71% | **−4.05 pp** |
| 06-05 close (735.56) | +4.02% | −2.71% | **−6.73 pp** |

The date-aligned comparison — same 61 snapshot days on both legs — is the
**06-05 entry, −6.73 pp.** The 06-04 entry is the more favourable reading for
CapTrader, and it is favourable for a reason that is real but not repeatable:
**the account was flat that day and dodged a −2.58% move by holding cash after an
exit, not by any decision the system made about market direction.**

**Both readings are negative. The underperformance is robust to the choice; the
magnitude is not.** An earlier draft of this analysis quoted only −4.05 pp
without disclosing that it was the more favourable of two defensible entry
points. That is corrected here.

---

## 3. Why the full-life row carries no information

`+14.16%` against SPY's `+4.54%` is the number that feels like success. It is
one event.

### Realized book, all five closed cycles

| Cycle | Opened | Closed | Realized |
|---|---|---|---:|
| MRVL leg 1 | 2026-05-19 13:34 UTC | 2026-06-04 13:33 UTC | **+$8,488.84** |
| MRVL leg 2 | 2026-05-19 13:30 UTC | 2026-06-04 13:37 UTC | **+$8,852.01** |
| TSM | 2026-06-29 | 2026-07-17 | −$1,958.10 |
| META | 2026-07-17 | 2026-07-30 | −$2,798.74 |
| CCEP | 2026-07-22 | 2026-08-03 | +$663.16 |
| **Total** | | | **+$13,247.17** |
| **MRVL only** | | | **+$17,340.85** |
| **Everything except MRVL** | 3 cycles | | **−$4,093.68** |

Arithmetic check: `100,000.00 + 13,247.17 = 113,247.17` against equity of
`114,155.14` on 2026-09-02 → `+907.97` unrealized across the three open
positions (IBP, NVDA, UBS). The book closes.

### Three facts about the MRVL row

1. **It is one event, not two.** Both legs opened the same morning four minutes
   apart and closed the same morning four minutes apart, same ticker, same
   catalyst (Marvell's late-May earnings beat). The database count of 2 completed
   cycles is correct as a count of cycles and misleading as a count of evidence.
   **n = 1.**
2. **Its stop was set by hand.** The trailing stop that produced the exit was
   **10.28%, set by the operator**; Claude's own output said **16.0%**. The
   system's stop logic did not produce this profit. Recorded in operator memory
   and not contradicted by any ledger entry.
3. **It exceeds the entire book.** `+$17,340.85` of a `+$13,247.17` realized
   total — **over 100% of all profit ever made by this system came from a single
   position whose exit a human managed.**

Strip it and the realized book is negative across three cycles, one of which
(CCEP, +$663.16) was the only non-MRVL winner.

---

## 4. Risk characteristics, post-MRVL window

61 aligned snapshot days, 2026-06-05 → 2026-09-02.

| Measure | CapTrader | SPY |
|---|---:|---:|
| Return | −2.71% | +4.02% |
| Annualized volatility | **7.88%** | 12.38% |
| Maximum drawdown | **−5.17%** (2026-07-30) | −3.36% |
| Days with no equity change | 14 of 60 | 0 |

Two observations, both cutting the same way:

- **Lower volatility is not a defence here.** 7.88% against SPY's 12.38% is
  largely an artifact of the 14 flat days when the account held cash, not of
  risk control. Lower volatility with a *negative* return is worse on every
  risk-adjusted measure, not better.
- **The drawdown is worse in absolute terms despite the lower volatility** —
  −5.17% against −3.36%, bottoming 2026-07-30, the day the META cycle closed at
  −$2,798.74. Concentrated single-name exposure produces deeper drawdowns than a
  diversified index even when it moves less on average.

---

## 5. What this does and does not establish

**Establishes:** over the only window in which the system operated without the
single MRVL catalyst, it underperformed SPY buy-and-hold by 4 to 7 percentage
points over roughly three months, with a deeper maximum drawdown.

**Does not establish** that the strategy has negative expectancy. Five completed
cycles against `RISK_RESEARCH` §3.5's floor of 30 is far too few to estimate
expectancy at all — which is precisely why `T6` does not fire on this document
and why CH-032's verdict rests on the powered signal-level studies rather than on
live P&L. Three months of paper trading is not a test of a strategy; it is a
description of what happened.

The finding it *does* support is narrower and sufficient: **the headline +15%
that made this system look successful is one hand-managed event, and the
system's own unaided record is negative against the benchmark VISION nominated.**
Under CH-032 `stop` no capital is at risk on this, and this document exists so
that a future reader encountering "+14% vs SPY +4.5%" in the equity table
does not read it as a track record.

---

## Reproduction

```
docs/BENCHMARK_COMPARISON.md          # this document
research/benchmark_comparison.py      # the script that produced every figure
```

The script opens `captrader.db` read-only and fetches SPY daily bars from Alpaca
IEX with `Adjustment.ALL` (split/dividend adjusted — per the `SIGNAL_STUDY`
finding that unadjusted bars read splits as returns). It requires an Alpaca key
but no trading permissions, and touches nothing.
