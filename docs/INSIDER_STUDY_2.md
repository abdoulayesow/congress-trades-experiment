# Insider-purchase study 2 — the paper's rule, run to the decision: `stop`

**Run:** 2026-09-03, minutes after `docs/INSIDER_PREDECLARATION_2.md` was
filed, on the same funnel, bars and scripts as study 1 with one flag.
**Gate:** PROCEED — primary n = **7,584** ≥ 6,821.
**Verdict:** **FAILURE → `stop`, pre-committed.** Primary 21-session
SPY-excess **−0.170%/signal**, Driscoll–Kraay lower 95% bound **−1.115%**
against a floor of +0.347%. Condition 1 fails; condition 3 fails; the
jackknife is stable.
**Standing:** per PREDECLARATION_2 §2.1 this was the last classification
variant. **No third rule is filed on this population.** The signal source is
retired with the congressional one.

---

## 1. What was run

`insider_funnel.py --all-trades` then `insider_study.py --all-trades`.
Identical to study 1 in every declared respect except §2i: an insider is
classified on any open-market purchase *or* sale in each of the three prior
years (the Cohen–Malloy–Pomorski rule), from a new owner × year × month
activity table (1,010,166 rows, 146,640 owners). Everything else — the
population a–h, the $500K liquidity floor, the 2016-01-04 window, entry at the
next open, SIP/ALL bars from the same cache file, the 0.347% floor, DK lag 21,
jackknife first, the §7 rule — is inherited unchanged. Instrument checks §9.1
(NVDA 10:1 split reads +0.75%) and §9.7 (T = 2,680 sessions, L/T = 0.78%)
passed and are printed in the output.

## 2. Funnel

Identical to study 1 through step h (39,009 events) and g (31,019). Step i
under the paper's rule: **opportunistic 7,584** · routine 1,221 · unclassified
22,214. Study 1's rule had left 24,689 unclassified; the paper's rule
classifies 2,500 more events and clears the gate with 763 to spare. Primary
by year: 2016 410 · 2017 525 · 2018 715 · 2019 642 · 2020 891 · 2021 879 ·
2022 1,089 · 2023 849 · 2024 582 · 2025 788 · 2026q1 214.

## 3. Result

**Primary** — opportunistic, a–i, 2016-01-04 →, equal-weighted, SPY-excess,
21 sessions, DK lag 21:

| | value |
|---|---:|
| n | 7,571 (0.2% of gated events lacked a full window — but see §4.6 on the 10.0% dropped for missing bars *before* the gate) |
| mean excess | **−0.170%** |
| median excess | −0.715% |
| hit rate | 46.3% |
| DK standard error | 0.574% |
| lower one-sided 95% bound | **−1.115%** |
| upper one-sided 95% bound | +0.774% |
| moving-block bootstrap 95% | [−1.684%, +0.682%] |
| session-clustered SE (no overlap correction) | 0.214% |
| jackknife max shift | 0.035% (COSM, 2022-10-24, +262%) — stable |

**Secondary** (reported, not cited for the verdict):

| arm | n | mean | DK SE | lower 95% |
|---|---:|---:|---:|---:|
| primary, 5 sessions | 7,580 | +0.041% | 0.238% | −0.351% |
| primary, 63 sessions | 7,562 | +0.092% | 0.764% | −1.164% |
| primary, beta-adjusted 21d | 7,246 | +0.042% | 0.683% | −1.081% |
| primary, non-overlapping 21d | 4,238 | −0.378% | 0.536% | −1.259% |
| unfiltered opportunistic (g removed) | 9,696 | −0.052% | 0.522% | −0.911% |
| of which **below** the ADDV floor | 2,125 | +0.369% | 0.547% | −0.532% |
| routine arm | 1,218 | −0.571% | 0.629% | −1.606% |
| unclassified arm | 22,203 | −0.167% | 0.554% | −1.079% |
| all classes, a–h | 30,992 | −0.184% | 0.532% | −1.059% |
| primary, ADDV-weighted (A1.3) | 7,571 | −0.228% | — | — |

Trimming the top and bottom 1% moves the primary to −0.277%; excluding
|x| > 100% to −0.258%. The median is negative at every horizon (5d −0.14%,
21d −0.72%, 63d −1.71%). By year the mean flips sign five times and 2020
alone is −3.28%; no year's median clears +1.6%.

## 4. Reading it — carefully

**The decision rule failed, and that is the verdict.** The rest of this
section is interpretation, kept separate so it cannot be mistaken for it.

1. **There is no evidence of an edge.** Every arm is within noise of zero;
   the primary's point estimate, median, hit rate and every robustness
   variant are on the wrong side of it. The opportunistic/routine split the
   paper found — routine ≈ 0, opportunistic strongly positive — does not
   appear: routine is −0.57%, opportunistic −0.17%, the difference well inside
   one SE.

2. **An effect of the published magnitude is excluded, narrowly — on this
   estimand, which is not the paper's.** The one-sided 95% upper bound on
   the primary is **+0.774%**, below 82 bp. But the paper's 82 bp is a
   value-weighted, factor-adjusted calendar-time portfolio alpha per month;
   this study's number is an equal-weighted raw SPY-excess per event over 21
   sessions on liquidity-filtered names. The two are comparable in scale, not
   identical in construction, so the honest sentence is: *no effect as large
   as the published one appears on the population a $5,000 follower could
   trade.* A post-publication effect of 0.34% (the screen's decayed figure)
   sits comfortably inside the interval and is neither supported nor ruled
   out. *(Caveat added on self-review 2026-09-04; the first draft overstated
   this as "the published effect is excluded.")*

3. **The test was not powered for the published effect, and the reason is
   the same structural fact CH-032 found.** The §6 gate assumed dependence
   inflates the standard error 2× (SIGNAL_STUDY's 7.86% × 2 = 15.7%). Measured,
   DK × √n = **49.9%** — inflation of **3.7×**, because 7,571 purchases in
   liquid names crowd into the same sessions and share the same 21-session
   market moves. At the measured dependence the MDE is **1.43%/signal** and the
   n required for the declared margin is **~68,900 events** — nine times what
   exists, roughly **80 years** of accrual. *The object generates evidence
   more slowly than any test this operator can run consumes it* — the exact
   sentence from CH-032, now true of a real, peer-reviewed anomaly tested on
   its own population at retail scale.

4. **The FRL 2025 direction is visible and not significant.** Events below
   the liquidity floor average +0.37%; events above it −0.17%. The gap is
   +0.54 pp with an SE near 0.8 pp. Whatever edge exists in insider purchases
   appears, as that paper says, where a $5,000 order is a meaningful share of
   the day's volume — and this study deliberately did not trade there.

6. **Survivorship exposure is larger than the gated figure shows.** §4 of
   the pre-declaration applied its 10% rule to events that *reached* the
   gate. Upstream, **5,288 of 52,996 tradable events (10.0%)** were dropped
   because Alpaca carried no bars, fewer than 30 sessions of history, or no
   bar on the entry session — and names without bars skew toward delisted
   and failed issuers. The bias runs *upward* on returns (survivors did
   better), so it makes a null stronger rather than weaker, but the
   pre-declaration's rule should have counted these and did not. *(Found on
   self-review 2026-09-04.)*

5. **The gate let an underpowered study through.** §6 used a prior sd from a
   different population's calendar. That is not a rule violation — the rule
   was to abandon if the *prior* MDE exceeded the margin, and it did not — but
   it means "PROCEED" was weaker than it read. The correction for a future
   pre-registration is recorded in §6.

## 5. Sign-offs — inline, weaker than the panel-independence rule requires

- **🎯 PM** — The pre-committed branch is taken; PREDECLARATION_2 §2.1 closes
  the population to further variants. Nothing opens the account. The thesis
  list in `NEXT_THESIS_SCREEN.md` now has zero survivors.
- **🏗️ Architect** — No production module touched, no adapter built, no new
  dependency. `research/data/bars.py`'s cache fix is the one durable code
  change and it is tested.
- **📈 Trading Expert** — Records the result as *no evidence of edge,
  published effect excluded, small residual not excluded, unmeasurable at
  this scale*. Declines to read the below-floor +0.37% as anything but a
  direction. Notes that every arm being negative on a 2016–2026 sample of
  liquid names is consistent with the anomaly having migrated to illiquidity,
  which is what FRL 2025 reports.
- **💻 Developer** — End-to-end path executed once; the `pct_change`
  deprecation surfaced by the run is fixed in the same commit. Returns table
  committed as `insider_returns_v2.csv.gz` for re-derivation.
- **🔍 Reviewer** — Verified the verdict line comes from the §7 rule and not
  from §4; that the DK SE, not the smaller clustered SE, was cited; that the
  upper-bound claim in §4.2 is one-sided at 95% and stated as such; and that
  §4.3's "80 years" is derived from measured quantities, unlike study 1's
  one-in-three prior. **No trigger is classified here.**

## 6. What a future pre-registration should do differently

**Calibrate the power gate on a placebo, not a prior.** The dependence
structure that made the SE 3.7× the naive figure is a property of the *event
calendar and the market*, not of the signal. It can be measured before any
signal return is read: take the same event dates, assign random tickers from
the same liquidity band, compute the same 21-session SPY-excess, and run the
same DK estimator. That yields the true SE for the design with the signal
blinded, and the gate can then be decided on a measured MDE. Study 2's gate
would have said ABANDON.

---

*Reproduce:* `venv/bin/python -m research.data.insider_history --activity`,
then `venv/bin/python -m research.studies.insider_funnel --all-trades`, then
`venv/bin/python -m research.studies.insider_study --all-trades`.
