# Insider-purchase study — abandoned at the power gate, as pre-committed

**Run:** 2026-09-03, the same day `docs/INSIDER_PREDECLARATION.md` was filed
and merged (`213658f`).
**Outcome:** **ABANDONED at §6.** The primary population is **5,269 events**
against a declared requirement of **6,821**. Per the pre-declaration and
VISION §7 requirement 2, the study was abandoned rather than weakened, and
**no forward return was computed on any insider event.**
**Status:** EVIDENCE. The pre-registration's failure branch is `stop`. The
signal source is retired for now under the directional rule; the test itself
remains valid and can be re-run, unchanged, when the declared n accrues (§4).

---

## 1. What was run, in order

Everything below was executed by `research/studies/insider_funnel.py` from the
SEC's own bulk data (`research/data/insider_history.py`, 81 quarterly archives
2006q1 → 2026q1, 4,402,307 submissions, SHA-256 manifest committed at
`research/data/archive/insiders_manifest.json`). The parsed frame is 31 MB and
regenerable from the manifest, so it is gitignored; the event table the gate
was decided on (`insider_events.csv.gz`, 39,009 rows) is committed.

`research/studies/insider_study.py` — the returns, estimators and decision
rule — exists, is tested, and **was not run**. It refuses to start unless the
gate file reads `PROCEED`.

## 2. The funnel — declared order, every count printed

| step | condition (INSIDER_PREDECLARATION §2) | survivors |
|---|---|---:|
| — | code-P acquisition rows, all quarters | 1,293,691 rows |
| a | original Form 4 (`DOCUMENT_TYPE = 4`) | 1,235,677 |
| c | common equity by `SECURITY_TITLE` | 1,198,241 |
| — | symbol present | 1,194,810 |
| e | transaction value ≥ $5,000 | 786,118 |
| f | Director or Officer (TenPercentOwner-only excluded) | 365,543 |
| — | filing date ≥ 2016-01-04 (A1.2) | 152,908 |
| — | **collapsed to issuer × filing-date events** | **73,755 events** |
| d | symbol in Alpaca's active + delisted universe | 52,996 |
| — | entry bar exists and 30 sessions of history | 47,708 |
| h | entry open ≥ $5 | 39,009 |
| g | ADDV(30) ≥ $500,000 (100 × the $5,000 stake) | 31,019 |
| i | **opportunistic** (Cohen–Malloy–Pomorski, purchases-only rule) | **5,269** |

Owner class after g: unclassified **24,689** · opportunistic **5,269** ·
routine **1,061**. Bar availability: 2,074 events had no bars at all, 3,055
lacked 30 sessions of pre-filing history, 159 had no bar on the entry session.

Primary events by filing year: 2016 206 · 2017 366 · 2018 489 · 2019 403 ·
2020 561 · 2021 716 · 2022 808 · 2023 623 · 2024 379 · 2025 567 · 2026q1 151.
Median ADDV in the primary set is **$6.8M**; median transaction **$93K**;
927 distinct issuers; 1,987 distinct entry sessions.

## 3. The gate

```
primary n = 5,269      required n = 6,821
prior sd (SIGNAL_STUDY 21d × 2.0) = 15.72%   ->   MDE = 0.538%
published effect − floor = 0.82 − 0.347 = 0.473%
ABANDON — do not compute returns
```

At this n the smallest effect the declared test could detect with 80% power
is **0.538%/signal above the floor**, and the published effect sits **0.473%
above it**. A test that cannot see the effect it is looking for does not get
to report a null, and it does not get to report a positive either. **It
reports that it could not see, and stops.**

Two things were available and were **not** done, because §6 forbids them:

- **Weakening a filter to reach n.** The step that cut hardest is i — the
  Cohen–Malloy–Pomorski classification as declared here uses *purchases only*
  in each of the three prior years, and most insiders do not buy every year
  (24,689 events are `unclassified`). The original paper classifies on all
  trades, buys and sells, which would classify far more owners. That would
  almost certainly clear the gate. It is exactly the move §6 rules out after
  the funnel has been seen, and the directional rule allows an early
  resolution only toward `stop`.
- **Measuring the sd to re-argue the gate.** The prior sd is an assumption
  from a different population; the true sd on liquid insider names might be
  lower, which would lower the MDE. Finding out requires computing returns,
  which is what the gate forbids. The sd cannot be measured without seeing
  the result it would be used to justify.

## 4. What this outcome is, and is not

**It is not a null.** No return was computed. Nothing here says opportunistic
insider purchases do or do not carry an edge for a $5,000 follower in liquid
names. The literature's claim is neither confirmed nor contradicted.

**It is the pre-registration working.** The screen said this candidate was
*testable, not promising*, and the Trading Expert's sign-off said the power
gate was where it would most likely end. It ended there, before anyone could
be tempted by a number.

**The test is re-runnable, unchanged — but the "when" below is superseded.**
The shortfall is **1,552 events**. The primary population accrued **~618
events a year** over 2021–2025, so the *declared* n would exist around
2029-Q1. **Corrected 2026-09-04 after study 2:** the declared n rested on a
prior standard-error inflation of 2×; study 2 measured **3.7×** on this
population (`docs/INSIDER_STUDY_2.md` §4.3). At the measured dependence the n
required for the declared margin is ~68,900, which at 618/yr is **~110
years**. A 2029 re-run would pass the gate as written and be underpowered by
the same factor study 2 was. **Do not re-run in 2029 on the unchanged
pre-declaration; any re-run needs the placebo-calibrated gate of
`INSIDER_STUDY_2.md` §6, which is a new pre-declaration.** The honest "when"
for this thesis is therefore the same as the congressional one.

**A different question may be asked, but only as a new pre-registration.**
If the operator wants the all-trades classification — the paper's own rule —
that is a *new* pre-declaration, filed before any return exists (still true
today, since none does), stating plainly that its motivation was this funnel.
It would be a legitimate second study. It is not this one.

## 5. Instrument checks discharged (§9)

| # | check | result |
|---|---|---|
| 2 | cache key covers the full request | fixed in `bars.py`; `tests/test_research_bars_cache.py` (4 tests) |
| 3 | entry keyed on `FILING_DATE` | funnel: entry = first calendar session > filing date; median lag 2d |
| 4 | one issuer-day = one event | funnel collapse; 152,908 rows → 73,755 events |
| 5 | funnel printed at every step | §2 above |
| 6 | ZIP manifest verified before parse | 81 archives, SHA-256 each, re-verified on every run |
| 1, 7 | split check, DK lag print | live in `insider_study.py`; **not exercised**, the study did not run |

Three defects in the pre-declaration were found by these checks *before* any
data was read and are recorded as Amendment A1: the feed (SIP, not IEX — IEX
history is absent and its volume is a 3% sample), the window (Alpaca history
starts 2016-01-04, not 2013), and market-cap weighting (no source; replaced by
ADDV weighting). Each is the "use the claim, don't cite it" rule from
`FINAL_RETROSPECTIVE` §5, applied at the front.

## 6. Sign-offs — inline, weaker than the panel-independence rule requires

- **🎯 PM** — The failure branch was pre-committed and is being taken. No
  story is added; S13.1 covered the study. Confirms the *only* open path is a
  re-run at the declared n or a new pre-registration, and that neither opens
  the account.
- **🏗️ Architect** — No new dependency; no production module touched;
  `data/insiders.py` was never created. The 650 MB of SEC archives sit in the
  gitignored cache and are covered by `deployment/archive_artifacts.sh`.
- **📈 Trading Expert** — The gate failed on classification, as predicted.
  Records for the operator that the purchases-only rule was the study's own
  choice, stricter than the paper's, and that a paper-faithful rule is a
  legitimate *new* study. Does not recommend for or against filing it.
- **💻 Developer** — 606 tests pass. `insider_study.py` is exercised only by
  unit tests on its estimator; its end-to-end path is unexecuted and should
  be treated as such if it is ever run.
- **🔍 Reviewer** — Verified that the gate file reads ABANDON, that no
  `insider_returns.csv.gz` exists, and that no number in this document comes
  from a forward return. Records that the sd prior is a stated assumption
  and that §3's second bullet is the correct refusal. **Nothing here is a
  trigger classification.**

---

*Reproduce:* `venv/bin/python -m research.data.insider_history` then
`venv/bin/python -m research.studies.insider_funnel`. Requires
`SEC_USER_AGENT` in the environment and an Alpaca key with historical data.
