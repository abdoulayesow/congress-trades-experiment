# Full-History Conditional Study — does a congressional disclosure change what the technical layer is worth?

> **Status: EVIDENCE, not a CH. Filed 2026-08-15.** Read-only instrument
> (STORY_MAP S13.1). No config touched, no dial moved, no trading-loop path
> altered. Config hash `d9554cb5118753fd` unchanged; `execution.enabled:
> false` throughout. CH-032's operator decision was PENDING when this ran.
>
> This document may be **cited by** a CH. It may never **be** one.
>
> Built on the CH-032 Architect's recommendation and audited by them after the
> fact. Three of their corrections are applied below; the largest made the
> null **stronger**, not weaker.

---

## 0. The instrument defect that made this possible — and that should have been found in Sprint 1

`data/congress.py:17` reads `https://api.quiverquant.com/beta/live/congresstrading`,
which returns the most recent **~1,000 rows**. That is the entire reason
`captrader.db` holds 14 months of disclosures.

`/beta/bulk/congresstrading`, on the same API key, returns **115,207 rows back
to 2015** — **36,518 purchase events, 3,499 tickers, 263 filers, 3,942
filer-day clusters.**

Every politician-quality decision this project ever made — CH-022's
track-record gate, CH-006's amount floor, CH-011's staleness widening — was
reasoned about on 14 months and 77 filers while 11 years and 263 filers sat
behind a different path on the same credential. **This is an instrument defect
of the same class as the volume partial bar (CH-030) and the freshness clock
(CH-024), and it belongs in the ledger as one.**

It is also the second circular-gate finding of this project. `docs/CONDITIONAL_STUDY.md`
concluded the conditional test was unpowerable — 13 non-overlapping clusters
against a floor of 20, with accrual projections running to decades. Every one
of those statements was true of *the bot's ingestion window*, not of the data.
The instrument capable of answering the founding question was one API path
away for the whole life of the project.

---

## 1. Design

| | |
|---|---|
| **Universe** | 1,874 tickers with ≥3 purchases (94.2% of events). Deterministic, applied to **both arms**, differenced away. |
| **Bars** | 2014-06 → **2026-08-14, pinned.** 3.87M rows / 1,709 symbols. SPLIT for indicators, ALL for returns — verified distinct (67% of closes differ). |
| **Rebalances** | Every **21 sessions, non-overlapping.** Windows are `[i+1, i+22]` and `[i+22, i+43]` — they touch at one point and do not overlap. The overlap defect that limited the 14-month study is removed by construction, not corrected for. |
| **CONGRESS** | tickers with a purchase **Filed** in (t−21, t] — disclosed since the last rebalance and actionable at t |
| **CONTROL** | every other ticker in the same universe at the same t |
| **Signal** | the bot's own shipped rule via `strategy.technical.calculate_indicators` |
| **Estimand** | the **paired difference-in-differences** |
| **Realised** | 123 rebalances, 2016-04-05 → 2026-06-12; 177,819 panel rows; 24,109 congress rows; **123/123 rebalances carry ≥1 fresh disclosure** |

**`Filed`, never `Traded`** — only the filing date is observable to a trader.
Population lag over the full archive: **median 28d**, mean 50, p10 10, p90 56.
*(Correcting a figure this study originally repeated: CH-024's "122 days" is a
property of Alan Armstrong's July 2026 batch — n=320, median 116d, 33% of the
sample the bot was then holding — not of congressional disclosure. CH-024 and
the ledger state it correctly and scoped; the over-generalisation was this
study's alone.)*

---

## 2. Result

**The interaction includes zero at every horizon.**

| horizon | CONGRESS spread | CONTROL spread | **INTERACTION (paired)** | se | t | MDE | 95% CI |
|---|---|---|---|---|---|---|---|
| 5d | −0.297% | −0.133% | **−0.163%** | 0.098% | −1.67 | **0.275%** | [−0.355%, +0.029%] |
| 10d | −0.318% | −0.206% | **−0.112%** | 0.149% | −0.75 | 0.419% | [−0.404%, +0.180%] |
| **15d (traded)** | **−0.309%** | **−0.357%** | **+0.048%** | 0.176% | 0.27 | 0.495% | **[−0.297%, +0.393%]** |
| 21d | −0.404% | −0.277% | **−0.127%** | 0.191% | −0.66 | 0.538% | [−0.502%, +0.249%] |

**Paired, not quadrature-summed** (Architect correction). The arms are computed
on the same 123 rebalance dates and share each date's market regime —
measured ρ 0.74–0.83 — so treating them as independent inflates the interval
~2×. Since an inflated SE makes a null look *weaker*, this correction buries
the interaction deeper rather than rescuing it. It also changes the power
claim: resolution is **16× finer** than `CONDITIONAL_STUDY.md`, not 9×.

**At 5 days the MDE is 0.275%** — essentially at VISION §7's 0.25% bar. This is
the first design in this project's history powered close to the effect size
that actually governs it, and it returns −0.163%.

The point estimate's sign flips across horizons (−0.163, −0.112, +0.048,
−0.127): the signature of noise around zero.

---

## 3. The period effect, now identified from four directions

`CONDITIONAL_STUDY.md`'s control arm read **+0.88%/15d, t=4.10**, which looked
like it might contradict SELECTOR_STUDY. It does not.

| design | universe | window | 15d paired spread |
|---|---|---|---|
| SELECTOR_STUDY | 711 strided, survivorship-safe | 2016–2026 (123 rebalances) | **−0.390%** |
| its pre-era slice | same | 2016–2025 (110) | −0.50% |
| **this study's control** | **1,874 congress-favoured** | **2016–2026 (123)** | **−0.357%** |
| CONDITIONAL_STUDY control | 527 congress-favoured | 2025-06 → 2026-07 (13) | **+1.113%** |
| SELECTOR_STUDY, that window | 711 strided | same 13 rebalances | **+0.517%** |

Two **disjoint universes** on an **identical 123-date grid** agree to **0.03pp**
at the traded horizon, and every horizon agrees inside one standard error. Both
also agree with each other in the recent window — and disagree with themselves
across windows. That is a period effect, cleanly identified, and it is not
congress-specific. The t=4.10 was a momentum regime.

*(Comparison corrected: SELECTOR_STUDY's published −0.16%/−0.21% are unpaired
pooled-mean differences. Compared like-for-like against the paired estimator,
it is −0.390%.)*

---

## 4. What the record states about the trend rule's sign

Across four designs the point estimate at the traded horizon is negative in
every one, ranging −0.16% to −0.50%. **No single estimate clears a
multiplicity-corrected threshold** (four correlated horizons put the bar near
|t| > 2.50), and **no claim is made that the filter is a negative selector.**

What the record states is narrower and sufficient: **there is no design, at any
sample size yet run, in which it is positive out of period.**

---

## 5. Limitations

1. **Resolution, stated exactly.** The design excludes an interaction above
   ~0.4% at the traded horizon and **cannot resolve one at the 0.25% bar**
   there (MDE 0.495%); at 5 days it very nearly can (0.275%). The claim is
   *"indistinguishable from zero at 0.5% resolution"*, not *"proven zero."*
2. **Estimand.** The ≥3-event floor is applied to both arms and differenced
   away, so this measures **the marginal value of a fresh filing**, not the
   value of congressional interest. A persistent level effect from congress
   favouring large-cap quality is absorbed into both arms. **A null here does
   not rule out "congress-bought names are good names."**
3. **One filter of five.** Volume (broken, CH-030), earnings (43.5% of
   rejections), ATR and the Claude layer remain unmeasured.
4. **Window mismatch, immaterial.** The 21-session congress window (~30
   calendar days) is wider than the shipped `max_disclosure_age_days = 14`. If
   freshness mattered this would dilute the congress arm toward the control —
   but SIGNAL_STUDY §3.4 measured lag-vs-return at pearson +0.027, so the
   dilution is immaterial. Stated rather than left unremarked.
5. **Symbol screen drops 1.9%**, evenly across every year (no era bias). 467
   are dot/dollar class shares; the `$`-suffixed are preferreds (correctly
   dropped), the dotted are real (`BRK.B`, `BF.B`, `HEI.A`, ~0.4% loss).
6. **Deny-list drops 1.7% of purchases**, of which genuine equity mis-drops
   (a few `CS` rows carrying ABBV/AMAT/AMZN) total ~50 rows, **0.09%**.
7. **An allow-list would have deleted 2014–2017 entirely** — those years carry
   2,655 / 2,165 / 3,098 / 4,197 blank-`TickerType` purchases against **zero**
   `ST` rows. Hence a deny-list.
8. **Reproducibility bug, found and fixed.** The module returned **17,185
   events on a fresh fetch and 38,643 from cache**: `TickerType` is NaN on 60%
   of the archive, and a CSV round-trip turns `None` into `NaN`, so an
   allow-list containing the string `"NAN"` diverged between paths. Normalised
   in one place on both paths. This is the failure `bars.py` normalises dates
   to prevent, reintroduced one module over.
9. **Third occurrence of the cache-key defect.** `bars.fetch` keys on `label`
   alone; the label now hashes the universe. Across `bars.py`,
   `trend_conditional.py` and here, this belongs in the invariance suite as a
   **harness-level** invariant, not three separate point fixes.
