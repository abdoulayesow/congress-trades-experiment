# PROJECT_CONTEXT.md — the narrative CapTrader context

**Why this file exists.** `CLAUDE.md` is re-sent on every turn of every
session. It now carries only prohibitions, gates and pointers; everything that
is *history, measurement or reference* moved here and is read on demand. See
`docs/REVIEW_ECONOMICS.md` §7. **No prohibition lives in this file** — if you
are looking for a rule you must not break, it is in `CLAUDE.md`.

Moved here 2026-10-17 from `CLAUDE.md`, text preserved.

---

## 1. What the project is

Self-hosted, Claude-powered stock trading bot that follows U.S. congressional
trade disclosures, validates them against technical indicators, consults Claude
for structured judgment, and executes swing trades with trailing stops through
Alpaca. Solo builder-operator, personal use, paper-first. Target machine: HP
Omen 35L running Pop!_OS (Linux). Python 3.12–3.13 supported; currently
verified on 3.12.

---

## 2. How the program closed

CH-032 returned `stop` 4/1 on 2026-08-15; the **operator accepted it
2026-09-02**. This is a closure, not a pause: four powered internal nulls
(`SIGNAL_STUDY`, `SELECTOR_STUDY`, `FULL_HISTORY_STUDY`,
`FILER_CONCENTRATION_STUDY`) plus external corroboration filed 2026-09-02
(`docs/EXTERNAL_CORROBORATION.md` — NANC/KRUZ show no risk-adjusted alpha per
_Economics Letters_ 250 (2025); ~32% of congressional portfolios beat the S&P
in 2025; a House-passed bill would bar members from **purchasing** stock at
all).

CH-032's terminal finding, reached independently by all five lenses: **no test
this system can run resolves the question within a human lifetime** (720–985
years on the conditioned population; ~28 years on the raw one). The honest
status is **neither falsified nor intact** — no demonstrated edge, powered
nulls on what could be measured, and a conjunction that is unmeasurable rather
than measured.

---

## 3. Scorecard — `docs/BENCHMARK_COMPARISON.md`, first computed 2026-09-02

**Every figure is paper. No real money was ever deployed.**

> **RECOMPUTED 2026-10-17 from `captrader.db` and live SPY bars.** The figures
> below replace the 2026-09-02 pass, which was stale for a knowable reason:
> **IBP (−1,143.03) closed 09-09 and UBS (−1,514.36) closed 09-24**, both after
> it was written. Their sum, −2,657.39, is exactly the gap between the old
> realized book (+13,247.17) and the real one. Derivation and the per-trade
> table: `docs/BENCHMARK_COMPARISON.md` §0.

| | Account | SPY | Delta |
|---|---|---|---|
| **Full life** (2026-05-19 → 10-17) | **+10.58%** | +4.02% | **+6.56 pp** |
| **Post-MRVL** (2026-06-05 → 10-17, 93 snapshots) | **−5.76%** | +3.51% | **−9.27 pp** |

Previously recorded as full life +14.16% vs +4.54%, and post-MRVL −4.05 to
−6.73 pp. **Both moved the same way: the full-life edge shrank and the
post-MRVL deficit widened.**

`+$17,340.85` of the `+$10,589.78` realized book is MRVL — **over 100% of all
profit**, from **one** event (two legs opened and closed four minutes apart,
n=1 not 2) exited on a **10.28% stop the operator set by hand** against
Claude's 16.0%. **Ex-MRVL: −$6,751.07** across the other five trades, five of
which lost money.

Starting capital was **$100,000 paper**, confirmed arithmetically:
100,000 + 17,340.85 (MRVL) = 117,340.85, which is the first `equity_snapshots`
row (117,340.81) to four cents.

**The +14% is the strongest argument against trusting this system, not for
it.**

Owed: a refresh once the remaining open position closes and n reaches 8. As of
2026-10-17 the broker syncs **one** open position, while older documents still
say three (IBP / NVDA / UBS) — two have closed and the docs did not follow.

---

## 4. Closing documents

`docs/FINAL_RETROSPECTIVE.md` consolidates the whole arc — the five nulls, the
detectability bound, the scorecard, and the **thirteen instrument defects**
(plus one in the review process itself) that are the project's most
transferable output. **Read it before proposing anything.**

`docs/NEXT_THESIS_SCREEN.md` (2026-09-03) applies its §7 lesson forward: six
candidate signal sources sized against one yardstick
(`research/studies/sample_size.py`) **before** any adapter or amendment — only
opportunistic insider purchases (Form 4) survive, and only undecayed; the
deciding variable is arrival rate, not effect size.

The operator chose to test it. `docs/INSIDER_PREDECLARATION.md` (VISION
Amendment A1, study only) pre-registered the population, estimator, power gate
and `stop` failure branch. **It was run the same day and abandoned at the power
gate** (`docs/INSIDER_STUDY.md`: 5,269 primary events vs 6,821 required; **no
return computed**; `stop` taken).

**Study 2** (`docs/INSIDER_STUDY_2.md`), the paper's own classification,
cleared the gate at n = 7,584 and **failed the pre-committed returns rule**:
21-session excess −0.170%/signal, Driscoll–Kraay lower bound −1.115% vs a
+0.347% floor; `stop`; declared the last variant on this population. Measured
dependence inflated the SE **3.7×** the gate's prior — the same "evidence
accrues slower than any test consumes it" finding as CH-032, now on a
peer-reviewed anomaly.

Central lesson: *nearly every result this project produced was an instrument
artifact before it was a finding*, and **a claim in a binding document is not
evidence** — condition 6 said the bar caches were backed up (they were not,
CH-035, and it recurred: CH-039) and VISION §7 said `execution.enabled` was
governed (it was not, CH-033). Both were false for months and both were found
only when someone tried to *use* the claim rather than cite it.

---

## 5. Trend Program (VISION Amendment A2) — ⛔ DROPPED 2026-10-17, full record

> **Not implemented, and not a backlog.** CH-038 and CH-038b are closed
> `superseded` under the §21 stopping rule; no S14 code was ever written.
> The closure, the eight findings that caused it and its own falsification
> conditions: `docs/CHANGE_HYPOTHESIS.md` §24. Everything below is the record
> of what was decided on the way there.

Accepted 2026-09-06; implementation CH + paper phase authorized, **live is
not**. The operator chose the adopt-not-test path: a monthly 10-month-SMA rule
on SPY held as a fixed-dollar allocation, STORY_MAP §14 (S14.1–S14.6), spec and
gates in `docs/TREND_PROGRAM_AMENDMENT.md`. It makes no outperformance claim
and has **operational gates only**.

Decisions D-A–D-H confirmed 2026-09-04: no Claude call, no trailing stop,
fixed-dollar allocation, congress path hard-off by its own switch, live only
after the remaining positions close, first-scan-of-month timing, SPY, Tinker
Lockout honoured through the review.

**CH-036**, the T5 strategy review, concluded 2026-09-04 21:39 CDT: 5/0
AUTHORIZE WITH CONDITIONS for the implementation CH and the PAPER phase only,
BINDING as of 2026-09-05 09:32 CDT (cure C-I — the operator re-issued the
invocation in their own words), ACCEPTED by the operator 2026-09-06 after the
cool-off with D-B choice (i).

All five lenses independently found the amendment's D-B claim ("guards apply
unchanged") **false**: a stop-less position trips `detect_unprotected_positions`
every cycle and halts Steps 1–5 including the program's own exit. The panel
split 3/2 on the fix and left it to the operator; the operator chose **(i), the
program-attributed exemption**, re-confirmed with the DECLINE triggers
disclosed.

That choice ships over the PM's and Reviewer's recorded DECLINE trigger, so the
S14 implementation CH goes to all-five sign-off with two lenses pre-committed
against the exemption — expect 3/2 unless the bite-tested scoping moves them,
and record it unsmoothed either way. The exemption is **program-attributed,
never ticker-attributed** (a `programs.trend.ticker` key flips the Trading
Expert to DECLINE); a naked *congressional* position must still halt, proven by
a bite test that goes red when the scoping is neutered. Positions in full:
`docs/CH036_PANEL_POSITIONS.md`.

**CH-038 status, 2026-10-17: REVISION REQUIRED, and §21 is pre-registered.**
Two independent five-lens panels: panel 1 (2026-09-22) 5/0 with 53 conditions
and 13–16 days; panel 2 (2026-10-16) 5/0 with **59** conditions and **19–22
days, point 20.25, floor 15.0**. Five of the six convergent second-round
findings were introduced by the revision answering the first round. §21's bar:
panel 3 returns **fewer than 15 new blocking conditions AND no convergent
finding introduced by the third revision** — either fails and the Trend Program
is **dropped**, CH-038 closed `superseded`, A2 marked not implemented. §21
binds only when the operator accepts it in their own words.

---

## 6. Target architecture — VISION.md §5

Build into this shape. Do not create god modules; do not collapse layers.

```
captrader/
├── main.py                       # Entry — scheduler loop, --live flag
├── config.yaml                   # Strategy parameters (validated by Pydantic)
├── .env                          # Secrets (gitignored)
├── requirements.txt
├── setup.sh
│
├── docs/project/                 # VISION, PERSONAS, STORY_MAP
├── docs/CHANGE_HYPOTHESIS.md     # Strategy/prompt change log (D1)
│
├── prompts/                      # Versioned Claude templates (D1)
│
├── core/
│   ├── config.py                 # Pydantic config model + validation
│   ├── scheduler.py              # APScheduler job definitions
│   ├── pipeline.py               # Cycle orchestration, Steps 0.5-7
│   └── models.py                 # Shared Pydantic models
│
├── data/
│   ├── congress.py               # Quiver API fetch
│   ├── market.py                 # Alpaca market data
│   └── database.py               # SQLite — the only DB access point
│
├── strategy/
│   ├── screener.py               # Congress filter + convergence detection
│   ├── technical.py              # Indicators + filter checks
│   ├── phase_gate.py             # Live prerequisites, execution authorization
│   └── risk_manager.py           # DETERMINISTIC — no Claude dependency
│
├── ai/
│   ├── claude_engine.py          # Prompt build, call, parse (Pydantic)
│   ├── prompts.py                # Versioned template loader
│   └── reflection.py             # Layers 1 (pre-decision) and 2 (post-trade)
│
├── execution/
│   ├── broker.py                 # Alpaca market buy + trailing stop
│   └── position_tracker.py       # Sync, reconcile, stop monitoring
│
├── monitoring/
│   ├── console.py                # rich summaries and alerts
│   └── logger.py                 # Rotating file logs
│
└── tests/                        # pytest
```

### Strategy parameters (defaults, validated in VISION.md §2)

- 2% risk per trade; shares = `(equity × 0.02) / (entry - stop)`
- 15–20% trailing stop (or ATR×2 if volatility mode enabled)
- Max 5 open positions; max 10% portfolio heat; max 3 trades/week
- Auto-halt at 20% portfolio drawdown
- Congress filter: purchases only, amount ≥ $1K (lowered from $15K per CH-006
  2026-05-11), disclosure age ≤ 14 days (widened from 7 per CH-011
  2026-05-17), politician track-record gate with neutral-prior admit for new
  entrants (CH-022 2026-06-26 — currently inert at `min_win_rate=0.0`,
  `min_sample_purchases=5`; binding dial flipped same commit by demoting
  `enforce_convergence` to false, with convergence now surfaced as Claude
  prompt context per `claude_decision.v3.md`)
- Technical filter: above 50-MA, RSI 35–65, volume ≥ 0.7× 20-day average
  (lowered from 1.0 per CH-018 2026-06-01), 10/30-MA momentum, no imminent
  earnings
- Claude confidence threshold: 0.6 (lowered from 0.7 per CH-010 2026-05-18;
  `confidence_threshold` in `config.yaml`)

---

## 7. Three-layer reflection — VISION.md §5a

1. **Pre-decision context retrieval** — before every Claude call, query SQLite
   for similar past situations (same politician / sector / setup) and inject as
   context.
2. **Post-trade reflection** — automatic entry on every position close: thesis,
   actual price action, P&L, post-mortem. **Never gated** (CH-032 condition 3).
3. **Weekly meta-reflection** — Sunday Claude call over the week's data
   producing a pattern report. **Direction of attention, not a prompt-change
   command.** Gated off since CH-040 while entries are blocked.

Guard rail: reflection influences *reasoning*, never *execution constraints*.
Risk engine, position sizing, and stops remain deterministic Python regardless
of what reflection surfaces.

---

## 8. Build history (journey backbone — all shipped)

A map of what lives where and which stories drove it.

- **Sprint 0 — Foundation:** scaffold, `requirements.txt`, `setup.sh`,
  `config.yaml` + Pydantic validation, Pydantic models, SQLite schema, logging,
  prompt versioning, `make doctor` connectivity checks. (S1.1–S1.4)
- **Sprint 1 — Data pipeline:** Quiver fetch + storage, congress screener +
  convergence, politician tracking, Alpaca market data, technical indicators +
  filters, earnings check, tests for screener/technical/indicator math.
  (S2.1–S2.4, S3.1–S3.7)
- **Sprint 2 — AI + risk:** versioned decision prompt, Claude caller with
  retry/timeout, Pydantic response parser, Reflection Layer 1 context
  retrieval, full `risk_manager.py` (sizing, max positions, portfolio heat, max
  position size, max trades/week), tests with edge cases, Reviewer audit
  against VIP-bypass. (S4.1–S4.4, S5.1–S5.6)
- **Sprint 3 — Execution + monitoring:** Alpaca market buy, trailing stop
  placement, position tracker + reconciliation, paper/live switching with
  confirmation, pipeline orchestrator, APScheduler config, `rich` console
  output, Reflection Layer 2. (S6.1–S6.5, S7.1–S7.3, S8.1–S8.3)
- **Sprint 4 — Risk events + review + phase controls (PR #3):** drawdown
  auto-halt, Tinker Lockout, risk-rejection aggregation, weekly meta-reflection
  (Layer 3), paper→live transition gate (`strategy/phase_gate.py`), 14-day
  silence window, `docs/CHANGE_HYPOTHESIS.md` template, final Reviewer audit
  against PERSONAS.md defenses. (S9.1–S9.3, S10.1, S11.1–S11.2, S12.1–S12.2)

**Post-MVP, explicitly deferred to Phase 3** (do not build before Phase 1 paper
observation is complete): S2.5 (committee filter), S7.4 (auto-pause), S10.2
(SPY comparison), S11.3 (capital scaling). See STORY_MAP.md for rationale.

---

## 9. Commands — full reference

First-time setup on a fresh machine:

- `./setup.sh` — creates `venv/`, installs `requirements.txt`, initializes
  `captrader.db`, seeds `.env` from `.env.example` (only if `.env` is absent —
  never overwritten). Populate `.env` with real keys after this step.
- `make install` — alias for `./setup.sh`.

Verification:

- `make doctor` (or `venv/bin/python doctor.py`) — Python version, dependency
  imports, config validity, prompt-template presence, DB schema + writability,
  `.env` variable presence, live API connectivity for Alpaca / Anthropic /
  Quiver / Finnhub. **Changed by CH-049:** only the **broker** counts toward
  the exit code. A missing or failing Anthropic / Quiver / Finnhub dependency
  is still named, as `WARN ... tolerated at startup`, but does not fail the
  check — they sit behind the closed execution gate, and a diagnostic that is
  permanently red in the normal steady state stops being read. Exit 0 therefore
  means "nothing the service needs to do its remaining job is broken", not
  "every key is live". Startup classifies failures from the same
  `STARTUP_FATAL_APIS` constant, so the two cannot drift.
- `pytest -q` — full suite (**921 passed, 1 xfailed** as of 2026-10-19).
- `make test` — alias for `pytest tests/ -v`.
- `make archive-check` — tree-vs-manifest check on the artifact archive
  (CH-039); exit 7 on divergence.
- `pytest tests/test_risk_manager.py::test_name` — single test.

Running the bot:

- `python main.py` — paper mode, default. APScheduler fires scans at
  `schedule.scan_times`. APScheduler is in-memory — missed scans during machine
  sleep are not retroactively run. Alpaca trailing stops are server-side and
  survive sleep/reboot. For anything longer than a one-off test use the systemd
  unit — auto-suspend is prevented at the host level via masked
  sleep/suspend/hibernate targets plus a logind drop-in (exact commands in
  operator memory `phase1_status.md`; the unit does **not** wrap with
  `systemd-inhibit`), and systemd supervises restart-on-crash.
- `python main.py --live` — live mode. Requires *all* of: `ALPACA_PAPER=false`
  in `.env`, `--live` (either alone refuses to start — CH-051), phase-gate
  prerequisites
  (`strategy/phase_gate.py::validate_live_prerequisites`), and a one-time
  confirmation prompt that writes `.live_confirmed`. First live trade timestamp
  is recorded for the 14-day silence window (S11.2).

Systemd lifecycle (preferred on the Omen):

- `./deployment/install.sh` — symlinks `deployment/captrader.service` into
  `~/.config/systemd/user/`, runs `systemctl --user daemon-reload` +
  `systemd-analyze --user verify`. Idempotent. Does **not** enable or start —
  kick-off is a deliberate operator action.
- `loginctl enable-linger $USER` — one-time; keeps user services running after
  logout and auto-starts on boot.
- `systemctl --user enable --now captrader` — start and enable for boot.
- `systemctl --user status captrader` — active/failed state, last journal
  lines, Restart counter.
- `systemctl --user stop|disable captrader` — stop now / remove from boot.
- `journalctl --user -u captrader -f` — systemd events + Python
  `WARNING`/`ERROR` (stdout/stderr only; the file handler keeps INFO+ in
  `logs/captrader.log`).
- `tail -f logs/captrader.log` — app log (rotating, 10 MB × 5 via
  `monitoring/logger.py`). Scan windows, signal fetches and Claude decisions at
  INFO.
- `systemctl is-active sleep.target suspend.target hibernate.target
  hybrid-sleep.target` — each should report `inactive` (or be `masked`). A live
  `active` while the service runs is a bug — re-apply the masks from
  `phase1_status.md`.

---

## 10. Owed work — recorded 2026-10-28

A list, not a backlog: nothing here is authorized by being written down. Each
item says what it needs before it can start.

| # | Item | Needs |
|---|---|---|
| 1 | **Live/paper gate is one-sided** — `ALPACA_PAPER=false` without `--live` reaches the live endpoint while logging "paper". Do this before real money is ever considered. | `docs/CHANGE_HYPOTHESIS.md` CH-051 — built and reviewed 2026-10-28 on a branch; closes when merged |
| 2 | `scripts/research/signal_study/fetch_bars.py:29` and `study.py:55` open the live `captrader.db` **read-write**, bypassing `CAPTRADER_DB_PATH` — the override is not yet an isolation boundary | a CH; 2 lenses. Route through `DB_PATH` or open `?mode=ro` |
| 3 | `dashboard/` change (`0/0` → em-dash in `StatusDetail.tsx`, PR #59) was never built — no `node_modules` on the bot host | build where the dashboard builds, or revert |
| 4 | Nothing in the repo updates a non-null `alpaca_stop_order_id`, so a replaced stop is invisible to `retry_missing_stops` (CH-050 §1) | a CH |
| 5 | `strategy/risk_manager.py:137` computes heat from `entry × stop_pct`, not where the stop actually sits | a CH; cite `docs/RISK_RESEARCH.md` |
| 6 | `execution/position_tracker.py:96` `_PROTECTIVE_ORDER_TYPES` omits `STOP_LIMIT`; `fetch_open_stop_orders` (`:115`) is unpaginated; `check_stop_orders` records no exit for a terminal stop with `filled_qty > 0`; `result.errors` is written and never read | a CH each, or one bundled |
| 7 | Scorecard refresh (§3) once the open NVDA position closes on its own stop | nothing — do not force-close it |
| 8 | A second Alpaca paper account for the `replace_order_by_id` measurement (`docs/CH050_REPLACE_PREREGISTRATION.md`) | operator |
| 9 | Stale citations in `docs/CH038_PANEL_POSITIONS.md` (lines past the end of `docs/TREND_PROGRAM_AMENDMENT.md`) — a frozen record; `make docs-check` warns rather than fails | annotate, never rewrite |

**Operator decisions, not work items.** Discussed 2026-10-28: the
congressional program's edge is measured null at both layers, so nothing in
this repo is expected to make money as it stands. Two paths were named and
neither is authorized: (a) retire the service once NVDA closes, keeping the
archive per CH-032 condition 6; (b) a **new** trend program per
`docs/CHANGE_HYPOTHESIS.md` §24.7 — a VISION amendment from a blank page,
pre-registered, adopt-not-test (drawdown control, **no outperformance
claim**), paper first. Suggested order (the author's, not a decision): item 1
before either.
