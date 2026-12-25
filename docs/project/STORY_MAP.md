# Story Map — CapTrader

**Project:** CapTrader
**Document:** Story Map v1
**Status:** Draft v1 — for review
**Last updated:** April 11, 2026

---

## How to read this doc

The story map is organized as a **journey backbone** — the sequence of activities the operator goes through across CapTrader's lifecycle. Under each backbone activity, individual user stories are listed with:

- **Story ID** (for cross-referencing)
- **The story itself** in `As [operator], I want [X] so that [Y]` format
- **Acceptance criteria** — what "done" actually means
- **MVP status:** ✅ MVP (must ship in Phase 1 or 2) / 🟡 Post-MVP (Phase 3+) / ❌ Cut

The **MVP cutline** is sharp on purpose. Scope discipline is the project's biggest enemy after the failure modes documented in PERSONAS.md.

---

## Journey backbone

```
SETUP → CONGRESS DATA → TECHNICAL VALIDATION → CLAUDE DECISION → RISK CHECK → EXECUTION → DAILY OPERATION → TRADE EVENTS → RISK EVENTS → WEEKLY REVIEW → PHASE TRANSITIONS → DELIBERATE CHANGES
```

---

## 1. SETUP (one-time, project day zero)

### S1.1 — Install and bootstrap the service ✅ MVP
**As the operator, I want to clone the repo and run a single setup command so that CapTrader is installed and ready to configure without manual dependency hunting.**

Acceptance criteria:
- A `setup.sh` (or `make install`) command creates a Python virtual environment, installs all dependencies from `requirements.txt`, creates the SQLite database schema, and generates the `.env` template
- Setup completes in under 10 minutes on the Omen
- A `make doctor` command verifies: Python version, all packages installed, Alpaca API reachable, Quiver API reachable, Claude API reachable, SQLite writable

### S1.2 — Configure API keys ✅ MVP
**As the operator, I want a clear, documented way to add my Alpaca, Claude, and Quiver API keys so that the system can trade, think, and fetch data without exposing secrets.**

Acceptance criteria:
- All secrets live in `.env` (gitignored), never in code or config
- `.env.example` documents every required variable with comments
- On startup, the service validates all required keys are present and tests connectivity
- Exits cleanly with a specific error message if any key is missing or invalid
- Alpaca keys default to paper trading endpoint unless `ALPACA_PAPER=false` is explicitly set

### S1.3 — Initialize the prompt versioning system ✅ MVP
**As the operator, I want all Claude prompt templates to live as versioned files so that I can track exactly which prompts produced which decisions.**

Acceptance criteria:
- `prompts/` directory contains `claude_decision.v1.md` and `claude_weekly_reflection.v1.md`
- Active version set in `config.yaml`
- Every decision logged to SQLite includes the prompt version used
- Service refuses to start if configured version files don't exist

### S1.4 — Load and validate configuration ✅ MVP
**As the operator, I want a single `config.yaml` with all strategy parameters so that I can understand and modify the entire strategy from one file.**

Acceptance criteria:
- Config file covers: schedule, congress filters, technical filters, risk parameters, Claude settings, execution settings
- Pydantic model validates all values on startup (types, ranges, required fields)
- Invalid config produces a clear, specific error — not a stack trace
- Default values are sane and documented in-line

---

## 2. CONGRESS DATA PIPELINE (the signal source)

### S2.1 — Fetch latest congressional trade disclosures ✅ MVP
**As the operator, I want the bot to pull fresh congressional trade disclosures daily so that I have the newest signals before market open.**

Acceptance criteria:
- Quiver Quantitative API queried at first scheduled scan time (default 8:00 AM ET)
- Returns structured data: politician name, party, state, ticker, transaction type, amount range, transaction date, disclosure date
- Raw data stored to SQLite `signals` table before any filtering
- API errors handled gracefully: log, alert to console, skip this cycle's signals (never crash)

### S2.2 — Filter signals by size and recency ✅ MVP
**As the operator, I want only large, recent purchases to pass through so that I focus on high-conviction moves, not routine portfolio shuffling.**

Acceptance criteria:
- Purchases only (sales ignored for MVP)
- Minimum amount: configurable, default $1,000 (lowered from $15,000 per CH-006 on 2026-05-11)
- Maximum disclosure age: configurable, default 7 days from disclosure date
- Signals older than the threshold are logged as "stale, skipped" and not processed further

### S2.3 — Detect convergence signals ✅ MVP
**As the operator, I want the bot to flag when multiple politicians buy the same stock so that I can identify higher-conviction signals.**

Acceptance criteria:
- After filtering, group remaining signals by ticker
- Count distinct politicians who bought each ticker within the lookback window
- Convergence count attached to each signal and passed to Claude
- Convergence of 2+ politicians buying the same stock elevated in Claude's prompt context
- After labeling and gating, the screener collapses converging signals to one canonical row per ticker per cycle (CH-015 2026-05-19: tiebreaker = highest amount, then most recent disclosure_date; convergence_count preserved). Prevents Claude/risk-sizing from firing once per signal in a cluster.

### S2.4 — Track politician historical performance ✅ MVP
**As the operator, I want the bot to maintain a simple win/loss record for each politician so that Claude can weight signals by track record.**

Acceptance criteria:
- `politicians` table in SQLite: name, party, state, total trades tracked, trades that were profitable after 30 days, win rate
- Updated whenever a CapTrader position closes: if the position originated from politician X's signal, update their record
- Win rate included in Claude's prompt for each signal
- New politicians start with no track record (neutral weight)
- Win rate is BOTH prompt context AND a deterministic screener gate (`apply_politician_quality_gate`, CH-022 2026-06-26): politicians with sample ≥ `politician_min_sample_purchases` whose `win_rate` falls below `politician_min_win_rate` are dropped at the screener; politicians below the sample threshold pass via neutral-prior admit. Backfill via `scripts/backfill_politician_win_rate.py` populates initial values from existing Quiver disclosure history.

### S2.5 — Filter by politician committee membership 🟡 Post-MVP
**As the operator, I want the bot to cross-reference a politician's committee assignments with the stock's sector so that I can spot potentially informed trades.**

*Cut from MVP because: committee data requires a separate data source and mapping logic. Add in Phase 3 when the base system is proven.*

---

## 3. TECHNICAL VALIDATION (the discipline layer)

### S3.1 — Fetch historical price data for signal candidates ✅ MVP
**As the operator, I want the bot to pull recent price history for every signal that passes congress filtering so that technical indicators can be calculated.**

Acceptance criteria:
- Alpaca Market Data API used to fetch daily bars (last 200 trading days minimum)
- Data stored in memory (not persisted — fetched fresh each scan)
- API errors for individual tickers logged and that signal skipped (don't fail the whole batch)

### S3.2 — Calculate and check trend indicators ✅ MVP
**As the operator, I want the bot to verify the stock is in an uptrend so that I don't buy into a downtrend just because a politician did.**

Acceptance criteria:
- 50-day Simple Moving Average calculated — price must be above it (trend filter)
- 10-day SMA and 30-day SMA calculated — 10 must be above 30 (momentum filter)
- Both conditions must pass; if either fails, signal is logged as "trend_rejected" and skipped

### S3.3 — Calculate and check RSI ✅ MVP
**As the operator, I want the bot to check RSI so that I avoid overbought or deeply oversold entries.**

Acceptance criteria:
- RSI (14-period) calculated
- Must be between configurable bounds (default: 35–65)
- Outside bounds → signal logged as "rsi_rejected" and skipped

### S3.4 — Calculate and check volume ✅ MVP
**As the operator, I want the bot to confirm that recent volume supports the move so that I don't buy into thin, unreliable price action.**

Acceptance criteria:
- Current day volume compared to 20-day average volume
- Must be at or above a configurable ratio (default: 0.7x — lowered from 1.0 per CH-018 2026-06-01). **No research anchor exists:** the previously cited "RISK_RESEARCH.md §3.2" is titled *"Our trailing stops are loose, not tight"* and concerns ATR and percentage stops; there is no volume row in the §2 envelope table and the figure "1.5x" appears nowhere in that document. Citation corrected 2026-08-13. **This dial is an explicit documented deviation from the research envelope, not a value derived from it.**
- Below threshold → signal logged as "volume_rejected" and skipped

### S3.5 — Calculate ATR for position sizing and stops ✅ MVP
**As the operator, I want ATR calculated so that the risk engine can size positions and set stops relative to actual volatility.**

Acceptance criteria:
- ATR (14-period) calculated and attached to the signal data
- Passed to both the risk engine and Claude for context
- If ATR-based stops are enabled in config, used instead of percentage-based stops

### S3.6 — Check for upcoming earnings ✅ MVP
**As the operator, I want the bot to skip stocks with earnings within 5 trading days so that I avoid binary event risk.**

Acceptance criteria:
- Earnings date fetched (Alpaca or free financial API)
- If earnings are within a configurable window (default: 5 **calendar** days), signal logged as "earnings_rejected" and skipped
- If earnings data is **unavailable, the signal is rejected — the filter fails closed** (Critical Rule 5). *Amended 2026-08-13. The original criterion said "log a warning but allow the signal through (Claude can assess)". CH-009 (2026-05) shipped fail-closed behaviour and this line was never updated, so a binding document contradicted shipped code for about three months. The code is correct; the document was wrong.*
- **Unit note:** `data/market.py` computes the window in **calendar** days and always has, while this criterion and `config.yaml` both said "trading days" — so the shipped blackout is ~3 trading days against a specified 5, i.e. narrower than this document. Corrected here to describe what ships. Changing the *value* is a separate CH.

### S3.7 — Generate a technical filter summary ✅ MVP
**As the operator, I want each signal's filter results logged clearly so that I can see exactly why a signal was accepted or rejected.**

Acceptance criteria:
- For every signal, a structured summary is generated: ticker, each filter (pass/fail), values at time of check
- Summary stored to SQLite
- Passed signals' summaries included in Claude's prompt

---

## 4. CLAUDE DECISION ENGINE (the brain)

### S4.1 — Build structured prompt for Claude ✅ MVP
**As the operator, I want each Claude call to include the full context — congress signal, technical data, recent news, and historical performance — so that Claude makes an informed decision.**

Acceptance criteria:
- Prompt template loaded from versioned file (`prompts/claude_decision.v1.md`)
- Template populated with: politician details, convergence info, win rate, all technical indicator values, recent news summary (from web search), and any relevant past trade history from SQLite
- Prompt is deterministic given the same inputs (no randomness)
- Full prompt text logged to SQLite `claude_logs` table

### S4.2 — Parse Claude's structured response ✅ MVP
**As the operator, I want Claude to return a structured JSON decision so that the bot can act on it programmatically.**

Acceptance criteria:
- Claude responds with: `action` (BUY/SKIP/WATCH), `confidence` (0.0–1.0), `reasoning` (string), `risk_notes` (string), `suggested_stop_pct` (15–20)
- Response parsed via Pydantic model — if parsing fails, log the raw response, skip this signal, alert to console
- Full response stored to SQLite `claude_logs` table
- Only BUY with confidence ≥ threshold (configurable, default 0.6, lowered from 0.7 per CH-010 on 2026-05-18) proceeds to risk check

### S4.3 — Handle Claude API errors gracefully ✅ MVP
**As the operator, I want the bot to never trade without Claude's judgment so that I'm never exposed to unvalidated signals.**

Acceptance criteria:
- If Claude API is unreachable: retry up to 3 times with exponential backoff
- If all retries fail: skip this signal entirely, log the failure, alert to console
- Never fall back to a "trade without AI" mode — Claude is mandatory
- API timeout configurable (default: 30 seconds)

### S4.4 — Include past trade context in Claude's prompt ✅ MVP
**As the operator, I want Claude to see what happened last time it evaluated similar signals so that it learns from its own history (Reflection Layer 1).**

Acceptance criteria:
- Before building the prompt, query SQLite for past trades involving: same ticker, same politician, or same sector
- Include up to 3 most relevant past results with their outcomes
- Claude receives this as a "Historical Context" section in the prompt
- If no prior history exists, section is omitted (not filled with placeholder text)

---

## 5. RISK CHECK (the gatekeeper — deterministic Python, never AI)

### S5.1 — Calculate position size using the 2% rule ✅ MVP
**As the operator, I want every position sized so that I never risk more than 2% of my account on a single trade.**

Acceptance criteria:
- Formula: `shares = (account_equity * max_risk_pct) / (entry_price - stop_price)`
- Stop price derived from Claude's `suggested_stop_pct` or config default
- Result rounded down to whole shares
- If calculated position is 0 shares (stock too expensive for account size), signal logged as "size_rejected" and skipped
- Same-cycle convergent signals on one ticker do not produce two sized positions (CH-015 2026-05-19: enforced upstream in the screener via `collapse_per_ticker`; protects against the 2× sizing path exposed on Day 6 by the MRVL Donalds+Salazar pair).

### S5.2 — Enforce max open positions ✅ MVP
**As the operator, I want the bot to reject new trades if I already have too many open positions so that my portfolio doesn't become unmanageable.**

Acceptance criteria:
- Configurable limit (default: 5)
- Before executing, bot checks current open positions via Alpaca API
- If at limit, signal logged as "positions_full" and skipped — even if Claude said BUY

### S5.3 — Enforce portfolio heat limit ✅ MVP
**As the operator, I want total portfolio risk capped so that a correlated crash doesn't wipe me out.**

Acceptance criteria:
- Portfolio heat = sum of (risk per trade) for all open positions
- Must stay below configurable threshold (default: 10% of equity)
- If new trade would push heat above limit, signal logged as "heat_rejected" and skipped

### S5.4 — Enforce max single position size ✅ MVP
**As the operator, I want no single position to exceed 20% of my portfolio so that I'm never over-concentrated.**

Acceptance criteria:
- Position value (shares × entry price) must be ≤ configurable percentage of equity (default: 20%)
- If exceeded, reduce share count to fit within limit

### S5.5 — Enforce max trades per week ✅ MVP
**As the operator, I want a weekly trade limit so that the bot doesn't overtrade during high-signal weeks.**

Acceptance criteria:
- Configurable limit (default: 3 new trades per calendar week)
- Tracks trades opened since Monday 00:00 ET
- If at limit, remaining signals skipped for the week regardless of quality
- This is a defense against F3 (Volume Trap) from PERSONAS.md

### S5.6 — No VIP bypass ✅ MVP
**As the operator, I want the risk engine to treat every signal identically with no override mechanism so that I can't bypass discipline on "sure thing" trades.**

Acceptance criteria:
- No flag, parameter, environment variable, or command exists to skip risk checks
- This is a defense against F2 (Insider Halo Effect) from PERSONAS.md
- If such a mechanism is ever proposed during development, reference PERSONAS.md D3 and refuse

---

## 6. EXECUTION (placing orders via Alpaca)

### S6.1 — Place market buy order ✅ MVP
**As the operator, I want the bot to execute a market buy through Alpaca when a signal passes all checks so that I capture the position.**

Acceptance criteria:
- Uses `alpaca-py` `MarketOrderRequest` with `time_in_force='day'`
- Waits for fill confirmation before proceeding
- If fill fails or is rejected, log the error, alert to console, do not retry automatically
- Paper mode (default) uses Alpaca's paper trading endpoint
- Scans only fire inside regular session [09:30, 16:00) ET (CH-014 2026-05-19: default scan_times moved 08:00 → 09:35 after MRVL Day-6 fill-timeouts traced to pre-market queue + 60s `_FILL_POLL_TIMEOUT`).

### S6.2 — Place trailing stop sell order immediately after fill ✅ MVP
**As the operator, I want a trailing stop sell placed as soon as my buy fills so that I have downside protection from the first second.**

Acceptance criteria:
- Uses `alpaca-py` `TrailingStopOrderRequest` with `time_in_force='gtc'` and `trail_percent` from config or Claude's suggestion
- Placed within 5 seconds of buy fill confirmation
- Trailing stop order ID stored in SQLite linked to the trade record
- If trailing stop placement fails, log the error, alert prominently to console (this is a critical failure — operator must manually set stop)

### S6.3 — Track open positions ✅ MVP
**As the operator, I want the bot to maintain an accurate record of all open positions so that risk calculations are always correct.**

Acceptance criteria:
- On startup: sync open positions from Alpaca API to SQLite
- After each trade event: update SQLite immediately
- Daily: reconcile SQLite with Alpaca's position list, log any discrepancies
- Positions table: ticker, shares, entry price, entry date, trailing stop order ID, current stop price, unrealized P&L

### S6.4 — Detect when trailing stop triggers ✅ MVP
**As the operator, I want the bot to detect when a trailing stop fires so that it can log the exit and update records.**

Acceptance criteria:
- Each scan cycle: check status of all open trailing stop orders via Alpaca API
- If a stop has been filled: update trade record with close price, close date, realized P&L
- If a stop is **not** filled and **not** in a protecting status (expired,
  canceled, rejected, replaced, suspended, stopped, done-for-day): report it to
  the operator with what the broker said. No automatic repair (CH-050)
- If a stop is still working but within `STOP_EXPIRY_WARNING_DAYS` of the
  `expires_at` the broker set at submission — or already past it, or carrying
  no stated lifetime at all — report that too. A GTC order expires at Alpaca at
  about day 90 (CH-050)
- Trigger Reflection Layer 2 (post-trade reflection)
- Log the exit to console with full trade summary

### S6.5 — Support live trading with explicit flag ✅ MVP
**As the operator, I want live trading to require an explicit flag so that I never accidentally trade real money.**

Acceptance criteria:
- Default mode: paper trading (Alpaca paper endpoint)
- Live mode requires: `ALPACA_PAPER=false` in `.env` AND a one-time confirmation prompt on first startup in live mode
- *Amended 2026-10-28 (CH-051):* live also requires the `--live` flag (Critical Rule 4), and **either opt-in alone refuses to start** — it is never resolved to paper or to live
- Service logs the mode prominently at startup
- Mode switch logged to SQLite

---

## 7. DAILY OPERATION (the steady-state heartbeat)

### S7.1 — Run the pipeline on a schedule ✅ MVP
**As the operator, I want CapTrader to run its full pipeline at configured times so that it works while I'm doing other things.**

Acceptance criteria:
- APScheduler runs the pipeline at configurable times (default: 8:00 AM and 1:00 PM ET)
- Each run fully completes before the next can start
- Each run logged with a unique cycle ID, start time, end time, signals processed, trades executed
- If a run fails mid-pipeline, log the failure, alert to console, next run proceeds normally
- Only runs on market days (skip weekends and US market holidays)

### S7.2 — Print daily summary to console ✅ MVP
**As the operator, I want a clear daily summary printed to the terminal so that one glance tells me everything I need to know.**

Acceptance criteria:
- Printed after the last scan of each trading day
- Contains: portfolio value, daily P&L, open positions with unrealized P&L, signals processed today, trades executed today, signals rejected (with reasons), risk engine status
- Formatted with `rich` library: color-coded, clean tables, clear sections
- Also written to `logs/daily_summary.log`

### S7.3 — Structured logging to file ✅ MVP
**As the operator, I want all activity logged to rotating files so that I can debug issues and review history.**

Acceptance criteria:
- Log file: `logs/captrader.log`
- Rotation: max 10MB per file, keep 5 files
- Log levels: DEBUG for development, INFO for production (configurable)
- Every pipeline step logs: what it did, what it received, what it decided, why

### S7.4 — Auto-pause on operator silence 🟡 Post-MVP
**As CapTrader, I want to detect if the operator hasn't engaged in 5+ trading days and auto-pause so that I'm never running unattended for long periods.**

Acceptance criteria:
- "Engagement" = running the status command, reviewing logs (touch a marker file), or any CLI interaction
- After 5 trading days of silence: auto-pause + prominent console alert on next run
- Resume requires running a `resume` command

*Cut from MVP because: engagement detection requires defining and implementing a marker system. Defer to v2.*

---

## 8. TRADE EVENTS (things that happen when CapTrader acts)

### S8.1 — Log every trade with full context ✅ MVP
**As the operator, I want every trade logged with its complete decision chain so that I can audit any trade from signal to execution.**

Acceptance criteria:
- `trades` table contains: signal_id (FK), ticker, side, quantity, entry/fill price, trailing stop %, stop price, status, Alpaca order ID, Claude action, Claude confidence, Claude reasoning, prompt version, opened_at, closed_at, close_price, realized P&L
- Every field populated — no NULLs for required fields
- Trade record created on buy fill, updated on position close

### S8.2 — Post-trade reflection (Reflection Layer 2) ✅ MVP
**As the operator, I want an automatic reflection generated when a position closes so that the system's memory accumulates real lessons.**

Acceptance criteria:
- Triggered immediately when a trailing stop fires or position is closed
- Generates: original congress signal summary, Claude's thesis at entry, actual price action, P&L, time held, one-paragraph post-mortem
- Post-mortem generated by a lightweight Claude call (Haiku if cost-sensitive, or template-based for MVP)
- Stored to `reflections` table in SQLite with trade ID reference

### S8.3 — Console alert on trade execution ✅ MVP
**As the operator, I want a prominent console message every time a trade executes so that I never miss an action.**

Acceptance criteria:
- BUY: green banner with ticker, shares, price, stop level, Claude confidence, one-line reasoning
- STOP TRIGGERED: yellow banner with ticker, entry price, exit price, P&L, time held
- ERROR: red banner with full error context

---

## 9. RISK EVENTS (the guard rails firing)

### S9.1 — Drawdown alert ✅ MVP
**As the operator, I want a clear alert when portfolio drawdown exceeds warning thresholds so that I know I'm approaching limits.**

Acceptance criteria:
- Warning at 10% drawdown from equity high-water mark (console alert, yellow)
- Critical at 15% drawdown (console alert, red)
- Auto-halt at 20% drawdown: no new trades, existing positions and stops remain active
- Auto-halt persists until manually cleared

### S9.2 — Tinker Lockout enforcement ✅ MVP
**As the operator, I want the Tinker Lockout to prevent strategy changes during drawdowns so that my worst impulses can't hurt me.**

Acceptance criteria:
- When equity is below 14-trading-day rolling high, service logs a warning if `config.yaml` strategy parameters have changed
- Changed parameters are ignored — service uses the last "clean" values from before the drawdown
- Override: `I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md` file with >100 characters
- All lockout events and overrides logged to SQLite

### S9.3 — Risk engine rejection logging ✅ MVP
**As the operator, I want every risk engine rejection logged clearly so that I can see how often the guard rails fire and why.**

Acceptance criteria:
- Every rejection includes: signal details, which rule was violated, current values vs. limits
- Aggregated in daily summary: "Risk engine blocked N trades today (2 portfolio heat, 1 max positions)"
- Helps the operator understand if limits are too tight or too loose over time

---

## 10. WEEKLY REVIEW (the learning loop)

### S10.1 — Weekly meta-reflection from Claude (Reflection Layer 3) ✅ MVP (Phase 2)
**As the operator, I want a weekly pattern-recognition report from Claude so that I see emerging themes I'd miss in daily noise.**

Acceptance criteria:
- Runs Sunday evening (or after last trading day of the week)
- Pulls last 5 trading days of: trade outcomes, Claude decision logs, risk rejections, post-trade reflections
- Sends to Claude Opus 4.7 with structured pattern-extraction prompt
- Returns: 3 patterns detected, 3 strengths observed, 1 area for operator attention (NOT a prompt-change suggestion)
- Written to `reflections` table with type "weekly"
- Displayed in Monday's daily summary
- Cost capped at $2/week; aborts if exceeded

### S10.2 — Performance comparison vs. SPY 🟡 Post-MVP
**As the operator, I want weekly and monthly performance compared to SPY buy-and-hold so that I know if CapTrader is adding value.**

*Cut from MVP: requires benchmark tracking infrastructure. Add in Phase 3.*

---

## 11. PHASE TRANSITIONS

### S11.1 — Switch from paper to live mode ✅ MVP
**As the operator, I want a deliberate, friction-laden process to flip from paper to live trading so that the transition is never accidental.**

Acceptance criteria:
- Live mode requires: `ALPACA_PAPER=false` in `.env` + service restart
- *Amended 2026-10-28 (CH-051):* and `--live` on the unit's `ExecStart` — `ALPACA_PAPER=false` with the unit unchanged now refuses to start (`docs/LIVE_GO_LIVE_RUNBOOK.md` Step 4)
- On first live startup: confirmation prompt in terminal ("You are about to trade real money. Type CONFIRM to proceed.")
- Service refuses to enter live mode unless: drawdown limits configured, max position size configured, Tinker Lockout 14-day window enabled
- Transition logged to SQLite with timestamp

### S11.2 — 14-trading-day silence period for Phase 2 ✅ MVP
**As the operator, I want the Tinker Lockout force-active for the first 14 trading days of live trading so that I build the discipline of observing without intervening.**

Acceptance criteria:
- Service tracks "first live trade" timestamp
- For 14 trading days from that timestamp, lockout is active regardless of P&L
- Lockout status included in every daily summary during this window
- Override file still works but logged prominently

### S11.3 — Capital scaling procedure 🟡 Post-MVP
**As the operator, I want a documented procedure for increasing capital so that scaling is intentional, not impulsive.**

*Cut from MVP: document in RUNBOOK.md for Phase 3.*

---

## 12. DELIBERATE CHANGES

### S12.1 — Propose a prompt change via hypothesis log ✅ MVP
**As the operator, I want a structured workflow for proposing prompt changes so that every change is tied to a falsifiable hypothesis.**

Acceptance criteria:
- `CHANGE_HYPOTHESIS.md` template in repo with fields: date, what's changing, why, falsification criterion, minimum observation window (default: 14 trading days)
- New prompt versions as new files (e.g., `claude_decision.v2.md`)
- Activation requires: completed hypothesis entry + version bump in config + service restart
- Version change logged to SQLite with hypothesis entry

### S12.2 — Review and retire old hypotheses ✅ MVP
**As the operator, I want to mark past hypotheses as confirmed or rejected so that the change log becomes a learning resource.**

Acceptance criteria:
- Each hypothesis entry has a `status` field: open, confirmed, rejected
- After the observation window expires, operator updates status with a one-paragraph verdict
- This is a manual process — the bot doesn't auto-evaluate hypotheses

---

## 13. SIGNAL MEASUREMENT (the instrument, not the trader)

### S13.1 — Read-only signal-measurement instrument ✅ ADMITTED 2026-08-13
**As the operator, I want to measure whether a signal predicts forward returns without risking capital, so that the founding question in VISION §2 can be answered in days rather than decades.**

Admitted by the CH-031 T3 strategy review, which found the Phase ladder contains **no gate that asks whether the signal predicts anything** — every Phase-1 criterion is a liveness criterion. That, not the backtesting line, was the root of the circularity.

Acceptance criteria:
- Lives under `research/`. **Imports the bot; is never imported by it.** Tests assert no module under `core/`, `strategy/`, `ai/`, `execution/`, `data/`, `monitoring/` imports it, and that it never imports `core.pipeline` or `execution.*`.
- Opens the database **read-only** (`mode=ro`). Contains no write API.
- Every result carries **event-clustered standard errors**, with t-statistics **suppressed below 20 clusters** — the estimator degenerates below that, and a 3-cluster bucket once produced a meaningless t=75.95 (`docs/SIGNAL_STUDY.md` §2.1).
- Every result reports **minimum detectable effect alongside the point estimate**. A null without an MDE is not a finding; "no effect found" and "no effect findable" are different claims.
- Bars fetched with **explicit adjustment**: `Adjustment.SPLIT` for indicators (what a contemporaneous trader also saw), `Adjustment.ALL` for return measurement.
- **Point-in-time universe including delisted symbols** — excluding them silently conditions the sample on having survived.
- Features computed on `df.loc[:as_of]`, with the slice **enforced at the panel layer**, not at call sites.
- Entry measured from the **next session's open**, never the `as_of` close.
- **No parameter sweeps.** Threshold counterfactuals are pre-registered in the CH that will consume them — formalising CH-031's *"you can measure 0.7 without shipping 0.7"*.
- Output is a dated evidence file under `docs/`. It may be **cited by** a CH; it may never **be** one.

Explicitly out of scope: simulated fills, portfolio replay, walk-forward optimisation. Those remain cut.

---

## 14. TREND PROGRAM — ⛔ NOT BUILT. DROPPED 2026-10-17.

> **S14.1–S14.6 are not a backlog.** VISION Amendment A2 is marked **not
> implemented**; CH-038 and CH-038b are closed `superseded` under the §21
> stopping rule (`docs/CHANGE_HYPOTHESIS.md` §24). No S14 code was ever
> written. These stories are retained as the record of a specification that was
> reviewed three times and dropped, which is the opposite of a "do not build"
> entry arrived at cheaply. Per Critical Rule 6 the Story Map is the spec — and
> this section now specifies nothing.

### (original section, retained as record — VISION Amendment A2, 2026-09-04)

Admitted on the operator's decision recorded in `docs/TREND_PROGRAM_AMENDMENT.md`. An **adopt-not-test** program: no outperformance claim, operational gates only. **CH-036 (the §8 strategy review) authorized the implementation and the paper phase on 2026-09-06. The operator chose D-B option (i), then reversed to option (ii) on 2026-09-11** — the program carries a wide server-side stop and no guard is modified. CH-037, which implemented (i), is **superseded unbuilt**; its panel findings on bars, the sell path, idempotency and measurement contamination carry into the replacement CH. These stories may now be built **on a branch, under the S14 implementation CH, with all-five sign-off and CH-036's twenty conditions satisfied** — not on master, and no marker or `programs:` section in the live tree ahead of that CH's merge. **Live is not authorized and requires a second strategy review.**

### S14.1 — Monthly trend signal
**As the operator, I want the 10-month SMA state of SPY computed once a month from the bot's own bars, so that the decision is reproducible from logged inputs.**

Acceptance criteria:
- Month-end closes derived from SPY daily bars with `Adjustment.SPLIT`, `DataFeed.SIP` and an explicit end offset of **now − 20 minutes** (the account holds SIP for history but not the most recent ~15 minutes — CH-037 §SIP; `end=now` returns no data and the decision would silently not run). Lookback ≥ 400 calendar days, fetched by a **new trend-only function**; `data/market.py::fetch_historical_bars` is not modified, being the congressional technical path's only bar source. Dividends are **not** adjusted: `Adjustment.ALL` rewrites historical closes at every distribution, and a rule whose falsification test is a hand recomputation cannot stand on a series that mutates behind it.
- The **incomplete current month and any bar dated on or after the ET evaluation date are excluded** before grouping; ≥ 12 complete month-ends must be present, the newest being the last session of the immediately preceding calendar month, or the evaluation aborts rather than degrading (CH-030's in-progress-bar pathology, third occurrence).
- SMA10 over the ten most recent completed months; state **IN** if the latest month-end close is strictly above SMA10, else **OUT** (ties → OUT).
- ~~Evaluated only on the first pipeline cycle of a new calendar month.~~ **Corrected by CH-036 condition 12:** the month key is consulted at **every** scan, not only the first of the day — APScheduler is in-memory, so a sleeping machine skips the job outright and a first-cycle-only rule would lose the month. A month that rolls over entirely un-evaluated is **skipped, never backfilled**.
- State persisted in a `trend_decisions` table with the ten closes, the mean, the price and the timestamp.
- A unit test reproduces a hand-computed fixture to the cent.

### S14.2 — Allocation and orders
**As the operator, I want the program's position to follow the state with at most one order per side per month, so that the rule is executed exactly and never twice.**

Acceptance criteria:
- OUT→IN: market buy `floor(allocation_usd / price)` shares. IN→OUT: market sell the entire program position. No transition: no order, no top-up, no trim.
- The position carries a **server-side trailing stop of 25–30%** (D-B **reversed** 2026-09-11 to CH-036 option (ii)) placed at entry through the existing `execution/broker.py::place_trailing_stop` path, so the program is stop-covered like any other position and **no guard is modified**. The stop is a **backstop, not the primary exit** — the monthly signal still exits.
- ~~orders placed through `execution/broker.py`'s existing market-order path~~ — **that path is buy-only**; `place_market_sell` is new work under the implementation CH, all-five reviewed, selling the program's own recorded quantity and never `close_position`.
- Program trades are tagged so they do not contaminate **measurement**: `count_completed_cycles` (the CH-032 condition 3 count), the weekly trade cap, portfolio heat, and the Layer-3 weekly reflection. This is caller-side scoping of counters, not an exemption inside a safety detector.
- ~~A restart on a decision day, after the order and before the state write, produces no second order.~~ **Corrected by CH-036 condition 11, which inverts the ordering:** the decision row is written **before** submission, so that state is unreachable. Two drills are required — a kill between the claim and the submit (expect zero orders, one submitted next cycle) and a kill between the submit and the fill write (expect exactly one order, adopted on restart, no second).
- ~~**No trailing stop** (amendment D-B).~~ **Reversed 2026-09-11.** The program carries a 25–30% trailing stop — a documented deviation from `RISK_RESEARCH.md` §3.2's 15–20% **width**, but compliant with §4's stop-on-execution prohibition, which the stop-less design breached. §3.2 already records 15–20% as loose for swing and closer to trend-follow territory, which is what this program is.
- ~~the account-wide drawdown halt applies unchanged~~ — that clause was FALSE for a stop-less position and all five CH-036 lenses found it so. **With a stop it is true again**, because the broker holds the exit whether or not the pipeline runs. The evaluation and the IN→OUT sell should still sit outside the entry gates (a governed pause should not suspend the rule), but the consequence of getting that wrong is now a missed monthly rebalance, not an unstoppable naked position.

### S14.3 — Program switches
**As the operator, I want each program to have its own switch, so that enabling one cannot enable the other.**

Acceptance criteria:
- `programs.congress.enabled` and `programs.trend.enabled` in `config.yaml`, strict Pydantic, both defaulting to `false`.
- The congressional entry path is skipped before Step 5 when its switch is off, regardless of `execution.enabled`; a bite test neuters the guard and confirms the test goes red.
- `validate_execution_authorization(program)` (CH-033, scoped per program under CH-036 condition 6) — `program` is a **required positional** so no call site silently inherits global behaviour, and `.execution_authorized` must carry a `program: <name> — CH-NNN` line for the program being gated. A marker naming only the trend CHs authorizes **trend only**.
- **The count of independent controls between the working tree and a congressional order is no fewer than after this CH than before it** (three: `execution.enabled`, the marker's congress attestation line, `programs.congress.enabled`), stated in the CH and proven by a bite test that neuters the per-program scoping and goes red.

### S14.4 — Traceability and alerts
Acceptance criteria:
- Every monthly evaluation writes a row even when the action is none; the row links to any order and fill ids.
- A Telegram message on every decision day stating state, action and inputs.

### S14.5 — Tests
Acceptance criteria: rule math, state machine, idempotency, the congress hard-off, the config model; smoke test of the live service before commit.

### S14.6 — Operational gates
Acceptance criteria: the amendment's §7 gates, implemented in `strategy/phase_gate.py` where checkable (decision count, error count, first-live-trade timestamp); the rest recorded in the CH ledger by hand.

---

## ❌ Explicitly cut from MVP (do not build)

| Feature | Why cut |
|---|---|
| Web dashboard | ~~Console + logs are sufficient~~ — **RATIFIED 2026-08-13 (shipped CH-020/021).** The Phase 1-extended retrospective §5 records that it lowered the cost of staying on paper. Recorded rather than left as a standing false entry. |
| Trade-simulation engine (order fills, slippage modelling, portfolio-state replay, walk-forward optimisation) | **STILL CUT.** Simulated fills invite parameter-fitting; this is the F1 surface with a CSV attached. Permitted only after a signal clears a pre-registered bar. |
| Signal-measurement instrument (read-only) | **ADMITTED 2026-08-13 as S13.1.** The original cut said *"paper trading is the substitute"*. It is not: about three months of paper produced **n=5** completed cycles against a documented floor of 30, while one research pass produced **n=121 powered filing events** at zero capital risk. The cut's stated rationale is empirically false, and it forbade the only instrument capable of answering the question in VISION §2. |
| Email/Discord notifications | ~~Console output is sufficient~~ — **RATIFIED 2026-08-13 (Telegram, shipped CH-025).** Console output is pull-only, which is what let the IBP incident run 18 days unnoticed. `TELEGRAM_CHAT_ID` is set and delivery was verified end-to-end 2026-08-01. |
| Politician ranking algorithm | Simple win/loss tracking is sufficient; ML-based ranking is Phase 3+ |
| Committee-based filtering | Requires separate data source; defer to Phase 3 |
| Multi-model Claude routing (Haiku → Sonnet) | Single model is simpler; optimize cost later |
| Options / leverage / shorting | Long-only cash account protects the capital floor |
| Crypto trading | Out of scope |
| Mobile app | SSH into the Omen if you need remote access |
| Auto-start on boot | Nice-to-have; `systemd` or Task Scheduler in Phase 3 |
| Limit orders | Market orders are simpler and sufficient for swing trading |
| Multi-broker support | Alpaca only; keeps execution simple |
| Automatic prompt optimization | Hypothesis-driven changes only — the whole point is manual, scientific tinkering |
| Social sentiment analysis | Congress data is the signal source; Reddit/Twitter sentiment is a different project |

---

## The MVP cutline summary

**Must ship in MVP (Phase 1 + Phase 2):**
S1.1–S1.4 (setup) · S2.1–S2.4 (congress data) · S3.1–S3.7 (technical validation) · S4.1–S4.4 (Claude decision) · S5.1–S5.6 (risk check) · S6.1–S6.5 (execution) · S7.1–S7.3 (daily operation) · S8.1–S8.3 (trade events) · S9.1–S9.3 (risk events) · S10.1 (weekly review) · S11.1–S11.2 (phase transitions) · S12.1–S12.2 (deliberate changes)

**That's 38 stories.** Larger than the earlier project's 24 because the pipeline has more stages (congress data + technical validation + Claude are three separate layers vs. the earlier project's unified agent pipeline). Each story is still small enough to be built in a few hours with Claude Code.

**Post-MVP (Phase 3+):** S2.5, S7.4, S10.2, S11.3 — four stories.

**Trend Program (VISION A2, 2026-09-04):** S14.1–S14.6 — six stories, gated on the amendment's §8 strategy review.

**Cut entirely:** Fourteen features listed above.

---

## Open questions for MVP Scope doc

- Confidence threshold for execution — 0.7 or 0.75?
- Trailing stop percentage — fixed 15%? 20%? ATR-based with 2x multiplier?
- Quiver API tier — free (delayed) vs. paid ($25/mo)?
- How to handle stocks that gap down past the trailing stop (Alpaca fills at market, could be worse than stop level)
- Exact Claude prompt template — finalize in Build Transition doc
- Should Claude have web search enabled in API calls for real-time news context?
- Position sizing — pure 2% rule, or adjusted by Claude's confidence score?

---

*Living document. Stories will be added or refined as Phase 1 reveals what's actually needed.*
