# External corroboration — evidence from outside this repository

**Filed:** 2026-09-02, alongside the operator's acceptance of CH-032 `stop`.
**Status:** EVIDENCE. This document records findings; it does not carry a verdict.
**Scope:** read-only. No config, prompt, code, DB or trading-path change.

---

## Why this document exists

Every null this project has produced was produced **by this project, on its own data**:
`SIGNAL_STUDY`, `SELECTOR_STUDY`, `FULL_HISTORY_STUDY`, `FILER_CONCENTRATION_STUDY`.
Four powered nulls sharing one dataset, one collection path, one operator and one
set of instrument defects is four measurements, but it is not four *independent*
measurements. A defect in `data/congress.py` or in the bar cache would propagate
to all four. CH-024 and CH-030 both found exactly that class of defect.

The findings below are the first evidence in the record that is **independent of
this repository's instruments entirely** — different data, different
implementers, different capital, peer review in one case. They arrived between
the CH-032 panel's conclusion (2026-08-15) and the operator's signature
(2026-09-02), so no lens saw them.

**None of them changes the verdict.** All three corroborate it. They are filed
because a verdict signed sixteen days late should be signed against the evidence
available at signature.

---

## 1. The two funds that implement this thesis show no risk-adjusted alpha

**Baulkaran, Vishaal & Jain, Pawan (2025). "U.S Congress members' trading
activities: A case of NANC and KRUZ." *Economics Letters*, vol. 250(C).
DOI: 10.1016/j.econlet.2025.112263.**
RePEc: <https://ideas.repec.org/a/eee/ecolet/v250y2025ics0165176525001004.html>

Two ETFs launched 2023-02-07 track congressional disclosures directly:
**NANC** (Democratic filers) and **KRUZ** (Republican filers). The paper finds:

- NANC ~**27%** annualized, KRUZ ~**13%**.
- The spread is a **sector composition effect** — NANC is technology-heavy,
  KRUZ industrial/financial/energy-heavy.
- **Neither fund significantly outperforms the market on a risk-adjusted basis**,
  on Sharpe.
- The authors attribute the absence of an informational advantage to the STOCK
  Act's disclosure regime.

### Why this is the most decision-relevant external result available

This is not another retrospective study. It is a **live, out-of-sample,
real-money, fee-bearing implementation** of the congress-following thesis,
run since February 2023 by professional managers, at a scale where execution
quality strictly dominates ours.

Critically, **NANC and KRUZ face the same disclosure lag we do.** Everyone trades
off the same STOCK Act filings; there is no privileged feed. So the funds hold
every structural advantage over CapTrader — better execution, lower costs,
no single-operator failure modes — and share our single structural
disadvantage. They produce no risk-adjusted alpha.

That constrains what CapTrader could ever have been. Our system differs from
NANC only by **selecting a subset** of the same filings (technical filters,
Claude judgment) and **timing exits** (trailing stops). `SELECTOR_STUDY` measured
the selection layer as null with the rank-IC confidence interval excluding the
Sharpe-0.30 bar at every horizon. So the one lever that could have separated us
from a vehicle with no alpha has itself been measured and found empty.

### What it does *not* establish

It does not falsify the thesis, and this document does not claim it does. It
measures a **different implementation** — broad, long-only, buy-and-hold,
unfiltered. CH-032's framing stands unchanged: *neither falsified nor intact*.

What it does change is the scope of the honest summary. Before: "no demonstrated
edge **in this system**." After: **no demonstrated risk-adjusted edge in any
measured implementation of this thesis, including two with professional
resources and no lag disadvantage relative to ours.**

---

## 2. The copied population did not outperform in 2025

**Unusual Whales, Congressional Trading Report 2025.**
<https://unusualwhales.com/congress-trading-report-2025>
Corroborated by Independent Institute, 2026-02-16.

- Of **311** disclosed congressional portfolios, roughly **32%** (100) beat the
  S&P 500 in 2025. Beating it required >16.8%.
- **Democrats averaged 14.4%**, **Republicans 17.3%**, against the index's
  **16.6%**. One party's average trailed the index; the other's barely cleared it.
- Members were **net sellers**: ~$170M divested against ~$125M acquired, a broad
  rotation out of equities.
- Record STOCK Act disclosure violations.

### Bearing on this project

`strategy/screener.py` filters **purchases only**. In 2025 the aggregate
congressional signal was a net *exit* from equities, and the purchase side of it
did not on average outperform. A copy strategy inherits the average of what it
copies, adjusted by whatever the selection layer adds — and the selection layer
is measured null.

The ~32% hit rate is also close to what chance would produce, which is the point:
it is the base rate that makes the surviving outlier narratives (Pelosi and
similar) look like skill. `FILER_CONCENTRATION_STUDY` already measured the
politician-subset question directly and found no subset clearing zero at any
floor. This is the same finding from outside.

---

## 3. The input carries statutory termination risk

**Stop Insider Trading Act — passed the U.S. House 232–198 on 2026-07-22.**
<https://rollcall.com/2026/07/22/congressional-stock-trading-bill-passes-the-house/>
Related: S.1879, 119th Congress (Ban Congressional Stock Trading Act).

Provisions as passed:

- Bars members of Congress, **their spouses, and dependent children** from
  **purchasing** individual stocks.
- Existing holdings may be retained and later sold, with **7–14 days' advance
  public notice** of a sale.
- Penalties: $2,000 or 10% of transaction value, whichever is greater, plus net
  gains realized.
- **Senate outlook is poor.** Leadership has shown little interest; a stricter
  full-divestment alternative has stalled. Added voter-ID language further
  complicates passage.

### Why this is filed even though it is unlikely to become law

**This is a tail risk, not a forecast.** It is recorded for one specific reason:
it bears on the single clause CH-032 deliberately preserved.

The verdict's own words:

> A ledger that records "measured and refuted" would be wrong in a way that
> forecloses a future restart on better evidence.

That clause presumes a restart is possible. **A restart requires a signal source
to restart on.** If the Act becomes law in substantially this form, the purchase
signal this system is built on ceases to be generated — not degraded, not
noisier: absent. The disclosure feed continues (sales are still disclosed, with
advance notice), but `strategy/screener.py` filters purchases only, and the
purchase population goes to zero for sitting members.

Two consequences worth recording:

1. **The preserved restart option has an expiry that is outside our control**,
   and it is not currently priced into any document. VISION §2's "why now" case
   is built on congressional data being *newly and durably* accessible; a
   statutory purchase ban is the specific way that premise ends.
2. **It strengthens condition 6 of the verdict** (the must-not-delete list).
   `research/data/archive/congress_bulk.csv.gz` — 115,207 rows, 2015–2026 —
   is regenerable only with a live Quiver key. If the underlying activity stops,
   the archive becomes not merely the reproducibility artifact but the *only*
   record of the population this project was built to trade.

### What it does not do

It does not affect the verdict, which rests on measurement, not on regulatory
forecasting. Nothing here should be read as urgency to act before a law passes —
the measured absence of edge is the reason to stop, and it is sufficient on its own.

---

## Standing of this document

Filed as **EVIDENCE**, unclassified against `STRATEGY_REVIEW.md` triggers.

Per `STRATEGY_REVIEW.md` §2, triggers added after the evidence that would have
fired them are not applied retroactively, and **the Reviewer classifies whether a
trigger fires — never the filing lens.** This document was filed by the
orchestrator and therefore **does not classify itself**, including against T8
(premise invalidation), which finding 3 plainly implicates.

The operator's acceptance of `stop` makes the question moot in practice: there is
no live program for a trigger to interrupt. It is recorded rather than resolved
so that a future reader does not mistake silence for a ruling.

---

## Sources

| # | Source | Type |
|---|---|---|
| 1 | Baulkaran & Jain, *Economics Letters* 250 (2025), DOI 10.1016/j.econlet.2025.112263 | Peer-reviewed |
| 2 | Unusual Whales, Congressional Trading Report 2025 | Industry data |
| 2b | Independent Institute, 2026-02-16 | Secondary |
| 3 | Roll Call / CNBC / CNN, 2026-07-22; S.1879 119th Congress | Legislative record |
