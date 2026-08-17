# Conditional Selector Study — does congressional conditioning change what the technical layer is worth?

> **Status: EVIDENCE, not a CH. Filed 2026-08-15.** Produced by the read-only
> instrument admitted as STORY_MAP S13.1, during the CH-032 §5.6 cool-off. No
> config was touched, no dial moved, no trading-loop code path altered. Config
> hash `d9554cb5118753fd` unchanged; `execution.enabled: false` throughout.
>
> This document may be **cited by** a CH. It may never **be** one.
>
> Filed under the conditions the CH-032 Reviewer set as **C-V**. Every one of
> them exists because a number in an earlier draft was wrong.

---

## 0. Why this study exists

`SIGNAL_STUDY.md` measured the raw congressional population: powered null.
`SELECTOR_STUDY.md` measured the shipped trend rule on a broad
survivorship-safe universe over 10.2 years: powered null, CI excluding the bar.

The CH-031 Reviewer objected that both measure objects **adjacent to** the one
the system trades, and that treating them as thesis-killers is a category
error. The objection was correct and it survived SELECTOR_STUDY. The system
trades `congress ∩ technical ∩ Claude`, and a gate with zero unconditional
rank IC can still shift the conditional mean of a selected subpopulation —
that is what conditioning is *for*.

This study measures the conditioning directly.

---

## 1. What was measured, and what was not

**Measured:** the shipped trend rule (`price > SMA_50 AND SMA_10 > SMA_30`,
`strategy/technical.py:91-93`) on congressionally-disclosed purchases, at the
15-session horizon the system actually trades, against a matched control of
the same names on the same dates without a disclosure.

**Not measured, and the record must not imply otherwise:** the **volume**
filter (broken per CH-030 — measures elapsed session time; repair authorised,
expires 2026-09-07), the **earnings** filter (**43.5% of rejections** under
CH-025's reading rule — the second-largest rejector, with the strongest
a-priori mechanism, never tested), **ATR**, and the **Claude layer** (151
logged calls, never tested). Four of five filters and the entire AI layer
remain unmeasured.

---

## 2. Three runs, all preserved

Both the defective and corrected runs are kept so neither is quietly replaced.

| run | what it establishes |
|---|---|
| `trend_conditional.py` | the conditioned arm and the matched control |
| `control_era.py` | whether the control arm's result is period or universe |
| `m1_robustness.py` | whether any point estimate from the conditioned arm carries information |

**Universe/sample:** 958 distinct (ticker, disclosure_date) purchase events,
527 tickers, 102 disclosure dates, 134 filer-day clusters, 2025-06-14 →
2026-08-10. Panel layer reused **unchanged** — same `as_of` slice, next-open
entry, `_MAX_PLAUSIBLE_EXCESS` screen. Distinct cache labels.

### 2.1 Defect A — the truncation, and why the first result was wrong

`panel.build` drops any `as_of` within `max(horizons)+1` sessions of the
calendar end. With 21 in the horizon list this silently discarded every date
after ~2026-07-14 — **362 events, 37.8% of the sample, including 2026-07-21,
which alone carries 303 events (31.6%)**.

The truncated run reported congress trend-PASS **+1.508%, t=2.13** at 15
sessions, with a 95% lower bound of +0.122% against VISION §7's 0.121% floor.
**That number was an artifact and is withdrawn.** Re-run with the sample
restored, PASS is **+0.212%, t=0.25**.

**Defect F (fixed):** `max_h` controlled both which horizons were reported and
which dates entered the sample, so a researcher could move the sample by
choosing a horizon list. Rows are now gated on the horizon analysed *for that
row*.

### 2.2 The weighting trap — and why the corrected number was *also* wrong

The apparent collapse from +1.508% to +0.212% was itself an artifact, in the
opposite direction. `stats.clustered_mean` computes a **row-weighted** grand
mean; only the SE is cluster-robust. Armstrong is 35.4% of the congress arm in
one filer-day cluster, so re-admitting him moved the row-weighted arm means
across zero while the **cluster-weighted paired spread moved 0.22pp and
stayed positive** (+1.411% → +1.196%).

**Confirmed directly:** ex-Armstrong the paired spread is **+1.294%** against
+1.196% all — a 0.098pp difference on 35.4% of the rows.

Both errors were the same error — `SIGNAL_STUDY` §3.1's founding lesson, that
one filer-day is one observation — recurring twice more in one afternoon,
once in each direction.

---

## 3. Results

### 3.1 Congress arm vs control, 15-session traded horizon

| | mean | clusters | clustered se | DK se (L=4) | block boot 95% |
|---|---|---|---|---|---|
| CONGRESS paired spread | +1.196% | 50 | 1.350% | 1.114% | [−0.678%, +3.317%] |
| CONTROL paired spread | +0.875% | 83 | 0.239% | 0.499% | [−0.325%, +1.952%] |
| CONGRESS ex-Armstrong | +1.294% | 49 | 1.374% | 1.113% | [−0.490%, +3.649%] |

### 3.2 The interaction — the study's actual question

Two null marginals do not imply a null joint. The conjunction hypothesis is a
**difference-in-differences**: does conditioning on a disclosure change what
the trend rule is worth?

| clustering | congress | control | **interaction** | t |
|---|---|---|---|---|
| filer-day | +1.411% | +0.979% | +0.432% | 0.30 |
| date-only | +1.871% | +0.979% | +0.892% | 0.62 |
| **month (overlap-corrected)** | +1.336% | +1.113% | **+0.223%** | **0.08** |
| **DK (primary, L=4)** | +1.196% | +0.875% | **+0.321%** | **0.26** |

**Null under every estimator, and it is the only quantity in the file stable
across all three runs.** It weakens as the clustering becomes more honest, and
at 21 sessions it flips sign.

**Congressional conditioning adds nothing measurable over the same names on
the same dates — and the design could not have detected it if it added 7%.**

### 3.3 Period, not universe (`control_era.py`)

The control arm's +0.88%/15d could have meant the trend rule works on large
liquid names and SELECTOR_STUDY's universe choice buried it. If so, the `stop`
exhibit had no support. The test: the **same 527 names**, 2016-04 → 2025-04 —
entirely before any disclosure in our data — with **109 non-overlapping**
21-session rebalances, `_END` pinned.

| horizon | trend PASS | trend FAIL | paired spread | t |
|---|---|---|---|---|
| 5d | −0.049% | +0.137% | −0.179% | −1.27 |
| 10d | −0.055% | +0.325% | −0.381% | −1.86 |
| **15d** | **+0.040%** | +0.557% | −0.544% | −2.53 |
| 21d | +0.010% | +0.528% | −0.567% | −1.91 |

**The +0.88% does not survive out of period.** Corroborated independently by
the Architect re-slicing SELECTOR_STUDY's *own* panel by era: −0.39% full
window vs **+0.52%** in 2025-06 → 2026-06, same code, different universe. Two
universes, two methods, same localisation: **the 2025-26 window is a momentum
regime, and SELECTOR_STUDY stands.**

**Estimand relabelled (Reviewer, C-V vii).** The "paired spread" is the
**within-batch spread among multi-ticker filer-days**, not the population
spread. Requiring a cluster to hold both a PASS and a FAIL name drops every
single-ticker disclosure: at filer-day clustering **57 of 107 clusters are
dropped**, so fewer than half carry the estimate and the survivors are exactly
the batch filers — the same selection that produced SIGNAL_STUDY §3.1's
+1.23% → +0.09% collapse. Now counted in the output rather than silent.

**t suppressed on the arm means (Architect).** `clustered_mean` returns a
row-weighted grand mean whose SE is **non-monotone** as clusters coarsen —
congress 15d PASS reads 0.707% at 72 clusters and **0.604% at 13**. A variance
estimate that shrinks when 59 clusters are removed is measuring degrees of
freedom, not between-cluster variance. The spread and the interaction are
cluster-weighted and keep their t.

**Withdrawn claim (Reviewer, C-V ix).** An earlier draft read this as "the
shipped filter selects the worse half." **It does not support that.** PASS is
statistically indistinguishable from zero at all four horizons; every spread
is driven by the FAIL leg being positive — the dip-recovery artifact that
forward-looking universe construction predicts, since selecting names congress
bought *in 2025-26* conditions on their being prominent in 2026, making every
earlier dip an ex-post recovery.

**What survives:** on the 527 names the system trades, across 109
non-overlapping clusters and nine years, **the trend rule delivers zero excess
versus SPY**, MDE 1.79%. That closes the *universe* half of the category-error
objection.

### 3.4 Does any point estimate here carry information? No.

Leave-one-cluster-out jackknife over filer-days, 15 sessions:

- full-sample mean **+1.196%**, DK se 1.114%
- jackknife range **[+0.674%, +1.808%]**, span 1.133%
- max-influence cluster: **Nancy Pelosi, 2026-06-23** — *not* the 33%-weight one

**Dropping one of fifty clusters moves the estimate by 51% of its own value,
and the identity of the most influential observation is unpredictable.** The
pre-registered reading fires: **this sample measures nothing.** Neither `stop`
nor `continue` may cite a point estimate from it.

### 3.5 Rank IC — no power, reported as such

Conditioned momentum-score rank IC: +0.024 / +0.017 / +0.025 / +0.004, se
≈0.074–0.081 on 45 clusters, **MDE ≈0.21** against a 0.045 bar. Median tickers
per disclosure date is 3.0, and `spearman_ic` on three points takes values in
{−1, −0.5, 0, +0.5, +1}. **Underpowered ~5×. Not measurable at this n**, in
neither direction.

---

## 4. The terminal finding — how long would this take?

**G accrues in non-overlapping calendar blocks, not filer-days** (Reviewer's
ruling). DK exists to correct for serial dependence among these observations;
projecting accrual on the *uncorrected* count concedes the correction and then
ignores it. Collapsing filer-days to months roughly doubles the SE (1.350% →
2.693%), which is the measured price of that dependence.

| effect | clusters needed | at 16.4 blocks/yr | at 12 months/yr |
|---|---|---|---|
| 2.5%/signal | ~118 | 7.2 years | 9.8 years |
| 1.0%/signal | ~739 | 45 years | 62 years |
| **0.25%/signal — VISION §7's bar** | **~11,800** | **720 years** | **985 years** |

*(An optimistic filer-day scaling gives 1.6 / 10.0 / 160 years. Both are
reported; the calendar-block figures govern.)*

**At the effect size that actually governs this system, the conditioned test
needs O(10⁴) clusters.** This is the same structural fact as SIGNAL_STUDY
§3.3's *"the 21-day test needs another ~32 years"* and the VISION §7 gate's
n≈3,405, now confirmed on the **admitted** population:

> **At the effect sizes this strategy would need and the return variance it
> faces, no test this system can run — raw or conditioned — resolves the
> question within a human lifetime.**

---

## 5. Limitations

1. **One filter of five.** Volume, earnings, ATR and Claude untested (§1).
2. **Forward-looking universe** in `control_era.py` (§3.3). Conditions both
   arms, so the paired spread is partly protected and the *levels* are not
   interpretable.
3. **Overlapping windows** in `trend_conditional.py`. Disclosure dates arrive
   ~20/month; 15-session forward windows overlap heavily. Month clustering is
   the coarsest honest correction and collapses the sample to 13 clusters,
   below `stats.MIN_CLUSTERS`. **The design cannot be fixed at this sample
   size** — 14 months contains ~19 independent 15-session windows.
4. **Estimator instability.** Three estimators of one quantity span 0.50% to
   1.35%. When the variance model is what is in dispute, none adjudicates;
   the jackknife, which assumes no variance model, is the one to trust.
5. **Pre-declaration errors, both disclosed.** The declared DK lag of 15
   sessions violated L ≪ T at T≈50 and was re-run at L=4. Two implementation
   bugs found on audit and fixed: `acc/T` where `acc/npair` was required
   (which annihilated the serial-correlation correction and returned an i.i.d.
   SE wearing a HAC label), and bootstrap blocks sliced in observations rather
   than sessions (which over-blocked ~5×). Pre-corrected figures are preserved
   in `CONDITIONAL_RESULTS.txt`; `M1_PREDECLARATION.md` is part of the record.
6. **Alpaca INACTIVE coverage thins pre-2016**, leaving residual survivorship
   in `control_era.py` — biasing *against* its finding.

---

## 6. What this does and does not license

**Licensed:** the congress × trend interaction is null under every estimator
(t = 0.08–0.30). The trend rule delivers zero excess on the traded universe
across nine years and 109 independent clusters. The conditioned test cannot
resolve the governing effect size on any human timescale.

**Not licensed:** that the *thesis* is falsified. Four of five filters and the
entire Claude layer have never been measured. Five completed trade cycles
against RISK_RESEARCH §3.5's floor of 30 means T6 does not fire and "the
thesis expressed itself and it loses" remains unavailable.

The honest statement is CH-031's, unchanged and now better supported:
**neither falsified nor intact — no demonstrated edge, three powered or
partial nulls on the components that could be measured, and a conjunction
that is unmeasurable rather than measured.**
