# Vision — Congressional Trade-Following Stock Bot (v1)

**Project codename:** CapTrader
**Owner:** [You]
**Target market:** United States (personal use)
**Status:** Draft v1 — for review
**Last updated:** April 11, 2026

---

## 1. The one-sentence pitch

A self-hosted, Claude-powered trading bot running on a personal HP Omen 35L workstation that follows U.S. congressional stock trade disclosures, validates them against technical indicators, consults Claude for final judgment, and executes swing trades with trailing stops through Alpaca — designed to generate supplemental income while serving as a hands-on learning project in AI-augmented trading systems.

## 2. Why now

Three things converged that make this project viable:

- **Congressional trade data is now programmatically accessible.** The STOCK Act requires disclosure within 45 days, but platforms like Quiver Quantitative, Capitol Trades, and Senate Stock Watcher now parse these filings into structured APIs within hours of publication. The original Ziobrowski et al. work (2004 Senate, +85 bps/month abnormal returns; 2011 House, +55 bps/month) is what made congress-following famous, but the literature has moved on: Eggers & Hainmueller's "Capitol Losses" (2013, *Journal of Politics*) is the canonical rebuttal — average congressional portfolios *underperformed* by 2–3%/year over 2004–2008. Huang & Xuan find that pre-2012 Carhart alpha of ~9.5%/year **collapsed to ~0.9% (statistically insignificant) post-STOCK-Act** — exactly the regime this project operates in. The published edge in 2026 is small, fragile, and politician-concentrated (powerful committee members, single high-performer outliers, short post-trade windows). This system is built to *measure* whether our specific filter-stack + technical validation + Claude judgment extracts any of that residual signal — not to harvest a 12%/year premium that no longer exists in the literature. See `docs/RISK_RESEARCH.md` §3.6 for the full citation chain. **Updated 2026-09-02:** the chain now closes at §3.6a — the two ETFs implementing this thesis since 2023 (NANC, KRUZ) show **no significant risk-adjusted outperformance** (Baulkaran & Jain, _Economics Letters_ 250, 2025), only ~32% of congressional portfolios beat the S&P in 2025, and a House-passed bill would bar members from **purchasing** individual stocks at all. The premise of this bullet — that the data is newly and durably accessible — has a statutory expiry that was not contemplated when it was written. See `docs/EXTERNAL_CORROBORATION.md`.
- **Amendment A1 (2026-09-03) — a second signal source is admitted for STUDY ONLY: opportunistic open-market insider purchases (SEC Form 4, transaction code P).** Filed the day after CH-032 `stop` was accepted, on `docs/NEXT_THESIS_SCREEN.md`, which sized six candidate signal sources against one yardstick (`research/studies/sample_size.py`) *before* any adapter was written — the discipline `docs/FINAL_RETROSPECTIVE.md` §7 item 5 says this project should have started with. Insider purchases were the only candidate whose published effect (Cohen, Malloy & Pomorski, *J. Finance* 2012: 82 bp/month value-weighted) clears the 0.347%/signal floor on a sample that already exists (~8,200 issuer-filing-day clusters a year, twenty years of free SEC bulk history), and the only one whose question a study can resolve in either direction. The named threat is *Finance Research Letters* 72 (2025): the returns vanish under a realistic dollar cap and are negatively correlated with liquidity. **What A1 admits:** a read-only study under STORY_MAP S13.1, pre-registered in `docs/INSIDER_PREDECLARATION.md` with the failure branch pre-committed to `stop` and the directional rule applying. **What A1 does not admit:** a `data/insiders.py` adapter, any pipeline, config or prompt change, or any live entry — those require the study's success branch and, for live entry, a strategy review (CH-033). This bullet does not reopen the congressional thesis. **Outcome, same day (`docs/INSIDER_STUDY.md`): abandoned at the power gate — 5,269 primary events against the 6,821 required; no return computed; failure branch `stop` taken.** The declared n would accrue by ~2029-Q1, but study 2 measured the gate's dependence assumption to be 3.7× too optimistic, so a 2029 re-run would be underpowered; the honest horizon is ~110 years (`docs/INSIDER_STUDY.md` §4). **Study 2, same day (`docs/INSIDER_PREDECLARATION_2.md`, `docs/INSIDER_STUDY_2.md`): the paper's own all-trades classification cleared the gate (n = 7,584) and the returns test FAILED the pre-committed rule — 21-session excess −0.170%/signal, DK lower bound −1.115% vs +0.347%; `stop`.** No evidence of edge; no effect as large as the published 82 bp appears on the tradable population (one-sided 95% upper bound +0.774%, on a different estimand from the paper's — `docs/INSIDER_STUDY_2.md` §4.2); a small residual is not excluded and, at the measured dependence (SE 3.7× naive), cannot be resolved in under ~80 years. Declared the last variant on this population. **A1 is closed. The screen's candidate list has no survivor.**
- **⛔ Dropped — Amendment A2 was never implemented (dropped 2026-10-17, no S14 code was ever written). Kept as the record; see the A2 entry in §2 and `docs/CHANGE_HYPOTHESIS.md` §24.** **Amendment A3 (2026-09-07) — the Trend Program's allocation, and a defect in §9 it exposes.** The CH-037 sign-off panel found that at the allocation §9 carried, **the program cannot buy one share**: SPY's August 2026 month-end close is $767.05 against `allocation_usd: 500`, so `floor(500 / 767.05) = 0`, and with the rule reading IN (SMA10 $712.96) the program's first-ever action would be a zero-share order the broker rejects. The defect appears in no prior document — not `docs/TREND_PROGRAM_AMENDMENT.md`, not STORY_MAP §14, not CH-036's twenty conditions. **On the operator's decision (2026-09-07), the paper-phase allocation is $5,000.** Two things this amendment deliberately does *not* do. It does not add fractional-share support: `execution/position_tracker.py:325` computes `abs(int(float(position.qty)))`, so a fractional position reads as zero shares and becomes **invisible to the naked-position detector** — it would resolve the stop-coverage collision by truncation, which is worse than the carve-out CH-036 argued over. And it does not change **Phase 2's $500 of real capital**, which carries the identical zero-share defect: that figure is unreachable without the second strategy review CH-036 requires, and raising the first live rung tenfold is that review's business, not a side effect of unblocking a paper phase. `programs.trend.allocation_usd` is bounded at ≤ $5,000 in strict Pydantic (CH-036 condition 15), so $5,000 is the ceiling and any increase is itself a CH.

- **Amendment A2 — NOT IMPLEMENTED. Dropped 2026-10-17.** The implementation
  CH (CH-038) and its standalone alternative (CH-038b) are both closed
  `superseded` under the pre-registered §21 stopping rule; see
  `docs/CHANGE_HYPOTHESIS.md` §24. Three five-lens-panel rounds raised 53, then
  59 conditions, and the third revision introduced five new blocking defects of
  its own — including a design that silently dropped the Tinker Lockout and put
  an order-placing path outside every governed kill switch. **No S14 code was
  ever written.** The amendment's §7 operational gates are moot. A future trend
  program is a new amendment, not a revision of this one (§24.7). The original
  text of the amendment is kept below as the record.
- **Amendment A2 (2026-09-04) — the Trend Program.** On the operator's decision (`docs/TREND_PROGRAM_AMENDMENT.md`, decisions D-A–D-H confirmed 2026-09-04), the system adds a second, independent program: a monthly 10-month-SMA trend rule on SPY (Faber 2006/2013), held as a fixed-dollar allocation. **This is an adopt-not-test decision.** Its edge cannot be demonstrated from this account (`docs/NEXT_THESIS_SCREEN.md` §3.5) and the program makes no outperformance claim; its purpose is drawdown control and governed automation. It is excluded from §7's performance gates and governed by operational gates only (`docs/TREND_PROGRAM_AMENDMENT.md` §7). It does not reopen the congressional program, whose entry path is hard-off by its own switch. Specification: `docs/TREND_PROGRAM_AMENDMENT.md` §1. **Execution for this program is not authorized by this amendment**; it requires the strategy review in §8 of the amendment.
- **Alpaca provides free, API-native stock trading with trailing stop support.** Commission-free execution, paper trading for development, and a Python SDK that supports `TrailingStopOrderRequest` out of the box. The brokerage layer is no longer a barrier.
- **Claude's reasoning at $3/MTok makes AI judgment economically trivial for swing trading.** A bot that scans twice per day and makes a handful of Claude calls costs under $5/month. Claude's ability to synthesize congress signals + technical data + news context into a structured trade decision is the key differentiator over simple rule-based systems.

This project would have been impossible two years ago: the data wasn't available, the brokerages weren't API-friendly, and the AI was either too expensive or too unreliable.

## 3. Who this is for

**Primary and only user:** the builder-operator — a technically capable individual who:

- Owns a powerful local machine (HP Omen 35L, 128GB RAM, RTX 5080)
- Is comfortable with Python and can modify code with Claude Code's help
- Wants supplemental income but treats the project as a learning vehicle for AI-augmented systems
- Has risk capacity for a starting stake they can afford to lose
- Accepts that the *learning payoff* is the primary and most reliable return

**Explicitly not for:** anyone trading other people's money, anyone who cannot treat the initial stake as fully at-risk capital, anyone expecting guaranteed returns, or anyone who wants a black-box "set it and forget it" solution.

## 4. The problem

Two pains, stacked:

**Surface pain:** Congressional stock trade data is publicly available and historically profitable to follow — but tracking 535 members, filtering for high-conviction signals, validating against technical indicators, timing entries, setting trailing stops, and managing risk across multiple positions is a full-time job. The information edge exists but the labor cost of exploiting it manually is prohibitive.

**Deeper pain:** Existing tools solve only pieces of the puzzle. Capitol Trades shows you the data but doesn't trade. Alpaca executes but doesn't think. Claude reasons but doesn't persist. Stock screeners filter but don't know about congress. There is no integrated system that combines congressional intelligence + technical validation + AI judgment + automated execution + disciplined risk management in a self-hosted, fully transparent package.

The builder-operator wants to own every layer of the stack, understand every decision, and maintain full sovereignty over the system — no SaaS fees, no black boxes, no vendor lock-in.

## 5. What it is

A Python service running on the Omen workstation, orchestrated by APScheduler, that executes the following pipeline twice per trading day:

**Core pipeline:**

```
Congress Data (Quiver API)
    ↓ filter: large purchases, recent disclosures, top politicians
Technical Validation (Alpaca market data + pandas-ta)
    ↓ filter: above 50-MA, healthy RSI, volume confirmation, no imminent earnings
Claude Decision Engine (Anthropic API)
    ↓ structured judgment: BUY / SKIP / WATCH with confidence + reasoning
Risk Manager (deterministic Python)
    ↓ position sizing (2% rule), portfolio heat check, max positions check
Execution (Alpaca API)
    ↓ market buy + trailing stop sell (15-20%)
Logging & Reflection (SQLite + Claude weekly meta-review)
```

**Core components:**

- **Data Layer** — Congressional trade disclosures via Quiver Quantitative API, market data via Alpaca, news via web search
- **Screener** — Filters congress trades by size ($1K+, lowered from $15K per CH-006 on 2026-05-11), recency (< 7 days since disclosure), and politician track record. Detects convergence (multiple members buying the same stock)
- **Technical Validator** — Calculates and checks: 50-day MA trend, 10/30-day MA crossover, RSI (14), volume ratio, ATR. All filters must pass
- **Claude Decision Engine** — Receives the congress signal + technical snapshot + recent news. Returns structured JSON: action, confidence, reasoning, risk notes, suggested stop percentage. Claude is the brain; Python is the gatekeeper
- **Risk Engine** — Hard-coded Python module that gates every decision against deterministic rules. Claude cannot override this layer. Ever. Enforces: 2% max risk per trade, max 5 open positions, max 10% portfolio heat, no trades near earnings
- **Execution Engine** — Places orders via `alpaca-py`: market buy, then immediately places a trailing stop sell order (GTC)
- **Memory & Reflection** — SQLite for all structured data (signals, trades, Claude logs, daily snapshots). Three-layer reflection system (see 5a)

**Architectural principles:**
- Claude *reasons*, Python *executes*. Risk rules are deterministic code, never AI decisions.
- The system compounds knowledge over time through reflection. It should make measurably better decisions the longer it runs.
- Every decision is fully traceable: from the original congress disclosure, through every filter, to Claude's reasoning, to the final order.

**⛔ Dropped — Amendment A2 was never implemented (dropped 2026-10-17, no S14 code was ever written). Kept as the record; see the A2 entry in §2 and `docs/CHANGE_HYPOTHESIS.md` §24.** **Second program — Trend (Amendment A2).** Runs inside the same scheduler and shares the execution, reconciliation, logging, alerting and phase-gate layers. It has no screener, no technical validator, no Claude call and no per-trade risk sizing: one deterministic monthly decision over one allocation (`programs.trend.allocation_usd`). The risk engine's account-wide guards (drawdown halt, Tinker Lockout, execution authorization, live gate) apply to it unchanged. **CH-036 (2026-09-04) found the previous sentence false as written:** the stop-coverage detector and the drawdown halt both skip Steps 1–5 and would suppress this program's own exit; see CH-036's conditions 4–5. **The operator accepted CH-036 on 2026-09-06 choosing D-B option (i), then reversed to option (ii) on 2026-09-11** after the CH-037 panel priced (i) at 13–17 days with a new failure mode inside the stop-coverage detector. **Under (ii) the collision described above does not arise at all:** the program carries a **server-side trailing stop of 25–30%**, so its position is covered like any other, `detect_unprotected_positions` is **not modified**, no exemption exists, and the drawdown halt cannot strand an unprotected position because the broker holds the exit. The account-wide guards therefore *do* apply to this program essentially unchanged — the sentence CH-036 found false becomes true only because the program stopped being stop-less, not because the claim was rehabilitated. What still requires care is **measurement** separation, not safety: trend trades must not contaminate `count_completed_cycles`, the weekly trade cap, portfolio heat, or the Layer-3 reflection, and that is scoped at the callers, never inside a guard. The reversal moves toward the conservative branch, which VISION §7's directional rule permits and which the reverse would have barred. Authorization extends to the implementation CH and the paper phase only; **live requires a second strategy review.** Each program has its own switch (`programs.congress.enabled`, `programs.trend.enabled`); enabling one cannot enable the other.

## 5a. Reflection architecture

Adapted from an earlier three-layer reflection design, tuned for congress-following swing trades.

**Layer 1 — Pre-decision context retrieval (every signal)**
Before Claude evaluates a new congress signal, the system queries the SQLite database for the most similar past situations: same politician, same sector, similar technical setup, similar market conditions. Claude receives this history as context — including what happened last time. This is how the bot avoids repeating its own mistakes.

**Layer 2 — Post-trade reflection (per closed position)**
When a position closes (trailing stop triggered, or manual exit), an automatic reflection entry is generated: original thesis, actual price action, P&L, time held, and a brief post-mortem. Stored to SQLite immediately. This builds the institutional memory of the system.

**Layer 3 — Weekly meta-reflection (scheduled, Claude-powered)**
Every Sunday evening, Claude receives the full week's trade data, reflections, and decision logs. It produces a structured pattern-recognition report: recurring themes, strategy strengths, areas of concern, and one recommended focus for the operator's attention. This is NOT a prompt-change suggestion — it's an attention-direction signal.

**Guard rails on reflection:**
- Reflection influences *reasoning* (context, pattern recognition), never *execution constraints* (risk engine, position sizing, stops remain deterministic Python)
- The operator does not edit stored reflections — editing memory turns the system into a manual strategy with extra steps

## 6. What it is NOT (non-goals for v1)

Being explicit to fight scope creep:

- Not a day-trading system (the congressional program held days to weeks; the trend program would have held months — ⛔ never built, see Amendment A2)
- Not a service for others (personal use only)
- Not options, futures, leverage, or shorting (long-only, cash account)
- Not crypto trading (stocks only via Alpaca)
- Not a web dashboard (console + logs for v1)
- Not multi-broker (Alpaca only)
- Not high-frequency (decision loop twice per day, not per second)
- Not a trade-simulation engine (simulated fills invite parameter-fitting). **Read-only signal measurement is permitted from Phase 1** and is the primary instrument for the §12 open questions — see STORY_MAP S13.1. *Amended 2026-08-13 by the CH-031 T3 review.*
- Not a mobile app (check logs remotely via SSH if needed)
- Not an automated prompt optimizer (hypothesis-driven changes only)

## 7. Success criteria

**Phase 1 — Paper trading (2 weeks)**
- Service runs on the Omen, survives reboots
- Full pipeline completes without crashes for 7 consecutive trading days
- Every decision logged with structured reasoning in SQLite
- Console output provides clear daily summaries
- Claude produces sane, explainable trade recommendations (human-reviewed)
- **Primary metric:** 10 consecutive trading days of uninterrupted paper trading with fully traceable decisions

**Phase 2 — Live small ($500 capital, 4 weeks)**
- Real orders execute correctly on Alpaca
- Risk engine catches at least one violation attempt (proving it works)
- Trailing stops trigger correctly on at least one position
- Reflector produces meaningful weekly patterns
- **Primary metric:** survive 4 weeks live with no software-caused losses (market losses are fine — bugs are not)
- **Secondary metric:** not worse than SPY buy-and-hold over the same period
- **ENTRY GATE — the numeric bar was STRUCK 2026-09-02** on the operator's acceptance of CH-032 `stop` (condition 2). It formerly read *"mean excess ≥ 0.25%/signal with the lower 95% bound above 0.121%"* on filing events accruing after 2026-08-08. It is **not replaced with another number.** Three independent defects made it worse than no bar at all: at n=121 it required a point estimate above **0.805%/signal**, which `SIGNAL_STUDY` had already excluded at ~0.64%; it tested the **parent** population rather than the admitted one (CH-031 item 4 contradicting item 5 within one verdict); and its event-clustering did not absorb cross-date overlap at the traded horizon, understating its own standard error by roughly **2×** and therefore biasing a lower-bound gate toward **false re-entry**. *A project governed by a test it cannot pass is not governed — and a passable-looking test left standing in a binding document is how a future operator re-enters on a bar nobody can clear.*

  **What replaces it is a requirement, not a threshold.** Setting a fresh number now would repeat the original error: specifying a test before knowing the population it must run on. Any future re-entry bar must, before it is binding:
  1. be specified **on the population that would actually be traded** (the admitted set), not on its parent;
  2. state its **power and minimum detectable effect** at the n it can realistically reach, and be abandoned rather than weakened if the MDE exceeds the effect the strategy needs;
  3. use clustering that **absorbs cross-date overlap at the traded horizon**, with the SE construction stated explicitly and checkable;
  4. be **pre-registered before the data it will run on exists**, and pre-commit its failure branch to `stop`.

  Recorded honestly: **CH-032's terminal finding is that no test this system can run resolves the question within a human lifetime** — the old bar needed ~11,800 non-overlapping clusters on the conditioned population (**720–985 years**) or n≈3,405 filing events on the raw one (~28 years). A future bar satisfying the four requirements above will therefore most likely be **unreachable rather than merely unmet**, and discovering that is a legitimate outcome, not a failure of specification.

- **THE DIRECTIONAL RULE (binding, adopted from CH-032 conditions; the Trading Expert's and PM's votes were conditioned on it being recorded here):** *A pre-registration may be resolved early only toward the **more conservative** outcome (`stop` / stay off), never toward the permissive one (re-entry) — and only on evidence that is (a) **independent** of the pre-registered object, (b) **higher-powered** than the pre-registered test, and (c) **filed before the panel convened**.* The asymmetry is the point: motivated reasoning does not surrender the outcome it wanted, so an early stop is self-authenticating in a way an early re-entry never is, and the distinction is checkable from the ledger by an outsider.

- **`execution.enabled` is a governed state.** Reversal requires a strategy review under `docs/STRATEGY_REVIEW.md`, and as of CH-033 the flag is enforced in code rather than honoured by convention. It may not be deleted, nor may `strategy/phase_gate.py`, the `--live` path, or `.live_confirmed` (CH-032 condition 5). **This clause wins on precedence over anything in `config.yaml`.**

- **⛔ Dropped — Amendment A2 was never implemented (dropped 2026-10-17, no S14 code was ever written). Kept as the record; see the A2 entry in §2 and `docs/CHANGE_HYPOTHESIS.md` §24.** **Trend Program (A2) — operational gates only.** Paper: two monthly decision dates executed correctly, each verified against a hand computation recorded in the ledger, plus one restart-idempotency check (`docs/TREND_PROGRAM_AMENDMENT.md` §7). Live small: four weeks, no software-caused loss. Earned scale: one full exit-and-re-entry cycle executed correctly live. **No P&L or Sharpe criterion applies to this program at any phase**, by design — a strong or weak year is not evidence about the rule.

**Phase 3 — Earned scale ($2,000–$5,000 capital, 90 days)**
- 90 days of live operation with SQLite memory accumulating
- Reflector-generated lessons demonstrably improving Claude's context
- **Primary metric:** positive or break-even P&L across 90 days
- **Secondary metric:** Sharpe ratio > 0.3
- **Graduation gate:** only after Phase 3 success do we consider scaling further

**Learning success (parallel, independent of P&L):**
- Deep understanding of Claude API integration for structured decision-making
- Production-grade Python trading bot that serves as a portfolio piece
- Practical experience with congressional data analysis
- Comfort with Alpaca's API and order management

## 8. Risks and mitigations

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Bot loses the starting capital | Medium | Low (accepted loss) | Hard drawdown limits, trailing stops, no revenge deposits |
| Software bug causes unintended trade | Medium | Medium | Hard-coded risk engine, max position size, paper trading first |
| Alpaca API outage or rate limit | Low | Low | Retry logic, circuit breakers, safe pause on failure |
| Claude hallucinates a trade signal | Medium | Low | Structured JSON output, confidence threshold (0.7+), risk engine gates all decisions |
| Quiver API goes down or changes | Medium | Medium | Fallback to cached data, alert operator, pause new signals |
| Congress data is too delayed to be useful | Medium | Medium | Filter by disclosure recency (< 7 days), monitor actual performance vs. timing |
| Scope creep kills the project | High | High | This doc. The "not" list. Phase gates. |
| Motivation dies when P&L goes red | Medium | High | Learning goals are independent of P&L. The repo is the prize. |
| Market hours mismatch with schedule | Low | Low | Scans at 8:00 AM and 1:00 PM ET, well within market hours |
| Tax complexity | Certain | Low | Alpaca provides 1099; keep trade count manageable |

## 9. Phased rollout

**Phase 0 — Foundation (this session)**
Finish the PM docs (Vision → Personas → Story Map). Generate Claude Code init prompt. No code yet.

**Phase 1 — Paper trader with brains (2 weekends via Claude Code)**
- Repo scaffold with modular architecture
- Alpaca connection (paper mode) via `alpaca-py`
- Quiver Quantitative API integration for congress data
- Technical indicator calculations via `pandas-ta`
- Claude Decision Engine with structured prompts
- Risk engine with deterministic rules
- SQLite logging for everything
- Reflection layers 1 & 2 from day one
- Console monitoring with `rich` output
- APScheduler running the pipeline at 8:00 AM and 1:00 PM ET
- Runs 10 trading days in paper mode

**Phase 2 — Live small (1 session build, 4 weeks running)**
- Flip Alpaca to live mode with `--live` flag
- $500 real capital
- **⛔ Dropped — Amendment A2 was never implemented (dropped 2026-10-17, no S14 code was ever written). Kept as the record; see the A2 entry in §2 and `docs/CHANGE_HYPOTHESIS.md` §24.** Trend Program (A2): `programs.trend.allocation_usd: 500` — **DEFECTIVE, see Amendment A3.** At SPY $767 this buys zero shares. Left unchanged deliberately: this is the *live* figure, it is unreachable without the second strategy review CH-036 requires, and that review must set it against then-current prices. **The paper phase, which is what CH-036 authorized, runs at $5,000 (A3).** Live only after the three congressional paper positions have closed (amendment D-E)
- Risk engine enforced, trailing stops active
- Weekly Meta-Reflector added (Layer 3, Claude API)
- 14-day no-change window enforced from day one
- Weekly operator review of trade logs and reflections

**Phase 3 — Earned scale (after Phase 2 proves itself)**
- Scale to $2,000–$5,000 capital
- **⛔ Dropped — Amendment A2 was never implemented (dropped 2026-10-17, no S14 code was ever written). Kept as the record; see the A2 entry in §2 and `docs/CHANGE_HYPOTHESIS.md` §24.** Trend Program (A2): `programs.trend.allocation_usd` to $2,000–$5,000, only after one exit-and-re-entry cycle has executed correctly live. **Note (A3):** the paper phase already runs at the $5,000 ceiling, so this rung is about *real* capital only; the Pydantic bound is `le=5000` and raising it is a CH in its own right.
- Backtesting engine added (GPU-accelerated on the 5080)
- Politician ranking system based on accumulated performance data
- Notification system (email or Discord)
- Web dashboard for visualization

## 10. Tech stack (locked for v1)

| Layer | Choice | Rationale |
|---|---|---|
| OS | Windows (HP Omen 35L) | Primary machine, can run via WSL2 or native Python |
| Language | Python 3.12+ | Dominant for trading bots, best library ecosystem |
| Broker API | `alpaca-py` | Commission-free, trailing stop support, paper trading built-in |
| Congress data | Quiver Quantitative API | Structured JSON, Python package, covers both chambers |
| Insider data — **study only, Amendment A1** | SEC Insider Transactions Data Sets (quarterly bulk TSV, free, no key, 2006q1→) | Reproducible from a cold start; no new dependency (`requests` + `pandas`). Not a pipeline input until `docs/INSIDER_PREDECLARATION.md` §7's success branch fires |
| AI engine | Claude Opus 4.7 via `anthropic` SDK | Best reasoning for trade judgment, ~$15/$75 per MTok |
| Technical analysis | `pandas-ta` | Comprehensive indicator library, pandas-native |
| Market data | Alpaca Market Data API | Free with account, real-time and historical |
| Structured output | Pydantic | Schema enforcement for Claude responses — non-negotiable |
| Database | SQLite via `sqlite3` | Zero setup, local, sufficient for this scale |
| Scheduling | APScheduler | Reliable, cron-like scheduling in Python |
| Console output | `rich` | Color-coded, formatted terminal output |
| Logging | Python `logging` + `rich` | Structured logs with rotation |
| Configuration | `.env` + `config.yaml` | Secrets separated from strategy parameters |

## 11. Relationship to earlier work

CapTrader is **separate and independent** from the operator's earlier trading-bot design work:

- The earlier design targeted a different market and local models
- CapTrader trades stocks on Alpaca using Claude API
- They share architectural DNA (reflection system, risk engine philosophy, phase gates, anti-tinkering defenses) but no code or capital
- Nothing in CapTrader depends on the earlier work at run time
- CapTrader has its own success criteria (§7)

## 12. Open questions (to resolve in later docs)

- Exact scan schedule — 8:00 AM and 1:00 PM ET, or different times?
- Confidence threshold for execution — 0.7? 0.75? 0.8? → MVP Scope doc
- Which politicians to prioritize — top 10 by historical return? Committee-based? → Personas/Story Map
- Exact trailing stop percentage — fixed 15%? ATR-based? Both? → MVP Scope doc
- Quiver API tier — free (delayed) vs. paid ($25/mo, real-time)? → Depends on signal freshness analysis
- Is there any signal source whose edge this operator can demonstrate within a lifetime? → **SCREENED 2026-09-03, `docs/NEXT_THESIS_SCREEN.md`:** one of six (insider purchases), undecayed only; pre-registered in `docs/INSIDER_PREDECLARATION.md` and **abandoned at its power gate the same day** (`docs/INSIDER_STUDY.md`, n = 5,269 vs 6,821, no return computed); the paper-faithful re-specification (`docs/INSIDER_STUDY_2.md`) cleared the gate and **failed the returns test** (−0.170%/signal, lower bound −1.115%; `stop`). **Answer: no — not among the six candidates, not at retail scale, not within a lifetime.** The deciding variable is arrival rate, not effect size.
- How to handle the 45-day disclosure delay — is it still exploitable? → **ANSWERED 2026-08-03, `docs/SIGNAL_STUDY.md` §3.3/§3.4: no.** Powered null at 5 days (121 filing events, MDE 0.98%/signal, excludes edges above ~0.64%/signal); disclosure-lag vs 21-day excess correlation ≈ 0 (pearson +0.027, rank +0.052) — and entering on `transaction_date`, which is impossible, also yields nothing.

## 13. The mental waiver (for the record)

1. Starting capital is money I can afford to lose
2. No revenge deposits, ever
3. No scaling until 90 days of break-even or positive P&L
4. Phase gates are hard gates — no "just this once"
5. Auto-halt at 20% portfolio drawdown
6. Learning is the primary return; P&L is the secondary return

---

*This is a living document. Expect v2, v3, v4 as we learn.*
