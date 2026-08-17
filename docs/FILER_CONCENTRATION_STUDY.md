# Filer Concentration Study — is the residual edge politician-concentrated?

> **Status: EVIDENCE, not a CH. Filed 2026-08-15.** Read-only instrument
> (STORY_MAP S13.1). No config touched, no dial moved, no trading-loop path
> altered. Config hash `d9554cb5118753fd` unchanged. CH-032's operator
> decision was PENDING when this ran.
>
> Run at the CH-032 Architect's request as the one condition they said they
> would accept attaching to a `stop` verdict. **The condition is discharged:
> no filer subset's lower bound clears zero, at any eligibility floor or any
> split date.** Their vote was unchanged and they named no further condition.

---

## 0. Why this could not be tested before

`RISK_RESEARCH.md` §3.6 locates whatever survived the STOCK Act in **filer
identity**: the residual is *"small, fragile, and politician-concentrated."*
`STRATEGY_REVIEW.md` §3.3 lists politician concentration as a reshape
candidate. It is the **only §3.3 candidate with research backing**, and it had
never been tested — 77 filers over 14 months cannot support a per-filer
estimate.

Quiver's bulk endpoint supplies **263 filers and 3,942 filer-day clusters over
11 years** (see `FULL_HISTORY_STUDY.md` §0 for the instrument defect that kept
this out of reach). 218 filers survive into the panel across 123 rebalances.

---

## 1. Design — a persistence test, not a search

Testing 263 filers and reporting the best manufactures an edge from noise: the
maximum of 263 draws clears +2 SE routinely. **A strategy could not trade that
anyway** — filers must be picked on *past* data. So:

    FORMATION   rank filers on trend-confirmed excess, first period only
    TEST        measure the top-K out of sample, second period only

**Quantity.** For each (filer, rebalance): the mean 15-session excess of that
filer's fresh trend-PASS names, **minus the same-date control-PASS mean**
(trend-PASS names with no fresh disclosure from anyone). Every filer is
measured against the same bar on the same date. This differences out the
rebalance date, which matters because this review has established that the
dominant term in these panels is **regime** — a filer measured against an
absolute bar would mostly re-measure 2021 versus 2018.

**Both dials are reported at every setting.** An earlier version fixed the
eligibility floor at 5 and the split at one date and reported the result as a
measurement. It was not one — see §3.

---

## 2. Result

**Primary: floor ≥8, split 2021-06-30 (the 63/60 midpoint).**

| subset | test mean | cl | MDE | 95% CI | **paired vs ALL filers** | CI |
|---|---|---|---|---|---|---|
| top-5 (3 survive) | −2.708% | 9 | 5.57% | [−6.476%, +1.059%] | −3.361% | [−7.244%, +0.523%] |
| **top-10 (6)** | **−0.257%** | **59** | **1.65%** | **[−1.174%, +0.659%]** | **−0.345%** | **[−1.233%, +0.542%]** |
| **top-25 (14)** | **−0.111%** | **60** | **1.54%** | **[−0.726%, +0.505%]** | **−0.204%** | **[−0.695%, +0.287%]** |

**Every interval includes zero, and every point estimate is negative.** The
concentrated subsets do not beat following every filer.

The `vs ALL` column is **paired** per rebalance date. top-K and ALL sit on
overlapping dates and are strongly correlated, so an unpaired comparison has
no valid SE — the third instance of that defect in this review, corrected here
as it was in `FULL_HISTORY_STUDY.md`. Note also that ALL *contains* top-K, so
the difference is attenuated toward zero; it runs against the concentration
hypothesis either way.

---

## 3. The two dials, and why neither may be reported alone

### 3.1 Eligibility floor — this study's one real defect, now governed

| floor | eligible | top-10 test | clusters | MDE | 95% CI |
|---|---|---|---|---|---|
| ≥5 | 62 | **−2.303%** | **10** | 5.15% | [−5.775%, +1.168%] |
| **≥8 (primary)** | 45 | **−0.257%** | **59** | 1.65% | [−1.174%, +0.659%] |
| ≥12 | 39 | −0.174% | 59 | 1.61% | [−1.088%, +0.739%] |
| ≥15 | 32 | −0.202% | 59 | 1.57% | [−0.933%, +0.529%] |

**One notch on an arbitrary dial moved the point estimate by 9× and the cluster
count by 6×.** The −2.3% is a measurement of the floor, not of concentration.
**The floor-5 top-5 and top-10 rows are withdrawn, not caveated.** The answer
is stable across every floor from 8 to 15, and the primary is the lowest floor
at which it stabilises.

**Partial mechanism, stated to its actual limit.** At floor 5 the ranking
selects volatility: top-10 within-filer sd 9.05% against a pool of 5.29%, so
the noisiest filers sort to the top and regress from a tail-selected position.
At floor ≥8 that story is **weaker and should not be asserted** — two of the
top three (Perlmutter 3.93%, Comstock 3.49%) sit *below* the pool's 4.37%, and
only Langevin (9.33%) is clearly volatility-selected. The mechanism explains
the floor-5 artifact; it does not fully explain the floor-8 result, which is
simply small and imprecise.

### 3.2 Split date

| split | eligible | top-10 test | cl | persistence IC | n |
|---|---|---|---|---|---|
| 2020-06-30 | 42 | −0.039% | **71** | −0.1645 | 29 |
| 2021-01-01 | 44 | −0.054% | 60 | −0.2752 | 30 |
| **2021-06-30 (midpoint)** | 45 | −0.257% | 59 | **−0.4325** | 26 |
| 2022-01-01 | 49 | −0.708% | 53 | −0.4738 | 25 |
| 2022-06-30 | 50 | −0.306% | 44 | −0.1248 | 22 |

top-10 ranges −0.039% to −0.708%; **all five are small and negative, and none
clears zero.** The conclusion does not depend on the split.

**No evidence of split-shopping, and the record can check it:** 2022-01-01
gives both a more negative top-10 and a more negative IC than the date chosen.
A design reverse-engineered toward "concentration is bad" picked the wrong one.
2021-06-30 is the near-exact midpoint at 63 formation / 60 test rebalances.

---

## 4. Persistence — the actual question

Formation-to-test rank correlation ranges **−0.12 to −0.47** across the five
splits, negative in every one. At n=22–30 filers the Spearman SE is ~0.19, so
**no split produces a significant correlation in either direction.**

> **The finding is that there is no evidence of positive persistence in filer
> performance.** The record makes **no claim that filers anti-predict.** The
> negative point estimates are consistent with regression from a rank-selected
> subset, which is a property of the ranking procedure rather than of the
> filers.

This is the third time in CH-032 that a significant-looking negative result has
been declined — after the `control_era.py` negative-selector claim and the
5-day congress spread. The consistency is worth more than any of the three
individual claims would have been.

---

## 5. What this licenses

**Licensed:** ranking 45–62 filers on eleven years of formation data and
following the top decile out of sample returns **−0.26%** against a same-date
benchmark on 59 clusters, stable across every floor from 8 to 15 and every
split tested. The paired difference against following *every* filer is
**−0.345% [−1.233%, +0.542%]**. **There is no stable subset to concentrate on,
at a resolution of ~1.5–1.7%/signal.**

**Not licensed:** anything at the 0.25% bar. MDE 1.54–1.65% is **6× the bar**.
Nor that filer identity is irrelevant in principle — only that no *tradeable*
selection rule built on past filer performance beats the pool at this
resolution.

**Scope:** this measures the trend-confirmed subset, which is what the system
trades. It does not measure filer skill on their whole book.

---

## 6. Consequence for `STRATEGY_REVIEW.md` §3.3

With this filed, the reshape branch is empty:

| §3.3 candidate | status |
|---|---|
| **Politician concentration** | **measured null (this study) — was the only candidate with research backing** |
| Cadence realignment | measured dead — SIGNAL_STUDY §3.4: lag vs 21d excess pearson +0.027, wrong sign |
| Signal-source diversification | not a reshape — a different system, requiring a VISION amendment |
| Retire to observation-only | the incumbent state |

Every candidate is now measured null, out of scope, or the status quo. This
does not change CH-032's verdict — it removes what a future operator could
reach for without new evidence.
