# Insider-purchase study 2 — pre-declaration, paper-faithful classification

**Filed:** 2026-09-03, after `docs/INSIDER_STUDY.md` recorded study 1
abandoned at its power gate, and **before any forward return exists on any
insider event** (still true: `insider_gate.txt` reads ABANDON and no
`insider_returns.csv.gz` exists).
**Status:** PRE-REGISTRATION. A **new** study, not an amendment to study 1,
whose outcome stands.
**Motivation, stated plainly:** study 1's funnel showed that its
*purchases-only* classification rule left 24,689 of 31,019 events
unclassified and 5,269 opportunistic against 6,821 required. The rule in
Cohen, Malloy & Pomorski (2012) classifies on an insider's *trades*, not only
their purchases. This study asks the paper's own question. It is filed because
study 1 forbade switching rules after seeing the funnel — and because filing a
fresh pre-registration before any return exists is the honest way to ask it.

---

## 1. What changes, and what does not

**Only §2i changes.** Everything else is inherited from
`docs/INSIDER_PREDECLARATION.md` verbatim, including Amendment A1: the
population a–h, the $500K ADDV floor, the 2016-01-04 window, entry at the next
session's open, the 21-session primary horizon, SIP/ALL bars through the same
cache, the 0.347% floor, the equal-weighted primary, Driscoll–Kraay lag 21,
the jackknife-first rule, every secondary, the §6 power gate at n ≥ 6,821, and
the §7 decision rule. The same scripts run with one flag.

**§2i, as declared here.** An insider's *activity* is the set of
(year, month) in which they have any **open-market purchase or sale**
(`TRANS_CODE` P or S, non-derivative table, any Form 3/4/5 document including
amendments — an amended filing still evidences that a trade happened). An
owner is *classified* for a purchase in year Y if they were active in each of
Y−1, Y−2, Y−3; *routine* if active in the purchase's calendar month in each of
those years; otherwise *opportunistic*. The event-class rule A1.6 is
unchanged.

## 2. Pre-commitments specific to this study

1. **This is the last classification variant.** If the §6 gate fails again,
   the failure branch is `stop` and **no third rule is filed** on this
   population. The garden of forking paths ends here, by declaration.
2. **No multiplicity adjustment is claimed to be needed, and the reason is
   recorded:** study 1 computed no returns, so no hypothesis test has yet been
   run on this population. If this study reaches §7, it is the *first* test,
   at the declared α. Had study 1 produced a result, this study would owe a
   correction.
3. **The prior is unchanged at roughly one in three** for §7 condition 1 —
   and, per the study 1 Reviewer, that number is judgment, not measurement.
4. **Study 1's event table is not reused for the gate.** The funnel is re-run
   from the loader output with the new rule so every count is re-derived;
   the bars are the same cache file by construction (same request).

## 3. What exists at filing

The SEC archives and manifest (81 quarters); `insider_events.csv.gz` from
study 1 (levels only, no returns); the funnel and study scripts; a new
`activity()` loader that aggregates P and S trades to owner × year × month —
written after this document's §1 was fixed, and containing no return.

## 4. Sign-offs — inline, weaker than the panel-independence rule requires

- **🎯 PM** — Permitted under S13.1; a new pre-registration, not a reshape of
  a resolved one. Confirms pre-commitment 1 is the scope control.
- **🏗️ Architect** — One new loader function, one flag; no production module.
- **📈 Trading Expert** — This is the paper's rule; study 1's was stricter.
  Expects the gate to pass and the returns test to be the real question.
- **💻 Developer** — Same code path; the only new logic is the activity map,
  tested against the purchases-only map on identical input.
- **🔍 Reviewer** — Verified that no return exists at filing and that §1
  changes exactly one clause. Records that this study was motivated by
  study 1's funnel and that the record says so in its first paragraph.

## Outcome — 2026-09-03

**Gate: PROCEED** (n = 7,584 ≥ 6,821). **Verdict: FAILURE → `stop`,
pre-committed.** Primary 21-session excess −0.170%, DK lower 95% bound
−1.115% vs the +0.347% floor; jackknife stable; 2× slippage bound negative.
Full record in `docs/INSIDER_STUDY_2.md`. Per §2.1 no further classification
variant is filed. Measured dependence (DK×√n = 49.9%, 3.7× the naive SE) puts
the n needed for the declared margin near 68,900 — ~80 years of accrual.
