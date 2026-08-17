# M1 — pre-declaration, written before the run

**Filed 2026-08-15, before executing `m1_robustness.py`.** Required by the
CH-032 Reviewer: *"Pre-declare before running, in writing, which is primary —
that is the same discipline this entire review is about, applied to
ourselves."*

## Estimators

**PRIMARY: Driscoll–Kraay, Bartlett kernel, lag = 15 sessions**, on the
date-indexed conditioned panel. Named by the Reviewer as primary because
disclosure dates are irregular and clustered, which is the case DK is built
for.

Because the dates are irregularly spaced, autocovariances are formed over
**session-distance** between observation dates rather than over observation
index — γ(j) accumulates pairs exactly j sessions apart, Bartlett weight
w_j = 1 − j/(L+1), L = 15. This is the irregular-spacing form of DK. Stated
here so the choice cannot be presented as neutral after the fact.

**CHECK, reported but not cited as primary: moving-block bootstrap**, block
length 15 sessions, 2,000 resamples, percentile CI.

**Forbidden, per the Reviewer:** running several and reporting the narrowest.
Every estimator run appears in the output. The verdict cites DK.

## Quantity

The **paired spread** (per-cluster PASS mean − FAIL mean) on the congress arm
at the **15-session traded horizon**, and the **interaction** (congress spread
− control spread). Cluster-weighted, not row-weighted — the Reviewer
demonstrated that the row-weighted grand mean in `clustered_mean` lets one
33%-weight cluster carry the estimate across zero.

## Also run, ahead of the SE work because cheaper and more decisive

1. **Leave-one-cluster-out jackknife** over filer-days, 15d, both estimators,
   with the max-influence cluster **named**. Pre-registered reading: if
   dropping one cluster moves the estimate by more than its own SE, the
   sample is not measuring anything and the HAC is moot.
2. **All vs ex-Armstrong side by side**, per SIGNAL_STUDY §3.1 precedent.

## Defect F, fixed in the same commit

`max_h` currently controls both which horizons are reported and which dates
enter the sample, so a researcher can move the sample by choosing a horizon
list. Each row is now gated on the maximum horizon **actually analysed for
that row**, so the 21d column is reported on its own smaller sample rather
than silently truncating the 15d one.

## Pre-registered interpretation

Declared now so it cannot be fitted to the output:

- The Reviewer's flip condition to `stop` is met if the required cluster count
  for even a **2.5%/signal** effect exceeds a decade of accrual.
- A jackknife range wider than one SE means **no point estimate from this
  sample carries information**, and neither `stop` nor `continue` may cite one.
- A DK SE materially **narrower** than the month-clustered SE is expected
  (month clustering is the conservative bound) and is not itself evidence of
  anything.
