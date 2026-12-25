# Next-thesis screen — sizing the evidence bar before choosing a thesis

**Filed:** 2026-09-03, the day after CH-032 `stop` was accepted.
**Status:** SCREEN. Not a pre-registration, not a VISION amendment, not a CH.
Nothing in the running system changes. No candidate is adopted by this document.
**Scope:** read-only. `research/studies/sample_size.py` reproduces every figure;
`tests/test_sample_size.py` pins it to a number already in the record.

---

## Why this document exists

`docs/FINAL_RETROSPECTIVE.md` §7 item 5, verbatim:

> *Size the evidence bar before choosing the thesis. The detectability bound —
> 720–985 years — was computable from published effect sizes and return
> variance before any code was written. Knowing the required n up front would
> have ruled out the thesis at the design stage.*

and VISION §7's replaced re-entry requirement, item 2: any future bar must *state
its power and minimum detectable effect at the n it can realistically reach, and
be abandoned rather than weakened if the MDE exceeds the effect the strategy
needs.*

This is that computation, run once for each signal source a solo operator on the
locked stack could plausibly reach, **before** any adapter, study or VISION
amendment is written. The operator's goal is unchanged — a system that invests
real money for them — and the question this answers is the one that gates it:
*is there a signal whose edge can be demonstrated in a human lifetime?*

---

## 1. The yardstick — one method for every candidate

Independent events needed for a test's **lower 95% bound to clear the floor a
strategy must beat**, at 80% power:

```
n = ((1.645 + 0.84) · sd · overlap_inflation / (effect − floor))²
```

| term | value | where it comes from |
|---|---|---|
| `floor` | **0.347%/signal** | Sharpe-0.30 per-signal floor **0.121%** (CH-031) + this account's **measured** median round-trip slippage **0.226%** (CH-031). A published gross effect must clear both. |
| `overlap_inflation` | **×2.0** on SE (×4 on n) | CH-032 §4: de-overlapping event windows moved the SE from 1.350% to 2.693%. Applied to every candidate whose holds outlast the gap between its signals. |
| post-publication decay | **×0.42** on effect | McLean & Pontiff (2016), 97 anomalies, −58% post-publication. Reported alongside the raw figure; **the decayed figure governs.** |
| `sd` | 3.84 / 5.27 / 7.86 / 12.62% | `SIGNAL_STUDY.md` §3.3 cross-event sd at 5 / 10 / 21 / 63 sessions. Measured on congressional names; a microcap universe is more dispersed, so these are **lower bounds** for small-cap candidates. |

**Calibration.** With the floor and inflation off and two-sided α, the formula
reproduces SIGNAL_STUDY §3.3's "events needed for a 1.0%/signal edge" to within
one event at all four horizons (116/218/485/1,249 vs 115/218/484/1,249). That is
the test in `tests/test_sample_size.py`.

Two things the yardstick deliberately does not do: it does not lower the floor
for a candidate that looks promising, and it does not use the raw effect where a
decayed one is available.

---

## 2. The screen

`venv/bin/python -m research.studies.sample_size`, 2026-09-03 (insider arrival rate corrected the same day from a ~3,000 placeholder to the measured 8,200 — see §3.1):

| candidate | gross effect / signal | hold | arrivals / yr | n (raw) | years | n (decayed) | years |
|---|---:|---:|---:|---:|---:|---:|---:|
| Congress purchases (CapTrader, reference) | 0.018% | 10d | 243 | **never** | — | **never** | — |
| **Opportunistic insider purchases, value-weighted** | 0.82% | 21d | ~8,200 | **6,821** | 0.8 | **never** | — |
| same, equal-weighted (small-cap tilt; upper case) | 1.80% | 21d | ~8,200 | 723 | 0.1 | 9,123 | 1.1 |
| Post-earnings drift, large-cap | 0.00% | 21d | 16,000 | never | — | never | — |
| 13F cloning, top-quartile funds | 0.95% | 63d | 4 | 2,705 | 676 | 363,719 | 90,930 |
| S&P 500 index additions | 0.80% | 5d | 25 | 444 | 17.8 | never | — |
| 10-month SMA trend on SPY | 0.26% | 63d | 3.5 | never | — | never | — |

`never` = the published effect does not clear the 0.347% floor; no sample size
helps. `years` = n divided by arrival rate — the time to accrue the sample from a
cold start. **A retrospective study on public history accrues it instantly if the
history exists**, which is the CH-032 Developer's finding and the reason this
screen matters: the question is not "how long must we wait" but "does enough
history exist, and did the effect survive publication."

### How to read it

**The variable that decides everything is arrival rate, not effect size.** The
congress signal was dead on the *first* column — 0.018%/signal against a 0.347%
floor is undetectable at any n — but even a healthy congressional edge would have
faced 243 arrivals a year against sample requirements in the thousands. That is
the 720–985 years, seen from the design side. Insider purchases arrive at
roughly ten times the rate; earnings surprises at sixty times. A signal that
fires four times a year (13F, trend) cannot be tested by its own follower in a
lifetime no matter how real it is.

**Exactly one candidate clears the floor on the published figure and can be
tested on existing history: opportunistic insider purchases.** And it clears it
*only* undecayed. Apply the McLean–Pontiff haircut and the value-weighted effect
lands at **0.344%/signal against a 0.347% floor** — on the line, not over it.
The equal-weighted figure survives decay, but equal-weighting tilts toward
exactly the illiquid small-caps that *Finance Research Letters* 72 (2025) shows
do not survive a realistic dollar cap. **This is not a recommendation to trade
insiders. It is the finding that insiders are the only thesis on this list whose
question a study can actually resolve — in either direction.**

---

## 3. Candidate by candidate

### 3.1 Opportunistic insider purchases (SEC Form 4, transaction code P) — **SURVIVES THE SCREEN, with a named threat**

*What is published.* Cohen, Malloy & Pomorski, *Journal of Finance* 2012:
stripping out "routine" insiders (those who trade in the same calendar month
every year) leaves an "opportunistic" set whose purchases earn **82 bp/month
value-weighted, 180 bp/month equal-weighted**; routine trades earn ~zero. The
signal is concentrated in purchases (sales are uninformative), in local
non-senior insiders, and in poorly governed, geographically concentrated firms.

*What is published against it.* Oenschläger & Möllenhoff, *Finance Research
Letters* 72 (2025), post-SOX sample with intraday data: abnormal returns are
positive but lower than earlier studies for short holds, **"vanish and even
become negative when limiting the tradable dollar amount for each trading signal
to a reasonable size,"** and are **negatively correlated with liquidity** —
"almost negating a potentially profitable and scalable trading strategy even
before considering transaction costs." A 2026 microcap study (arXiv 2602.06198,
17,237 purchases, $30M–$500M caps, 2018–2024) finds +1.0% at 5 sessions and
2–6% at 30 sessions but only above a $200K average-daily-dollar-volume floor,
and notes a $50K position "can represent a non-trivial share of typical daily
volume."

*The honest prior.* The effect is real in the literature and the mechanism
(insiders buy for one reason) is sound. The threat is not that it is fake; it is
that **it lives where a retail follower cannot stand** — in illiquid names where
the act of following moves the price. That is a *capacity* question, and
capacity is exactly what a paper account with perfect fills cannot measure and
what CapTrader never modelled. Prior that a liquidity-filtered, dollar-capped
version clears the floor: **roughly one in three.**

*Data reach.* Two routes, neither a new dependency: Finnhub's
`/stock/insider-transactions` (Finnhub is already locked in for earnings; free
tier; 100 transactions per call, per symbol) or EDGAR directly (`requests` is
already in `requirements.txt`; no key; full history to 2003). EDGAR is the
reproducibility route; Finnhub is the convenience route. The bulk history the
study needs exists today.

*Arrival, measured.* The first draft of this screen carried a ~3,000/yr
placeholder. Before filing the pre-declaration, one SEC quarter (2025q4) was
read for its schema and counted: **5,397 code-P acquisition rows, 3,875 with a
symbol and value ≥ $5K, across 1,008 issuers, collapsing to 2,051
issuer-filing-day clusters — ~8,200 clusters a year** before the liquidity and
opportunistic filters, with a median filing lag of 2 days. No price or return
was computed. The screen's table now uses the measured figure; the sample-size
requirement is unchanged and the twenty years of history available (2006q1→)
hold it many times over. The post-filter count is step 1 of the pre-registered
study, reported before any return is read.

### 3.2 Post-earnings announcement drift — **DEAD in the tradable universe**

Martineau, *Critical Finance Review* 11 (2022), "Rest in Peace Post-Earnings
Announcement Drift": for large stocks PEAD has been **non-existent since 2006**
and has since disappeared in microcaps too; prices now fully reflect the surprise
on announcement day. The 2024–2025 papers reporting revived drift do so with
refined surprise measures fitted after the fact (EAR-based, long-history SUE,
NLP-enhanced) — the McLean–Pontiff pattern, not evidence the base effect returned.
Screened out. Recorded because Finnhub's earnings-surprise endpoint would have
made this the cheapest thesis to build, which is precisely the wrong reason to
choose one.

### 3.3 13F cloning — **UNTESTABLE by its follower, and decaying**

Angelini, Iqbal & Jivraj: conviction-plus-consensus cloning beat the S&P by
3.80%/yr with Sharpe 0.75, Q1 2004–Q2 2019, **declining significantly after
2008**; "best ideas" no better than whole portfolios. Four rebalances a year with
a 45-day filing lag: at n≈2,700 events the follower's own test needs centuries
even before decay. The published edge might be real; the operator could never
know it from their own account. Screened out.

### 3.4 S&P 500 index additions — **GONE**

Greenwood & Sammon (2024): the addition effect fell from **7.4% in the 1990s to
under 1% in the last decade**; deletions to 0.1%. Twenty-five events a year.
Screened out.

### 3.5 10-month SMA trend on SPY — **A DIFFERENT KIND OF CLAIM** (see §5)

Faber / CXO: SMA10 timing on the S&P 500, 1901–2012, **10.2% vs 9.3%
annualized**, Sharpe 0.55 vs 0.32, max drawdown −50% vs −84%; five-asset
version 1973–2012 Sharpe 0.73 vs 0.44, drawdown −9.5% vs −46%; out-of-sample
2006–2012 Sharpe 0.61 vs 0.16; three to four round trips a year. Time-series
momentum at 3–12-month lookbacks remains significant post-crisis (Moskowitz, Ooi
& Pedersen; later replications).

The *return* edge is 0.9%/yr — 0.26% per decision — under the floor. **The
published edge is the drawdown, not the return.** As an alpha claim under VISION
§7's frame it is unreachable and the screen says so. As a risk overlay on a
market position it is a century-tested rule the operator would be *adopting*, not
*testing*, because no self-run test at 3.5 decisions a year can confirm it. That
is a legitimately different decision and it is separated out below rather than
scored as if it were the same kind of thing.

### 3.6 Not screened, with reasons

- **Cross-sectional stock momentum** — implementable by buying an ETF (SPMO and
  peers); a bot adds nothing. The 2006–2024 S&P 500 replication also shows the
  long–short version at −2.79%/yr net with an −81% drawdown, the losses coming
  from the short leg in the 2009 and 2020 crashes.
- **Buyback announcements** — mixed post-2010 evidence, drift near zero for
  richly valued firms, and no announcement feed in the locked stack (8-K parsing
  would be a new adapter for a candidate that has not earned one).
- **Committee-membership filter (S2.5)** — the one congressional pocket left
  unmeasured. It is a subset of a population already measured null at 0.018%
  per signal; a subset does not get more arrivals than its parent.

---

## 4. The finding

1. **Signal frequency is the design constraint, and it was knowable on day one.**
   CapTrader's thesis produced ~243 events a year with a literature effect 20×
   below the floor. No design choice downstream of that could have rescued it.
2. **Of six candidates, one survives on its published figure and none survives
   with confidence.** Opportunistic insider purchases clear the floor undecayed
   (n≈6,800, available retrospectively), and sit *on* the floor decayed
   (0.344% vs 0.347%). That is the honest state: **testable, not promising.**
3. **The threat to the survivor is capacity, and capacity is the one thing paper
   trading cannot see.** Any study of it must set the dollar cap and liquidity
   floor *before* seeing returns, at the sizes VISION Phases 2–3 would actually
   trade ($500 / $2,000–$5,000).

---

## 5. What this recommends — and what it leaves to the operator

### 5.1 If the operator wants a tested edge: one pre-registration, insiders, designed against FRL 2025

Not a CH. A **VISION amendment** (new data adapter, Architect justification) with
a pre-registration in the `docs/M1_PREDECLARATION.md` form, filed *before* the
adapter is written. Elements that must be in it, stated now so they cannot be
fitted to the output:

- **Population = the one that would be traded**: code-P open-market purchases,
  opportunistic filers by the Cohen–Malloy–Pomorski rule, liquidity floor set as
  a multiple of the intended position (e.g. ADDV ≥ 100× the Phase-3 stake),
  dollar cap = the Phase-3 stake. VISION §7 req. 1.
- **Primary quantity = value-weighted 21-session SPY-excess**, with the
  equal-weighted figure reported but not cited. FRL 2025 predicts the gap
  between them; the gap is the capacity finding.
- **SE that absorbs cross-date overlap** — the Driscoll–Kraay form M1 used, on
  filing-date clusters. VISION §7 req. 3.
- **MDE stated at the n the history provides**, and the study abandoned if the
  MDE exceeds 0.347%. VISION §7 req. 2.
- **Failure branch pre-committed to stop; success branch = Phase 2 live small,
  nothing larger.** VISION §7 req. 4 and the directional rule.
- **Cost, to be shown to the operator before starting**: about two weeks of
  adapter and study work, zero capital, no service change.

The expected outcome, recorded in advance: **more likely null than not.** If it
is null, that is a one-week answer to a question CapTrader spent four months on,
and the record will show it was reached the right way round.

### 5.2 If the operator wants a bot that invests, without an edge claim

The trend overlay in §3.5 is the only candidate on this list whose case rests on
published evidence the operator would accept rather than reproduce. The
infrastructure — deterministic sizing, server-side stops, drawdown halt,
reconciliation, the paper→live gate — is built and would carry it. **But it is
not a Phase 3 "Sharpe > 0.3, positive P&L" question and should not be dressed as
one**; most 90-day windows of a market-tracking rule pass that bar on beta alone.
Choosing it is choosing to trust a century of someone else's data, with drawdown
control rather than outperformance as the deliverable. That is a personal
allocation decision, it depends on things outside this repository, and this
document does not make it.

### 5.3 What this document does not do

It does not amend VISION, open a CH, build an adapter, touch `config.yaml`,
`execution.enabled`, the service, the open positions, or anything on CH-032
condition 6's list. It does not rank 5.1 above 5.2; they answer different
questions and the operator asked both.

---

## Sources

| # | Source | Used for |
|---|---|---|
| 1 | Cohen, Malloy & Pomorski, "Decoding Inside Information," *J. Finance* 2012 — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1692517> | 82 / 180 bp per month |
| 2 | Oenschläger & Möllenhoff, "Insider filings as trading signals — Does it pay to be fast?" *Finance Research Letters* 72 (2025) — <https://ideas.repec.org/a/eee/finlet/v72y2025ics1544612324015435.html> | capacity / liquidity threat |
| 3 | "Insider Purchase Signals in Microcap Equities," arXiv 2602.06198 (2026) — <https://arxiv.org/html/2602.06198v1> | arrival count, ADDV floor, impact estimate |
| 4 | McLean & Pontiff, "Does Academic Research Destroy Stock Return Predictability?" *J. Finance* 2016 — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2156623> | −58% post-publication decay |
| 5 | Martineau, "Rest in Peace Post-Earnings Announcement Drift," *Critical Finance Review* 11 (2022) — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3111607> | PEAD dead in large caps since 2006 |
| 6 | Angelini, Iqbal & Jivraj, "Systematic 13F Hedge Fund Alpha" — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=3459526> | 3.80%/yr to 2019, post-2008 decline |
| 7 | Greenwood & Sammon, "The Disappearing Index Effect" (2024) — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=4294297> | 7.4% → <1% |
| 8 | CXO Advisory on Faber SMA10 — <https://www.cxoadvisory.com/technical-trading/long-term-outperformance-from-trends-defined-by-moving-averages/> | trend figures, trade frequency |
| 9 | "Evaluating a 12-1 Month Momentum Strategy (2005–2024)" — <https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5367656> | long–short momentum net of costs |
| 10 | Finnhub insider-transactions endpoint — <https://finnhub.io/docs/api/insider-transactions> | data reach on the locked stack |
