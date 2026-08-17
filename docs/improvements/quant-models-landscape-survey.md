# Quantitative Models for CapTrader — Skeptical Landscape Survey

**Authored:** 2026-05-18
**Owner:** 🏗️ Architect (with 📈 Trading Expert weighing in)
**Status:** parked — research output, not authorization
**Trigger:** operator asked whether Hidden Markov Models (or similar techniques) are missing from CapTrader and whether we should be adding "stronger models to make money."

This is research output following the same discipline as `docs/RISK_RESEARCH.md` — a literature-grounded survey of the model families adjacent to systematic equity swing trading, evaluated honestly against CapTrader's actual scale, stage, and architectural constraints. CH entries follow if the operator decides to act on any specific recommendation; this doc alone authorizes nothing.

---

## TL;DR

**At our current scale (0 closed trades from the live filter stack) and stage (Phase 1-extended), almost every model below is premature.** The honest answer to "what should we add?" is: nothing, until we have ≥30 closed trades. Adding any model now means calibrating it on either synthetic backtest data (overfitting trap) or no data at all (engineering theater).

Three exceptions, all *post-hoc analysis* rather than signal generation:

1. **Bayesian credible intervals on post-trade metrics** (cheap, aligns with "measure the residual" framing in VISION.md §2).
2. **Carhart 4-factor attribution** as an offline analysis at Phase 2 entry (decides whether our alpha is real or just a small-cap-momentum tilt).
3. **SPY GARCH or realized-vol percentile as a defensive trade-frequency gate** (post-Phase-2 only; a kill switch, never a signal).

Everything else — HMM, Kalman, gradient boosting, LSTMs, RL, pairs, microstructure — is either redundant with what we already have (Claude + technical filters), or requires sample sizes we won't have for years, or violates the "every trade is traceable" architectural rule.

---

## 1. Hidden Markov Models / Markov-switching regime models

**What it is:** Assumes the market is in one of K unobserved "states" (bull / bear / choppy) with state-specific return distributions. Estimate via Baum-Welch (EM); infer current state via Viterbi or forward-backward. Hamilton 1989 introduced for U.S. GNP; Ang & Bekaert 2002 applied to international equity returns.

**Real-world use:** Regime overlay, not standalone signal. AQR and Man-AHL publish on regime-dependent risk premia (Ilmanen, *Expected Returns* 2011 ch. 19; Asness, Moskowitz & Pedersen 2013 on time-series momentum). Retail-quant treatment: Chan, *Algorithmic Trading* 2013 ch. 7.

**Fit for CapTrader:** Poor. Would slot in as Claude prompt input ("current regime: bear, P=0.78") or a position-sizing modulator. Does *not* improve the congressional signal directly. Two-state SPY HMMs are well-known to be ~80% redundant with a simple 200-MA filter (Nystrup, Madsen, Lindström 2017) — and we already have the 50-MA filter. Need ~500+ observations *per state* to estimate transition matrices stably.

**Failure modes:** (1) state labels unstable across estimation windows; (2) overfit on small K, underfit on large K, with no principled choice; (3) regime-switching backtests are a López de Prado favorite for selection bias (*Advances in Financial Machine Learning* 2018 ch. 11); (4) Harvey, Liu & Zhu 2016 — factor t-stats need ~3.0 after multiple-testing correction; regime overlays inherit and amplify this.

---

## 2. Kalman filters / state-space models

**What it is:** Recursively estimates a hidden state vector evolving linearly with Gaussian noise. Classic trading use: time-varying beta — `y_t = β_t · x_t + ε_t` where `β_t` drifts as a random walk.

**Real-world use:** Stat-arb shops use Kalman pairs heavily (Chan ch. 3; Pole, *Statistical Arbitrage* 2007). Two Sigma and DE Shaw have published on adaptive filtering for spreads. Less common for directional equity.

**Fit for CapTrader:** Poor. We're not running a pairs/spread strategy. With max 3 trades/week and 15–20% trailing stops, beta drift is dwarfed by stop distance. Possible legitimate slot: replacing the 10/30-MA momentum check with a Kalman-smoothed trend estimate — but that's a 0.5% improvement on a filter that is not our binding constraint.

**Failure modes:** Gaussian-noise + linear-dynamics assumptions violated at the tails; process-noise hyperparameter `Q` almost always overfit; extended/unscented variants add complexity without fixing misspecification.

---

## 3. GARCH and stochastic-volatility models for sizing

**What it is:** GARCH(1,1) models conditional variance as `σ²_t = ω + α·ε²_{t-1} + β·σ²_{t-1}`. SV models add a separate latent vol process. Output: forward vol estimate for sizing / stops.

**Real-world use:** Engle won the Nobel for ARCH in 2003. GARCH is genuinely used at the *risk-management* layer of banks (RiskMetrics, Barra), but for *trading signal* purposes vol forecasting is more often done via implied vol or realized-vol estimators on high-frequency data (Andersen, Bollerslev et al. 2003).

**Fit for CapTrader:** Most legitimate technical-model candidate on the list — but we already have a degraded version. Our config mentions "ATR×2 if volatility mode enabled" which is effectively a 14-day realized-vol estimator. **Smarter slot: SPY-level GARCH as a defensive trade-frequency gate.** When SPY GARCH vol exceeds the 80th percentile of its trailing distribution, skip the scan. Defensive use; doesn't require per-stock estimation; SPY has decades of data so overfitting risk is low. Minimum sample to fit GARCH(1,1) reliably: ~500 observations of the target series.

**Failure modes:** Parameters unstable across regimes; conditional vol forecast is mean-reverting too quickly during real crises (see Engle's own 2020 retrospectives); per-stock GARCH leads directly into the overfitting trap.

---

## 4. Factor models (Fama-French 5-factor, Carhart 4-factor)

**What it is:** Decompose returns into exposures to common factors: market, size (SMB), value (HML), profitability (RMW), investment (CMA) — momentum (UMD) in Carhart. Regress excess return on factor returns; get alpha + betas.

**Real-world use:** Lingua franca of institutional equity (Fama & French 1993, 2015; Carhart 1997). Hardened critique: Hou, Xue & Zhang 2015 (q-factor model) and Harvey, Liu & Zhu 2016 showed most factors don't survive multiple-testing correction — the "factor zoo" is mostly noise.

**Fit for CapTrader:** **Do not use for signal generation. Do use for retrospective attribution.** After ≥30 closed trades, regress trade-level returns on Carhart 4 factors using Ken French's freely downloadable data. If alpha intercept is positive and t > 2, we've found something. If positive but t < 2, indistinguishable from a momentum/small-cap tilt — exactly what Huang & Xuan's ~0.9%/yr residual would predict. **Cheapest, highest-information-per-effort addition on this list.** Not a model addition to the bot; an analysis routine for the reflection layer.

**Failure modes:** Need ≥30 trades minimum, even then standard errors are wide; daily factor data is noisier than the canonical monthly; temptation after seeing "negative SMB loading" to constrain strategy is curve-fitting on the same sample.

---

## 5. Gradient boosting (XGBoost / LightGBM)

**What it is:** Ensemble of small decision trees fit sequentially, each correcting prior residuals. For trading: frame "given features at t, predict next-20-day return ≥ 5%" and train on labeled history.

**Real-world use:** WorldQuant, Two Sigma, many systematic shops — typically on much higher-frequency data with millions of training rows. López de Prado *Advances in Financial Machine Learning* 2018 ch. 6 on cross-validation gotchas; Kaggle Jane Street / Optiver competitions for honest difficulty calibration.

**Fit for CapTrader:** **Clear no.** Non-trivial XGBoost without massive overfitting needs ~10,000+ labeled examples. We'll have ~50 trades/year. Even training on screener output (all candidates) yields maybe ~500/year — still an order of magnitude short. Cross-validation that should catch this fails because of leakage and non-stationarity.

**Failure modes:** Feature leakage; walk-forward CV often still leaks due to overlapping labels; "purged k-fold CV" works in theory, most implementations are wrong; SHAP plots create false confidence. Bailey, Borwein, López de Prado & Zhu 2014 ("Pseudo-mathematics and Financial Charlatanism") is canonical.

---

## 6. Neural networks / LSTMs / transformers

**What it is:** Deep nets learn nonlinear mappings from input sequences (price history, text embeddings) to outputs.

**Real-world use:** JPMorgan's LOXM for execution, Renaissance for short-horizon signals, bank NLP teams for news. For *swing trading on small samples*, approximately zero credible published evidence that deep nets beat well-specified linear models. Lim & Zohren 2021 ("Time-series forecasting with deep learning: a survey") — financial results are not robust.

**Fit for CapTrader:** **Hard no.** Slot is already filled: Claude Opus 4.7 is the "nonlinear reasoner over heterogeneous inputs" component, used correctly as a reasoner over structured inputs (not as a price predictor). Adding an LSTM that takes 60-day price history would burn weeks, fit noise, and replicate at best what 50-MA + RSI already does.

**Failure modes:** Deep nets on small samples memorize; transfer learning from FinBERT-style models is mediocre; implementation complexity violates "every trade is traceable" (CLAUDE.md rule 3).

---

## 7. Reinforcement learning (Q-learning, PPO)

**What it is:** RL learns a policy via trial and error against a reward function. Q-learning estimates state-action values; PPO directly optimizes a parameterized policy.

**Real-world use:** Genuinely used at the **execution layer** of large shops for order slicing (Nevmyvaka, Feng & Kearns 2006; JPM's LOXM around 2017). Use at the strategy layer outside crypto/HFT is largely unverifiable marketing.

**Fit for CapTrader:** **Comprehensively no.** RL needs millions of episodes; we'll have ~50/year. Execution policy = "market buy + Alpaca trailing stop" — no optimization to do. Reward shaping is where 90% of RL projects die at low frequency.

**Failure modes:** Reward shaping; sim-to-real gap (backtest vs. live Alpaca slippage); safe-exploration during live trading is either unsafe or so constrained as to learn nothing.

---

## 8. Bayesian methods / probabilistic programming

**What it is:** Treat parameters as distributions, not point estimates. Prior + data → posterior via Bayes' rule. PyMC/Stan are samplers (MCMC, NUTS). Key output for trading: parameter uncertainty — not just "Sharpe is 0.6" but "Sharpe is 0.6 with 90% CI [-0.2, 1.4]."

**Real-world use:** AQR (Asness on Bayesian shrinkage on expected returns); Bridgewater for macro nowcasting; pervasive in academic finance for small-sample parameter estimation. Meucci, *Risk and Asset Allocation* 2005; Gelman et al., *Bayesian Data Analysis* 3e.

**Fit for CapTrader:** **Second-most legitimate candidate. Not as a trading signal; as a post-trade analytics tool.** After 20 trades, the temptation to look at 12/20 = 60% win rate and conclude something is real. A Beta(1,1) prior + data gives posterior ~Beta(13,9) — 90% CI [0.41, 0.76]. Useful epistemic hygiene; 30 lines of Python without PyMC. The full PyMC stack is overkill; the **Bayesian mindset applied to the reflection layer** is high-value and near-free. Aligns directly with VISION.md §2's "measure the residual, don't assume it" framing.

**Failure modes:** Prior selection smuggles in beliefs; MCMC convergence diagnostics get skipped; hierarchical models tempt over-pooling.

---

## 9. Ensemble methods

**What it is:** Average or vote across multiple base models. Stacked version trains a meta-model on base outputs.

**Real-world use:** Every Kaggle winner; every large quant shop runs hundreds of models with a meta-allocator. López de Prado, *Machine Learning for Asset Managers* 2020; Gu, Kelly & Xiu 2020 ("Empirical Asset Pricing via Machine Learning").

**Fit for CapTrader:** **Nonsensical at our scale.** Ensembling models we shouldn't have built. The relevant ensemble for us is conceptual: congressional signal + technical filter + Claude reasoner + deterministic risk. We already have a four-component ensemble.

**Failure modes:** Hides individual-model weakness behind aggregate; cross-model correlation usually higher than naive estimates; violates traceability.

---

## 10. Pairs trading / statistical arbitrage

**What it is:** Two cointegrated assets, spread mean-reverts; short the rich one, long the cheap one, exit on reversion. Stat arb generalizes to baskets.

**Real-world use:** Morgan Stanley's "Black Box" group in the 1980s; industrialized at D.E. Shaw and Renaissance. Retail-popularized by Chan, *Algorithmic Trading* 2013 ch. 3–4; Gatev, Goetzmann & Rouwenhorst 2006 is the canonical empirical paper. Do, Faff & Hamza 2009 and Krauss 2017 show alpha decayed substantially post-2003.

**Fit for CapTrader:** Completely different strategy family, not an addition. Our edge thesis is *signal-driven directional* (congress as information advantage residual). Pairs is *spread-mean-reversion* (microstructure/liquidity premium). Bolting it on doubles scope and dilutes attribution. **Reject as a complement. Consider only as a successor strategy** if Phase 1-extended concludes the congressional residual is dead.

**Failure modes:** Cointegration breaks during regime shifts with worst timing; half-life of mean reversion overfit; retail transaction costs / short-borrow fees eat the residual.

---

## 11. Order-flow / microstructure models

**What it is:** Order-book dynamics: bid-ask spread evolution, order-flow imbalance, market-impact functions. Almgren & Chriss 2000 is canonical. Used to decide *when within a minute* and *how* to place an order.

**Real-world use:** HFT and institutional execution. Cartea, Jaimungal & Penalva, *Algorithmic and High-Frequency Trading* 2015.

**Fit for CapTrader:** **Completely irrelevant.** ≤3 trades/week, liquid US equities, tiny position sizes vs. daily volume, market orders via Alpaca. Slippage is decimals vs. our 15–20% trailing stop. Zero value.

---

## Top 3 recommendations (value-to-effort order)

### 1. Bayesian credible intervals on post-trade metrics — Phase 1-extended, low effort

Add credible-interval reporting to the weekly reflection layer. After every closed trade, update a Beta posterior on win rate and a Normal-Gamma posterior on per-trade return. Report the 90% CI in the weekly Claude meta-reflection prompt.

- ~50 lines of Python, no new dependencies.
- Aligns with VISION.md §2 "measure the residual" framing.
- Without it, we *will* over-interpret our first 5 trades.
- Slot: `ai/weekly_reflection.py` gains a "Bayesian credible intervals" section in `gather_weekly_data`; the v2 weekly reflection prompt (CH-005) gets a new placeholder. Future CH-XXX.

### 2. Carhart 4-factor attribution as offline analysis — Phase 2 entry, low effort

Once we cross 30 closed trades, run a one-shot factor regression on daily trade-level returns against Ken French's data. Don't bolt it into the bot. Answers: "Is our alpha distinguishable from a small-cap-momentum tilt?" Huang & Xuan's 0.9%/yr residual prediction is exactly what factor attribution tests.

- Single highest-information analysis we can run.
- Gated naturally by Phase 2 entry + ≥30 trade threshold.
- Slot: new `scripts/factor_attribution.py` or notebook. No production code changes. Future CH-XXX.

### 3. SPY-level GARCH / realized-vol percentile as defensive gate — Phase 2+, medium effort

*Only* if Phase 1-extended produces ≥1 closed cycle and Phase 2 entry is justified. Use SPY GARCH(1,1) (or simpler: SPY 30-day realized-vol percentile) to **skip scans** when macro vol is in the top quintile.

- Purely defensive — kill switch, never a signal.
- Uses decades of SPY data; no overfit.
- Protects against the failure mode where the congressional signal time-correlates with high-vol regimes.
- Slot: new `strategy/macro_gate.py` reads SPY history at scan start, returns `proceed | skip`. Pipeline calls it after the scheduler fires, before fetching Quiver. Future CH-XXX, post Phase 2 entry.

---

## Top 3 rejections

### 1. Gradient boosting / XGBoost — reject

Under 100 labeled examples in our first two years vs. the 10,000+ the model class needs. Any CV result will be curve-fitting. Most likely failure mode for technically capable solo operators.

### 2. LSTM / transformer price prediction — reject

Claude Opus 4.7 already occupies the "nonlinear reasoner over heterogeneous inputs" slot with vastly more world knowledge than anything we'd train. Adding a price-history LSTM is strict redundancy at best, architectural confusion at worst.

### 3. Reinforcement learning for execution — reject

We don't have an execution problem — we have a "do we trade at all" problem. RL at 3 trades/week is textbook "solution looking for a problem at your scale."

---

## The meta-question: is any model addition premature?

**Yes — with 0 trades from the live filter stack, model selection is operating on pure prior.** Adding any model now would either be calibrated on synthetic backtest data (with all the López de Prado overfitting risks) or on no data at all (engineering theater).

**Smallest sample at which model selection becomes meaningful:**

- For binary outcome (win/loss): `n ≈ 30` to distinguish a 60% win rate from 50% at p < 0.05 (one-sided binomial); ~250 if true rate is 55%.
- For continuous metric (Sharpe): standard error of Sharpe scales as `~1/√n`; need ~60 trades for SE ~0.13, the minimum to distinguish Sharpe 0.5 from 0 with any confidence.
- **Practical threshold:** 30 closed trades before any model is *added*; 60 before any model is granted *decision authority*. At 3 trades/week max, that's 10–20 weeks of *active* trading — given Phase 1-extended is currently still at 0 trades, this is 6–12 months of calendar time.

Until then, the highest-leverage investment is not modeling — it's **measurement infrastructure**:

- Trade-level logging (we have this).
- Per-component attribution: which gate rejects the most candidates? (We have funnel-stage counters via CH-005 v2 reflection.)
- Per-politician hit rates (deferred behind CH-012 scaffold; CH-012a/b drafted).
- **Bayesian credible intervals on all of the above** (Recommendation #1).

We can't model our way out of not having data.

---

## Architect verdict — what changes (if any) flow from this

**No CH authored from this doc.** This is research output, parked as a reference for future decisions. Three follow-on possibilities, each gated by phase:

1. **Phase 1-extended, after first closed trade cycle:** consider authoring a CH for Bayesian credible intervals in the weekly reflection layer. Low risk, no behavior change to trading itself.
2. **Phase 2 entry (≥30 closed trades):** Carhart factor-attribution analysis. Pure post-hoc; no production-code change.
3. **Phase 2+, only if SPY macro vol becomes a documented gap in retrospective analysis:** consider authoring a CH for a defensive macro gate.

The operator-asked question — "are we missing Hidden Markov Models?" — answers as: no, we're not. HMM is largely redundant with the 50-MA trend filter we already enforce, doesn't address the binding constraint (which is signal volume → Claude calls, currently 0), and would mostly serve as Claude prompt input rather than a deterministic decision. The current architecture's right answer to regime questions is to let Claude reason over the regime qualitatively, not to bolt on a regime classifier.

---

## Appendix: techniques not in the main list

- **Cointegration / Engle-Granger & Johansen tests** — foundational for pairs trading; irrelevant outside that family.
- **Change-point detection (CUSUM, Bayesian online changepoint, PELT)** — modestly interesting as a structural-break alarm on our own equity curve after 50+ trades. Cheap to implement, defensive in spirit. Future Phase 3 candidate.
- **Copulas for tail-dependence modeling** — overkill for a 5-position long-only equity strategy. Skip.
- **Anomaly detection (isolation forests, autoencoders)** — could flag unusual congressional disclosures (a politician far from their normal pattern). Too few disclosures per politician to fit anything stable. Skip until Phase 3+.
- **Sentiment NLP on news/Twitter layered on Quiver** — most legitimate "addition" not on the main list. Claude can do ad-hoc sentiment as part of its reasoning step, which is probably enough. A "fetch top 3 recent news headlines and pass them in the Claude prompt" enhancement is cheap and aligned with the reasoner-centric architecture. News-sentiment alpha decays in months (Tetlock 2007 vs. follow-up replications) — don't expect a durable edge.
- **Conformal prediction** — distribution-free prediction intervals. Pairs well with the Bayesian-mindset recommendation. Watch the space; not yet worth integrating.

---

## Citations

Beyond what is already in `docs/RISK_RESEARCH.md`:

- Hamilton, J. D. (1989). A new approach to the economic analysis of nonstationary time series and the business cycle. *Econometrica*.
- Ang, A., & Bekaert, G. (2002). International asset allocation with regime shifts. *Review of Financial Studies*.
- Nystrup, P., Madsen, H., & Lindström, E. (2017). Long memory of financial time series and HMMs.
- Chan, E. P. (2013). *Algorithmic Trading: Winning Strategies and Their Rationale.*
- Ilmanen, A. (2011). *Expected Returns.*
- Asness, C., Moskowitz, T., & Pedersen, L. (2013). Value and momentum everywhere. *Journal of Finance*.
- Pole, A. (2007). *Statistical Arbitrage.*
- Andersen, T., Bollerslev, T., et al. (2003). Modeling and forecasting realized volatility. *Econometrica*.
- Fama, E. F., & French, K. R. (1993; 2015). Common risk factors / a five-factor asset pricing model.
- Carhart, M. M. (1997). On persistence in mutual fund performance. *Journal of Finance*.
- Hou, K., Xue, C., & Zhang, L. (2015). Digesting anomalies (q-factor model). *Review of Financial Studies*.
- Harvey, C. R., Liu, Y., & Zhu, H. (2016). …and the cross-section of expected returns. *Review of Financial Studies*.
- López de Prado, M. (2018). *Advances in Financial Machine Learning.*
- López de Prado, M. (2020). *Machine Learning for Asset Managers.*
- Bailey, D., Borwein, J., López de Prado, M., & Zhu, J. (2014). Pseudo-mathematics and financial charlatanism. *Notices of the AMS*.
- Gu, S., Kelly, B., & Xiu, D. (2020). Empirical asset pricing via machine learning. *Review of Financial Studies*.
- Lim, B., & Zohren, S. (2021). Time-series forecasting with deep learning: a survey.
- Henderson, P., et al. (2018). Deep RL that matters.
- Nevmyvaka, Y., Feng, Y., & Kearns, M. (2006). Reinforcement learning for optimized trade execution.
- Almgren, R., & Chriss, N. (2000). Optimal execution of portfolio transactions.
- Cartea, Á., Jaimungal, S., & Penalva, J. (2015). *Algorithmic and High-Frequency Trading.*
- Gatev, E., Goetzmann, W., & Rouwenhorst, K. (2006). Pairs trading: performance of a relative-value arbitrage rule. *Review of Financial Studies*.
- Do, B., Faff, R., & Hamza, K. (2009). A new approach to modeling and estimation for pairs trading.
- Krauss, C. (2017). Statistical arbitrage pairs trading strategies: review and outlook. *Journal of Economic Surveys*.
- Gelman, A., et al. (2013). *Bayesian Data Analysis*, 3rd ed.
- Meucci, A. (2005). *Risk and Asset Allocation.*
- Tetlock, P. C. (2007). Giving content to investor sentiment. *Journal of Finance*.
