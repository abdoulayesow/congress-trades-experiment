# Insider-purchase study — pre-declaration, written before the data exists

**Filed:** 2026-09-03, on the operator's choice of `docs/NEXT_THESIS_SCREEN.md`
§5.1 ("agreed", same day).
**Status:** PRE-REGISTRATION. Binding on the study that follows. Not a CH; not a
change to the running system; not an adoption of the thesis.
**Authority:** VISION §7's four-part requirement and the directional rule;
STORY_MAP S13.1 (read-only signal-measurement instrument); the
`docs/M1_PREDECLARATION.md` form. VISION Amendment A1 (same date) admits the
signal source **for study only**.

> The discipline this whole project learned, applied at the front for the first
> time: *specify the test before the data it will run on exists, and pre-commit
> the failure branch.* Everything below is declared so it cannot be fitted to
> the output.

---

## 0. What exists at filing time — so "before the data exists" is checkable

- No `data/insiders.py`. No `research/data/insiders/`. No bar cache for any
  insider-purchase symbol. No return has been computed on any insider event.
- One SEC quarter (`2025q4_form345.zip`) was downloaded to a **scratch
  directory outside the repository** to read the table schema and count events
  (§3). It is not the study's data; the study fetches every quarter fresh under
  a SHA-256 manifest.
- `research/studies/sample_size.py` and `docs/NEXT_THESIS_SCREEN.md` exist and
  are the reason this document exists.

---

## 1. The question

> Does following **opportunistic open-market insider purchases**, at the
> position size and in the liquidity a Phase-3 account would actually trade,
> earn a 21-session SPY-excess return whose **lower one-sided 95% bound clears
> 0.347%/signal**?

0.347% = the Sharpe-0.30 per-signal floor (0.121%, CH-031) plus this account's
measured median round-trip slippage (0.226%, CH-031). It is the floor
`sample_size.py` uses and it is not lowered here.

---

## 2. Population — the set that would be traded (VISION §7 req. 1)

**Source.** SEC *Insider Transactions Data Sets*, quarterly ZIPs of TSV tables,
2006q1 → the latest full quarter, free, no key:
`https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{YYYY}q{Q}_form345.zip`.
Tables used: `SUBMISSION`, `NONDERIV_TRANS`, `REPORTINGOWNER`. Every ZIP's
SHA-256 is recorded in a manifest committed with the study (CH-035 discipline).
Finnhub's insider endpoint is **not** used for the study — 100 rows per call,
per symbol, is a convenience feed, not a reproducibility artifact.

**Inclusion — every condition required, applied in this order, with the count
surviving each step printed as a funnel table before any return is computed:**

| # | condition | field | declared reason |
|---|---|---|---|
| a | original Form 4 only | `DOCUMENT_TYPE = "4"` | an amendment's filing date is not the information date; `4/A` counted and excluded |
| b | open-market purchase | `TRANS_CODE = "P"` and `TRANS_ACQUIRED_DISP_CD = "A"` | the one code where an insider chose to put cash in |
| c | common equity, non-derivative table | `SECURITY_TITLE` matches `/common|class a|ordinary/i` | no preferred, units, warrants |
| d | tradable on Alpaca | `ISSUERTRADINGSYMBOL` present and in Alpaca's asset list at study time | untradable names counted and excluded |
| e | transaction value ≥ $5,000 | `TRANS_SHARES × TRANS_PRICEPERSHARE` | below this the insider is not expressing a view |
| f | a person, not a fund | `RPTOWNER_RELATIONSHIP` includes `Director` or `Officer`; **`TenPercentOwner`-only excluded** | 10% holders are mostly institutions accumulating, not the Cohen–Malloy–Pomorski insider |
| g | **liquidity floor** | 30-session average daily dollar volume before the filing date ≥ **$500,000** = 100 × the $5,000 Phase-3 stake | *Finance Research Letters* 72 (2025): the edge lives where a follower moves the price. At 1% of ADDV a $5K order does not. |
| h | price ≥ $5 at entry | Alpaca bar open | penny-stock exclusion |
| i | **opportunistic insider** (Cohen–Malloy–Pomorski 2012) | reporting owner has ≥ 1 code-P purchase in each of the 3 prior calendar years; **routine** = a purchase in the same calendar month in each of those years; **opportunistic** = classified, not routine | routine trades carry no information in the published result |

**Owners without three prior years of purchase history are `unclassified`** —
reported as a third arm, never in the primary. This is the CMP rule, and it
will shrink the sample substantially; the funnel table shows by how much.

**Event unit.** One **issuer × filing date** = one event. Several insiders, or
several rows, on the same issuer-day are one event (the MRVL n=1 lesson). Later
filings on the same issuer inside the 21-session hold are separate events whose
dependence the estimator absorbs (§5); a non-overlapping "first filing in
window" variant is also reported.

---

## 3. Arrival — counted before any return

From 2025q4 alone, scratch read, no prices:

| step | count |
|---|---:|
| Form 3/4/5 submissions in the quarter | 36,421 |
| code-P acquisition rows | 5,397 |
| … with symbol and value ≥ $5K | 3,875 (1,008 issuers) |
| **issuer-filing-day clusters** | **2,051 → ~8,200 / year** |
| median filing lag (filing − transaction) | 2 days (p90: 5) |
| distinct reporting owners | 2,013 — Director 1,034 · TenPercentOwner 758 · Officer 413 · Director+Officer 414 |

Steps d, g, h and i are not applied here because they need prices or history.
**Twenty years of history at this rate is O(10⁵) clusters before filters.** The
sample-size requirement is 6,821 (§6). The power gate can fail only if the
filters remove more than ~95% of events — which is possible for step i, and
which is why step 1 of the study prints the funnel before anything else.

---

## 4. Entry, exit, benchmark, bars

- **Entry:** the **open of the first session after `FILING_DATE`**. Always. The
  data set carries no filing time, so the same-day open is never used.
- **Primary horizon:** **21 sessions**, exit at that session's close. 5 and 63
  sessions reported.
- **Excess:** stock return minus SPY return over the identical sessions. Raw
  SPY excess, as in `SIGNAL_STUDY`; no beta adjustment in the primary. A
  beta-adjusted figure is reported as secondary.
- **Bars:** Alpaca daily, `Adjustment.ALL`, `DataFeed.IEX` (CH-001), via the
  existing `research/data/bars.py`. **Checked at filing, not assumed:**
  `bars.py:76` still keys its cache on `label` alone and defaults `feed` to
  SIP, which the paper tier denies. Both are the CH-032-addendum "third
  occurrence" defect, unfixed. The study may not fetch a bar until the cache
  key covers symbols, dates, feed, adjustment and horizon and IEX is passed
  explicitly — §9 item 2 asserts it. A first draft of this bullet stated the
  key was already correct; it was not, and the sentence is replaced rather
  than deleted because that is the error `FINAL_RETROSPECTIVE` §5 is about.
- **Missing bars** (delisted, renamed, never on IEX): counted. If more than 10%
  of primary events lack a full window, the result is reported as **bounded by
  survivorship**, not as a point estimate.
- **Costs:** none subtracted from returns. The floor already contains the
  measured 0.226% round trip. Because participation at 1% of ADDV plausibly
  costs more than this account's large-cap fills, a **2× slippage sensitivity**
  (floor 0.573%) is reported alongside.

---

## 5. Quantity and estimator

**PRIMARY:** the **equal-weighted per-event mean 21-session SPY-excess** on the
primary population (§2 a–i), over the **post-publication window 2013-01-01 →
latest full quarter**. Post-publication because McLean & Pontiff (2016) is the
reason the decayed figure governs the screen; a pre-2013 result is in-sample to
the paper that named the effect.

> **Declared change from the screen.** `NEXT_THESIS_SCREEN.md` §5.1 named the
> value-weighted figure as primary. On drafting this document that is replaced
> by the **liquidity-filtered equal-weighted** figure, because VISION §7 req. 1
> requires the population that would be traded and a Phase-3 stake trades equal
> dollars per signal, not market-cap weights. Market-cap weighting is kept as
> the conservative secondary. Recorded here so the switch is visible and dated.

**Standard error — PRIMARY:** Driscoll–Kraay, Bartlett kernel, **lag = 21
sessions** (matching the horizon, as M1 matched 15), on the filing-date-indexed
series in the session-distance form implemented by `_bartlett_hac` in
`research/studies/m1_robustness.py`. The `_LAG` constant changes from 15 to 21
for this study and is the only change to that function.

**Check, reported, not cited:** moving-block bootstrap, block 21 sessions,
2,000 resamples, percentile interval.

**Forbidden:** running several estimators and citing the narrowest. Every
estimator run appears in the output. The verdict cites Driscoll–Kraay.

**Also run, before the SE work, because cheaper and more decisive** (M1
precedent): leave-one-cluster-out jackknife with the max-influence cluster
**named**. *If dropping one cluster moves the estimate by more than its own SE,
the sample measures nothing and no point estimate from it may be cited by
either branch.*

**Secondary, reported and never cited for the verdict:** full 2006→ window;
market-cap-weighted; **unfiltered equal-weighted with step g removed** — the
gap between it and the primary *is* the FRL capacity finding, and it is the
most interesting number this study will produce; 5- and 63-session horizons;
the `routine` and `unclassified` arms; the non-overlapping variant; the
beta-adjusted excess; the 2× slippage sensitivity.

---

## 6. Power gate — decided before any return is read (VISION §7 req. 2)

Step 1 of the study prints the §2 funnel and computes the minimum detectable
effect at the resulting primary n, using the prior sd from `SIGNAL_STUDY` §3.3
at 21 sessions (7.86%) with the ×2 overlap inflation from CH-032 §4:

```
MDE = (1.645 + 0.84) × 7.86% × 2 / √n
```

**The study proceeds to returns only if MDE ≤ 0.473%** — the published
value-weighted effect (0.82%) minus the floor (0.347%) — i.e. **n ≥ 6,821**.
Otherwise it is **abandoned, recorded, and no return is computed.** Weakening
the filters to reach n is forbidden.

After returns exist the sd is measured and the MDE is re-reported at the
measured sd. That re-report cannot rescue a study the prior gate failed.

---

## 7. Decision rule — pre-committed

**SUCCESS requires all three:**

1. primary lower one-sided 95% bound (Driscoll–Kraay) **> 0.347%**;
2. jackknife stable — no single cluster moves the estimate by more than its SE;
3. the 2× slippage sensitivity's lower bound **> 0**.

**On success:** the next document is a VISION amendment activating
`data/insiders.py` as a signal source under a **new** pre-registered Phase 2 —
live small, **$500**, nothing larger, on the insider path only. It does **not**
re-enable the congressional path, and `execution.enabled` remains a governed
state requiring a strategy review before any live entry (CH-033, VISION §7).
Success here opens the *next* gate; it does not open the account.

**FAILURE is anything else, and is pre-committed to `stop`:** recorded in the
ledger; no reshaping, no filter change, no "cleaner data" second pass
(STRATEGY_REVIEW §4, PERSONAS F1); the signal source is retired with the
congressional one. Under the **directional rule** this study may be resolved
early only toward `stop`.

**Prior, recorded now:** roughly **one in three** that condition 1 alone is met.
The expected outcome is null. That is not a reason not to run it; it is the
reason to run it in two weeks rather than build for four months.

---

## 8. Forbidden moves

- Changing any item in §2, §4 or §5 after any return exists. If a defect forces
  a change, it is filed as a dated amendment below this section, and the
  results computed before it are preserved in the output, not overwritten.
- Building `data/insiders.py`, or touching `config.yaml`, any prompt, the
  pipeline, the service or the open positions, before the success branch fires.
- Citing the equal-weighted 180 bp/month, or any unfiltered figure, as "the
  edge".
- The study importing `core.pipeline`, `execution.*` or `main`
  (`tests/test_research_isolation.py` enforces this and must stay green).
- Any write to `captrader.db`.

---

## 9. Instrument checks — must pass before the result is read (FINAL_RETROSPECTIVE §5)

Nearly every result this project produced was an instrument artifact before it
was a finding. These are asserted in code and printed, not assumed:

1. `Adjustment.ALL` verified on a known split inside the window (a 10-for-1
   split reads as ~0% return, not −90%).
2. Cache key covers symbols, dates, feed, adjustment and horizon; cached and
   freshly fetched frames are type-identical (the `TickerType` NaN defect).
3. Entry is keyed on `FILING_DATE`, never `TRANS_DATE` (lag median 2 days;
   entering on the transaction date is impossible and is the SIGNAL_STUDY §3.4
   time-machine error).
4. One issuer-day = one event, asserted on the event table.
5. The funnel table prints the survivor count at every §2 step.
6. The ZIP manifest verifies before any table is read.
7. `_bartlett_hac` is called with lag 21 and the lag is printed in the output.

---

## 10. Cost

About two weeks of research-harness work, zero capital, no service change:
SEC loader + CMP classification (3 days), bars for O(10³) symbols through the
existing cache under IEX rate limits (the slow part), estimator reuse,
write-up as `docs/INSIDER_STUDY.md` in the SIGNAL_STUDY form.

---

## 11. Sign-offs — inline, disclosed as weaker than the panel-independence rule requires

No subagent was invoked this session (session instruction). Each lens was
applied in sequence by the orchestrator; a future reader should weight these
as one reviewer wearing five hats, not five reviewers.

- **🎯 PM** — In scope under S13.1 (read-only measurement); no story is added
  and the MVP cutline is untouched. Confirms the success branch opens a *gate*,
  not the account. Confirms nothing here can be read as re-entry for the
  congressional thesis.
- **🏗️ Architect** — No new dependency: `requests` and `pandas` are present;
  the SEC files are TSV. The study lives in `research/` and reuses `bars.py`
  and `_bartlett_hac`. The adapter in `data/` is explicitly deferred to the
  success branch. The one code change to an existing research file (`_LAG`
  15→21) is declared.
- **📈 Trading Expert** — The population is the traded one; the liquidity floor
  is tied to the stake, not chosen for effect; the primary is the post-
  publication window; the FRL comparison is built in as a secondary. Flags that
  step i will cut the sample hardest and that the power gate is where this most
  likely ends — which is the correct place for it to end.
- **💻 Developer** — Schema verified against the actual 2025q4 tables (field
  names in §2 are the file's, not the readme's). Notes the bar fetch for
  ~1,000+ symbols is the schedule risk, not the statistics.
- **🔍 Reviewer** — Checked that no number in §7 was chosen after seeing a
  return (none exists); that the change from VW to EW is disclosed with its
  reason; that the failure branch is `stop` and the directional rule is cited;
  that the document classifies no trigger and states no verdict. **One
  objection recorded:** the ~1-in-3 prior is the orchestrator's judgment, not a
  derived number, and must not be cited later as if it were measured.

---

## Amendments

*Any entry here must carry a date, the defect that forced it, and a pointer to
the results computed before it.*

### A1 — 2026-09-03, instrument checks run before any return existed

**Results computed before this amendment: none.** Found while discharging §9
against the actual data sources, which is the order §9 requires.

1. **Feed: SIP, not IEX.** §4 declared `DataFeed.IEX` citing CH-001. Probed
   on this key: SIP daily history is served (2016-01-04, SPY volume 225.9M —
   the consolidated tape), and IEX returns *nothing* for the same request.
   Beyond availability, IEX carries 3–4% of consolidated volume
   (`bars.py` docstring, item 1), so an ADDV floor of $500K computed on IEX
   would be a ~$15M consolidated floor — a different population from the one
   §2g declares. **§4 now reads SIP for both volume and returns.** CH-001's
   SIP denial applies to the live real-time feed, not to history.
2. **Window: 2016-01-04 →, not 2013-01-01 →.** §5 declared a post-2013
   primary window. Alpaca's historical bars on this key begin 2016-01-04; a
   request starting 2012-10-01 returns no rows on either feed. **The primary
   window is therefore 2016-01-04 → the latest full quarter** — still
   post-publication for the 2012 paper, and the "full 2006→" secondary in §5
   is struck as unfetchable. The §2i classification still uses purchase
   history back to 2006 from the SEC data, which needs no bars.
3. **Market-cap weighting replaced by liquidity weighting.** §5 listed a
   market-cap-weighted secondary. No source in the locked stack provides
   historical market capitalisation. The conservative secondary is now
   **ADDV-weighted** (weights = the 30-session average daily dollar volume
   used in §2g), which tilts the same direction — toward large, liquid names
   where the published effect is smallest.
4. **Cache key fixed and tested** (§9 item 2): `research/data/bars.py` now
   keys on the sorted symbol set, start, end, adjustment and feed;
   `tests/test_research_bars_cache.py` fails on the old behaviour.
5. **Lag 21 is admissible here where it was not for M1.** M1 withdrew lag 15
   because at T≈50 sessions L/T≈30% violates L≪T. This series has T on the
   order of 2,700 sessions (nearly every session carries a filing), so
   L/T<1%. Declared so the number is not mistaken for the one M1 rejected.
6. **Event-class rule made explicit.** §2i classifies owners; §2's event unit
   is issuer-day. An event is `opportunistic` if any contributing owner is
   opportunistic, `routine` if every contributing owner is routine, otherwise
   `unclassified`. Declared before the funnel is run.
7. **Exit convention made explicit.** "Held h sessions" = enter at the open of
   session e (the first session after the filing date) and exit at the close
   of session e+h−1, so a 21-session hold spans 21 sessions inclusive of
   entry.

## Outcome — 2026-09-03

**ABANDONED at §6.** Primary n = **5,269** against the required **6,821**
(MDE 0.538% vs the 0.473% margin). **No return was computed.** The failure
branch is taken: `stop`. Full record in `docs/INSIDER_STUDY.md`. The declared
n accrues at ~618 events/yr and would exist around 2029-Q1 — **superseded
2026-09-04:** study 2 measured the dependence inflation at 3.7×, not the 2×
this gate assumed, so the real requirement is ~68,900 events (~110 years).
A 2029 re-run on this document would be underpowered; see
`docs/INSIDER_STUDY.md` §4 and `docs/INSIDER_STUDY_2.md` §6.
