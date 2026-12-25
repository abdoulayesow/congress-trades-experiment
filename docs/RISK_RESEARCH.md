# Risk Research — CapTrader

**Question driving this doc:** the operator observed that the system "is not a risk taker" — Phase 1 produced 0 trades in 14 days — and asked what best-practice literature says about responsibly increasing risk. This doc maps the system's 19 risk dials against published academic + practitioner research and recommends which to loosen, which to keep, and (importantly) which we are *already too loose on*.

**Authored:** 2026-05-11 by the agent team (📈 Trading Expert primary, 🎯 PM + 🔍 Reviewer secondary). Source materials: external web research on van Tharp / Kelly / Tharp R-multiples, Eggers & Hainmueller 2013, Ziobrowski 2004/2011, Huang & Xuan on STOCK Act, ATR-stop and confidence-threshold practitioner literature. Full citation list at end.

**What this doc is NOT:** authorization to ship anything, a substitute for operator decision, or a new strategy. It's the published envelope around our existing dials so future CH entries can be evidence-grounded.

---

## 1. The reframing — "more risk" doesn't mean what intuition suggests

The operator's question implicitly treats "risk" as a single axis you slide up or down. The research says the axis is at least three:

1. **Activity / signal expression** — does the funnel let any trades happen?
2. **Per-trade aggressiveness** — when a trade happens, how big and how exposed?
3. **Portfolio-level survival** — does the kill-switch math catch a bad streak before ruin?

CapTrader's Phase 1 outcome (0 trades) is purely a **#1 problem**. The research is unambiguous: on #2 and #3, we're already at or near the responsible ceiling for an unvalidated strategy. Loosening those dials would be exactly the failure mode van Tharp warns about ("raising position size before edge is proven").

**The honest answer to "increase our risk responsibly" is: loosen #1, keep #2, keep #3.** Increasing #2 or #3 right now would be reckless, not "best practice."

## 2. Where each dial sits on the published spectrum

| Dial | Current | Published spectrum | Position | Verdict |
|---|---|---|---|---|
| **Risk per trade** | 2% | 0.5% → 5% | Upper-edge of "conservative-standard" | **KEEP** |
| **Trailing stop** | 15–20% | 7–25% | **Loose** (swing standard is 7–10% or 2–3× ATR) | Consider *tightening*, not loosening |
| **Max open positions** | 5 | 3 → 10 | Middle | Keep |
| **Portfolio heat** | 10% | 3% (instit.) → 12% | Mildly aggressive for retail | Keep |
| **Trades/week cap** | 3 | 1 (beginner) → 10 (advanced) | Beginner-intermediate; **not binding at 0 trades** | Keep until binding |
| **Drawdown auto-halt** | 20% | 10% → 25% | Standard practitioner line | **KEEP** |
| **Claude confidence** | 0.7 | 0.5 → 0.8 | Conservative end; uncalibrated | **CANDIDATE to loosen** |
| **Congress $ threshold** | $15,000 | (no research basis) | Arbitrary — matches Schedule-A bucket boundary, not a researched edge | **STRONGEST candidate** (CH-006 already drafted) |

## 3. Findings worth knowing (and a few that hurt to hear)

### 3.1 The 2% rule is already aggressive for unproven strategies
Van Tharp's R-multiple framework treats 1R as one unit of risk; published practitioner survival data shows ~85% of 1–2%/trade traders survive two years, vs ~12% of those risking ≥10%. **Full Kelly** for our hypothesized edge would land somewhere in 5–25% per trade, but practitioner consensus is **half- or quarter-Kelly** because edge estimates with fewer than 50–100 logged trades are too noisy to trust. We have 0 logged trades. **Raising per-trade risk before Phase 1-extended produces ≥1 completed trade cycle is the textbook unforced error.**

### 3.2 Our trailing stops are *loose*, not tight
This was the surprise finding. The CAN SLIM / IBD swing-trade literature clusters around 7–10% percentage stops or 2× ATR(14). The Turtle Traders' famous 2N stop lands ~8–12% on typical US large-caps. **Our 15–20% is closer to position-trade / trend-follow territory** — meaning we're giving back avoidable open profit on winners. This is one dial where the system *is* taking more risk than the literature recommends, just not in a way intuition flags as "risky." Not a near-term action item (no winners yet to harvest), but worth flagging for Phase 1-extended retrospective.

### 3.3 The $15K congress threshold is literally arbitrary
The Quiver/Schedule-A reporting buckets are $1,001–$15K, $15,001–$50K, $50,001–$100K, etc. Our $15K cutoff is the *lower bucket boundary* — it filters out the minimum-disclosure bucket and nothing else. There is no published research showing trades >$15K outperform trades <$15K. The threshold was a "filter out the noise floor" heuristic, not an alpha-validated cut. **H6 in the Phase 1 retrospective + CH-006 (drafted) are both directly supported by this finding** — the threshold should change because it was never grounded in the first place, not just because it's choking the funnel.

### 3.4 Claude's 0.7 confidence is conservative AND uncalibrated
Published ML-trading work mostly uses τ=0.5 baselines or τ=0.55–0.65 for selective execution. τ=0.7–0.8 appears in studies that explicitly trade coverage for precision (~12% of signals execute in some published frameworks). **0.7 sits at the conservative end of even those selective-execution ranges.** The deeper issue: Claude's confidence is *uncalibrated* — there's no guarantee its "0.7" corresponds to a 70% empirical win rate. So 0.7 functions as a rhetorical bar to clear, not a probability gate. Lowering to 0.6 or 0.55 would meaningfully expand BUY actions, but calibration evidence is what would actually justify any specific value. Worth a dedicated CH if Phase 1-extended produces ≥10 Claude calls to calibrate against.

### 3.5 The 0-trade outcome itself is statistically meaningless
The published floor for any inference about a strategy is **30 trades** (CLT minimum); 100 is "limited reliability"; 200–500 is institutional-grade. Bailey & López de Prado (2014) show backtests with <200 trades have unacceptable false-discovery rates. 14 days × 0 trades tells us nothing about whether the strategy works — it only tells us the funnel never expressed the thesis. The diagnostic question is "is the funnel *capable* of expressing the thesis?" — and the answer for Phase 1 is "barely; H6 says it's choking at amount." This supports the Phase 1 retrospective's recommendation: ship CH-006, get some trades happening, *then* measure edge.

### 3.6 The congress-following thesis itself has more academic doubt than the original VISION.md framing acknowledged
VISION.md §2 originally cited "senators outperformed the market by 12% annually" (pre-2026-05-11 wording). That maps to Ziobrowski et al. 2004 (Senate, +85 bps/month abnormal return). VISION.md §2 has since been updated (2026-05-11) to incorporate the full citation chain below. But the headline claim deserved more scrutiny than the original bullet gave it:
- **Ziobrowski 2011** (House version) found a smaller +55 bps/month.
- **Eggers & Hainmueller "Capitol Losses" (2013, Journal of Politics)** is the canonical rebuttal — found average congressional portfolios *underperformed* by 2–3%/year over 2004–2008, with Ziobrowski's result fragile to weighting choices.
- **Huang & Xuan on the STOCK Act** find pre-2012 Carhart alpha of ~9.5%/year **collapsed to ~0.9% (statistically insignificant) post-2012** — exactly the regime we operate in.
- Modern persistent signal pockets: powerful committee members (Ways & Means, defense oversight), single high-performer outliers (Pelosi's NANC ETF), and short post-trade windows.

**This doesn't change our strategy; it changes our expectations.** The published edge in 2026 is small, fragile, and politician-concentrated — not the 12%/year of the original Ziobrowski headline. Phase 1-extended should be calibrated for measuring whether *our specific* filter-stack + technical-validation + Claude-judgment pipeline extracts any of the residual edge, not for confirming a 12%/year premium that no longer exists in the literature.

---

#### 3.6a Addendum, 2026-09-02 — the citation chain closes

Added on the operator's acceptance of CH-032 `stop`. The chain above ends at Huang & Xuan's *"collapsed to ~0.9%, statistically insignificant."* Three later results close it. Full treatment at `docs/EXTERNAL_CORROBORATION.md`.

- **Baulkaran & Jain (2025), "U.S Congress members' trading activities: A case of NANC and KRUZ," _Economics Letters_ 250(C), DOI 10.1016/j.econlet.2025.112263.** The two ETFs tracking congressional disclosures since 2023-02-07 return ~27% (NANC) and ~13% (KRUZ) annualized, and **neither significantly outperforms the market on a risk-adjusted basis** — the spread between them is a technology-sector composition effect. The authors attribute the absent informational advantage to the STOCK Act disclosure regime, which is Huang & Xuan's mechanism confirmed out of sample **with real money at professional scale**. Both funds face the same disclosure lag any retail follower does; there is no privileged feed.
- **Unusual Whales, Congressional Trading Report 2025.** Of 311 disclosed portfolios ~32% beat the S&P 500; Democrats averaged 14.4% and Republicans 17.3% against the index's 16.6%, and members were net sellers (~$170M divested vs ~$125M acquired). The "single high-performer outliers" pocket named above is what a ~32% base rate manufactures; `docs/FILER_CONCENTRATION_STUDY.md` measured that pocket directly and found **no filer subset clearing zero at any floor**.
- **Stop Insider Trading Act, passed the House 232–198 on 2026-07-22** — bars members, spouses and dependent children from **purchasing** individual stocks. Senate passage is not expected. Recorded as a **termination risk on the input**, not a forecast: the screener filters purchases only.

**What this closes.** Of the four "modern persistent signal pockets" listed above, three are now measured: politician concentration (null — `FILER_CONCENTRATION_STUDY`), short post-trade windows (null — `SIGNAL_STUDY`, powered at 5d), and the outlier narrative (a base-rate artifact). Only the committee-membership pocket is unmeasured, and `S2.5` (committee filter) is deferred and unbuilt.

**Revised expectation, superseding the paragraph above.** It is no longer accurate to say the edge is "small and fragile." The accurate statement is: **no measured implementation of this thesis — including two run with professional resources and no lag disadvantage — shows a risk-adjusted edge, and the components this project could measure are powered nulls.** Any future CH citing §3.6 must cite this addendum with it.

## 4. What "increase risk responsibly" means concretely

Three tiers, in order of evidence support:

### Tier A — Strongest evidence, lowest controversy
- **Lower `congress.min_amount` from $15K (CH-006 drafted).** Single biggest gate per Phase 1; threshold is research-arbitrary; loosening expresses the strategy without changing per-trade risk math.

### Tier B — Strong evidence, more deliberation needed
- **Lower `claude.confidence_threshold` from 0.7 toward 0.55–0.65.** Conservative even by selective-execution literature; uncalibrated, so the specific value is somewhat ceremonial. Calibrate against actual Claude calls (need ≥10–20 to be meaningful) before committing to a specific lower bound.
- **Loosen `technical.rsi_lower/upper` from 35/65 toward 30/70 or 25/75.** The current band is already wide, but combined with the momentum + 50-MA + volume + earnings AND-stack creates a near-impossible compositional gate. Tier B because the issue is compositional, not single-dial.

### Tier C — Defer / do not touch
- **`risk.max_risk_per_trade_pct` (2%)** — at responsible ceiling; raising before ≥50 logged trades is the Tharp failure mode.
- **`risk.drawdown_halt_pct` (20%)** — matches universal practitioner consensus; loosening for a small account is asymmetric (limited upside, structural ruin risk).
- **`risk.max_portfolio_heat_pct` (10%)** — already at the upper edge of retail-aggressive. Internally consistent with 5×2% sizing.
- **`risk.trailing_stop_pct` (15–20%)** — already *looser* than swing literature recommends. If anything, this gets tightened in a future CH once we have winners to evaluate.

### What is explicitly NOT on the table
- No bypass mechanism for filters, ever (PERSONAS.md D3).
- No "high-conviction override" for specific politicians (D6 — channel judgment through Claude prompt versioning, not around it).
- No raising 2% risk-per-trade or 20% auto-halt during Phase 1-extended.
- No removing the trailing stop or changing the stop-on-execution semantics.

## 5. Recommended sequencing

The Phase 1 retrospective already recommends ship-order CH-005 (low-risk reflection-prompt change) → CH-006 (amount threshold) → Phase 1-extended. This research doc *reinforces* that sequencing and adds a Tier B candidate:

1. **Ship CH-005** — as scheduled. No risk-dial change.
2. **Ship CH-006** — with operator-chosen amount value. Tier A.
3. **Phase 1-extended for 10 trading days** — observe whether CH-006 produces the projected 5–10× signal volume and ≥1 BUY decision per 5 trading days.
4. **At Phase 1-extended close:** if Claude has logged ≥10–20 decisions, draft **CH-007 (Tier B):** confidence-threshold calibration informed by actual Claude decision quality. If still too few decisions, *also* loosen RSI band (compositional Tier B).
5. **Defer until ≥50 logged trades:** any change to 2%/trade, 20% halt, or position-size dials. These need real edge measurement to justify movement.

## 6. Open questions surfaced by the research (not for resolution in this doc)

- **STOCK Act regime caveat:** ~~should VISION.md §2 be updated to reflect the post-STOCK-Act collapse of the Ziobrowski edge from ~9.5% → ~0.9%?~~ **Resolved 2026-05-11** — VISION.md §2 updated; bullet now leads with Ziobrowski 2004/2011, names the Eggers & Hainmueller 2013 rebuttal, cites Huang & Xuan's post-STOCK-Act ~0.9% collapse, and reframes the project's ambition from "harvest the 12%" to "measure the residual." Documentation-honesty loop closed.
- **Politician concentration:** Eggers & Hainmueller and modern STOCK Act work both find that whatever residual edge exists is concentrated in a small number of high-performer politicians (Pelosi/NANC concentration). H2 (politician track-record gate, deferred) becomes more interesting after CH-006 if signal flow is dominated by zero-edge members like Salazar.
- **ATR stops:** `use_atr_stops: false` currently. The literature mildly prefers ATR-based to percentage stops for cross-volatility universes. Worth revisiting after Phase 1-extended produces winners to test the stop logic against.
- **Trade-count floor:** the 30-trade CLT minimum implies Phase 1-extended (10 trading days) is still under the threshold for strategy inference. Phase 2 entry should probably wait for ≥30 completed trade cycles regardless of P&L sign, not just the VISION.md §7 "4 weeks" calendar criterion.

---

## Citations

**Position sizing & risk-of-ruin**
- Van Tharp — *Definitive Guide to Position Sizing*; Van Tharp Institute educational materials
- Kelly criterion: `f* = W − (1−W)/R`
- BacktestBase — Risk-of-Ruin calculator + research

**Trailing stops & ATR**
- TrendSpider — ATR trailing-stops guide
- LuxAlgo — ATR stop-loss strategies (5 variants)
- Turtle Traders methodology (2N stop)

**Portfolio heat & position count**
- Elder's "6% rule"
- Babypips portfolio-heat tutorial

**Confidence-threshold practice**
- MDPI 2025 ML-trading confidence-threshold paper (Applied Sciences)
- Practitioner τ=0.55–0.65 default for selective execution

**Congress-following research**
- Ziobrowski et al. 2004 (Senate, +85 bps/month) — JFQA
- Ziobrowski et al. 2011 (House, +55 bps/month)
- Eggers & Hainmueller 2013 "Capitol Losses" — Journal of Politics (the rebuttal)
- Huang & Xuan — STOCK Act impact (alpha collapse from ~9.5% to ~0.9%)
- NANC vs KRUZ ETF tracker performance

**Statistical-significance & backtesting**
- Bailey & López de Prado 2014 — backtest false-discovery thresholds
- 30 trades CLT minimum; 100 limited; 200–500 institutional-grade

**Drawdown thresholds**
- Tradeciety — "The drawdown that will destroy you" (recovery math)
- Universal 20% practitioner standard (Tharp, Elder, prop-firm rules)

---

*This document is research output, not authorization. CH entries follow if the operator decides to act on any specific recommendation. The phase-gate discipline still binds: changes to silence-window-protected files (`config.yaml`, `prompts/`, `strategy/risk_manager.py`, `execution/broker.py`, `ai/claude_engine.py`) require deliberate CH authorship + operator approval.*
