# Signal Study — do congressional purchase disclosures predict anything?

> **Status: EVIDENCE, not a CH. Filed 2026-08-03. Changes nothing about the running
> system.** No config was touched, no dial moved, no code path altered. The CH-022
> observation window is intact (config hash `d9554cb5118753fd`).
>
> This document exists to be cited by the CH-022 verdict (~2026-08-07) and by any
> future strategy review. It is a governance/evidence document, not one of the four
> binding source-of-truth documents (VISION, PERSONAS, STORY_MAP, RISK_RESEARCH).
> If it conflicts with them, they win.

---

## 1. Why this study

CH-024 (strategy review, 2026-08-01) returned **RESHAPE scoped to the instrument;
on the thesis question, NO FINDING** — 4 completed trade cycles against a
documented floor of 30. The Trading Expert's dissent went further: at the observed
per-cycle variance (sd ≈ 40%), n=30 resolves only effects ≥14.3% per trade, roughly
500× the effect being hunted. **T6's cycle-count trigger promises an answer that
will never arrive.**

That dissent implies a different question. We do not need to *trade* a signal to
measure it. The `signals` table holds 1,851 rows including **1,045 purchases**
across 669 tickers and 77 filers, spanning transaction dates 2025-05-30 → 2026-07-24.
That is a far larger sample than the trade log will ever be, and it is available now,
at zero risk, without placing an order.

**Question:** does a congressional purchase disclosure, as this system receives it,
predict a positive excess return versus SPY — and does the answer change depending
on which clock you measure from?

---

## 2. Method

- **Universe:** all `transaction_type = 'Purchase'` rows with a ticker and both dates.
- **Prices:** Alpaca daily bars, **`Adjustment.ALL`** (split and dividend adjusted),
  2025-05-01 → 2026-08-01. 634 of 670 requested symbols returned data.
- **Two entry clocks:**
  - `disclosure` — first session strictly after `disclosure_date`. **The only clock
    the bot can actually trade.**
  - `transaction` — first session strictly after `transaction_date`. Untradeable;
    included as the upper bound on what perfect information would buy us.
- **Horizons:** 5, 10, 21, 63 trading days. **Benchmark:** SPY over identical dates.
- **Statistic:** mean excess return, with standard errors clustered on
  `disclosure_date`.

### 2.1 Two methodological traps, and how they are handled

**Trap 1 — clustering.** One filer dumps hundreds of tickers on one disclosure date.
Treating those as independent observations inflates the t-statistic by roughly
√n. The single largest block is **Alan Armstrong, 2026-07-21, n=320 — 31.2% of the
entire purchase sample**. Every headline below is therefore reported *both* naively
and clustered, and the primary result collapses each filing event to **one vote**.

Clustered t-statistics are suppressed entirely below 20 clusters: the estimator
degenerates as cluster count falls (an early draft of this study produced a
meaningless t = 75.95 on a 3-cluster bucket).

**Trap 2 — split contamination.** Alpaca bars default to **raw, unadjusted** prices.
The first run of this study used them and was corrupt: BKNG read −95.8%, ORLY −93%,
NFLX −90%, KLAC −89%, NOW −80%, CVNA −80%, CRWD −75%, AMCR +400%, LAZR +26,758%.
Those are splits, not returns. Re-fetching with `Adjustment.ALL` removed all of
them; the 13 remaining discontinuities were verified as real single-day crashes
(CODI's fraud collapse, FISV, TTD, SNPS, LRN, FMC, ICLR, PRIM). **All numbers
below are from the adjusted data.**

---

## 3. Results

### 3.1 The headline edge is one filer on one day

Excess vs SPY, 5-day horizon, disclosure clock:

| sample | n | mean excess | hit rate | naive t | clustered t |
|---|---|---|---|---|---|
| all purchases | 1,016 | **+1.23%** | 57.4% | 5.60 | 1.51 |
| ex-Armstrong | 696 | **+0.09%** | 49.3% | — | 0.39 |

Removing a single filing event moves the mean from +1.23% to +0.09% and the hit
rate from 57.4% to a coin flip. The naive t of 5.60 is an artefact of counting one
event 320 times.

### 3.2 One vote per filing event: no edge at any horizon

The primary result. Each `(filer, disclosure_date)` collapses to one observation.

| horizon | events | mean excess | median | hit rate | t | 95% CI |
|---|---|---|---|---|---|---|
| 5d | 121 | −0.04% | +0.16% | 55.4% | −0.12 | [−0.72%, +0.64%] |
| 10d | 118 | −0.03% | −0.37% | 43.2% | −0.06 | [−0.98%, +0.92%] |
| 21d | 101 | +0.45% | −0.15% | 48.5% | +0.57 | [−1.08%, +1.98%] |
| 63d | 66 | −1.56% | −1.57% | 45.5% | −1.00 | [−4.61%, +1.48%] |

Every interval straddles zero.

### 3.3 At 5 days this is a *powered* null, not "insufficient data"

Minimum detectable effect (two-sided α=0.05, 80% power), from observed
cross-event dispersion:

| horizon | events held | sd across events | min detectable effect | events needed for a 1.0%/signal edge |
|---|---|---|---|---|
| 5d | **121** | 3.84% | **0.98%/signal** | **115** ✅ |
| 10d | 118 | 5.27% | 1.36%/signal | 218 |
| 21d | 101 | 7.86% | 2.19%/signal | 484 |
| 63d | 66 | 12.62% | 4.35%/signal | 1,249 |

**The 5-day test is already powered and it returns a null.** We can exclude any
edge larger than roughly **0.64%/signal** at 5 days. This is a genuine finding,
not an absence of one.

The longer horizons are the mirror image: at the observed arrival rate of ~10
filing events per month, the 21-day test needs **another ~32 years** of data.
Those horizons are not merely unresolved — they are unresolvable by waiting.

### 3.4 Freshness does not predict returns — and neither does a time machine

The planned CH `congress.max_transaction_age_days = 45` rests on the premise that
staleness is what destroys the edge. The data does not support the premise.

- **Lag vs 21-day excess correlation: pearson +0.027, rank +0.052** (n=360
  complete-window cohort). Near zero, and if anything the *wrong* sign.
- **The lag consumes little.** Transaction-entry → disclosure-entry excess:
  mean −0.45%, median −0.89%, 44.6% positive.
- **Entering on the transaction date — impossible — also yields nothing.**
  5d +0.03%, 10d −0.26%, 21d −1.17% (clustered t −1.21), 63d +0.80%.

The fresh bucket (lag ≤14d, n=70) is the one place a hint survives: +1.16% at 5d,
+5.13% at 63d. Neither is significant (clustered t 2.14 and 1.25 on 26 clusters),
and the 63d median is *negative* (−2.54%) — a few large winners, not a broad effect.
**Not a basis for a dial change.**

### 3.5 Everything else tested null

Position size (≤$15k vs >$15k), convergence (≥2 filers on a ticker), and per-filer
cuts for Cisneros, Boozman, Mullin and Salazar all produced intervals straddling
zero. The complete-window cohort (n=360) shows +0.47% at 5d (clustered t 2.60)
decaying to −0.35% at 63d, but that cohort is an earlier, non-random subsample —
it excludes every signal too recent to have a completed 63-day window — so it is
reported for completeness, not relied upon.

---

## 4. Limitations — read before citing

1. **Benchmark is raw SPY excess.** No beta or sector adjustment. These names skew
   high-beta; a beta-adjusted benchmark would move the long-horizon figures.
2. **One regime.** ~14 months, 2025-05 → 2026-07.
3. **Coverage.** 20 purchases dropped for missing prices; 36 of 670 symbols
   unavailable (foreign OTC lines, mutual funds, one CUSIP).
4. **Filer coverage is Quiver's, not Congress's.** 77 filers.
5. **The power calculation assumes filing events are independent.** They cluster in
   calendar time and share market-wide moves, so the true MDE is somewhat worse
   than 0.98%/signal. The 5-day conclusion is therefore *conservative* in direction
   but not exact.
6. **Null ≠ proof of absence.** This rules out an edge above ~0.64%/signal at 5
   days. A smaller edge could exist and would be untradeable after costs anyway.

---

## 5. Implications (proposals only — nothing here is adopted)

**5.1 Reorder the gated CH queue.** `congress.max_transaction_age_days = 45` is
currently first on the cheapest-falsification list. §3.4 undercuts its premise
directly. The earnings-hold policy carries no such problem and is the better
candidate to run first.

**5.2 Rewrite T6.** T6 currently fires on ≥30 completed trade cycles. §3.3 shows why
that trigger cannot deliver: cycle counts accumulate at a few per quarter and carry
~40% per-cycle variance. A signal-level power test reaches significance *now*, needs
no capital at risk, and can be re-run on a schedule. Proposed replacement: fire when
a powered signal-level test returns a null at the horizon the strategy actually
trades.

**5.3 The framework has no trigger for this class of evidence.** T1–T7 were checked;
none fires on "external analysis invalidates the thesis premise." T6 is keyed to
completed cycles, T7 to a drawdown halt. That gap is arguably how a system can
accumulate disconfirming evidence indefinitely without ever convening a review.

---

## 6. Reproduction

`scripts/research/signal_study/` — read-only, no imports into the running bot:

- `fetch_bars.py` — bulk Alpaca fetch, `Adjustment.ALL`, caches `bars_adj.csv`.
  Drops and retries on invalid symbols (one bad symbol rejects a whole batch).
- `study.py` — per-signal excess returns on both clocks; writes `study_rows.csv`.
- `robust.py` — clustering, Armstrong exclusion, fixed cohort, freshness, power.

Run in order from the repo root. Requires `.env` credentials; makes no writes to
`captrader.db`.
