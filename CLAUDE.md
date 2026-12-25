# CLAUDE.md

Guidance for Claude Code (claude.ai/code) in this repository.

**This file carries prohibitions, gates and pointers only.** It is re-sent on
every turn, so narrative history, the scorecard, the architecture tree and the
full command reference live in **`docs/PROJECT_CONTEXT.md`** and are read on
demand. Nothing you must not do was moved out of this file.
See `docs/REVIEW_ECONOMICS.md` for how review effort is sized.

---

## Project: CapTrader

Self-hosted, Claude-powered stock trading bot: congressional disclosures →
technical validation → Claude judgment → swing trades with trailing stops via
Alpaca. Solo builder-operator, paper-first, Python 3.12–3.13 on Pop!_OS.

**THE TRADING PROGRAM IS CLOSED.** CH-032 returned `stop` 4/1 on 2026-08-15;
the **operator accepted it 2026-09-02**. `execution.enabled: false`; no new
positions are opened. A closure, not a pause — four powered internal nulls plus
external corroboration, and a terminal finding all five lenses reached
independently: **no test this system can run resolves the question within a
human lifetime.** Status is **neither falsified nor intact**.

**NO REAL MONEY WAS EVER DEPLOYED. Every account figure is paper — say
"paper" with any dollar figure.** Headline for context: full life **+10.58%** vs SPY **+4.02%**
(recomputed 2026-10-17), but **post-MRVL −9.27 pp vs SPY** (recomputed 2026-10-17 on the full 93-snapshot series; the former "−4 to −7 pp" was a shorter window), and over 100% of all realized
profit came from one MRVL event exited on a stop the operator set by hand.
**The +14% is the strongest argument against trusting this system.** Detail and
the owed n=8 refresh: `docs/PROJECT_CONTEXT.md` §3.

**What is still running and why.** The service stays `active` under CH-032
conditions 3 and 4 — the remaining open position(s) carry server-side Alpaca
trailing stops and the service must stay up so `position_tracker.py` records
fills, `closed_at`, `realized_pnl` and the Layer-2 reflections. Taking n toward
8 completed cycles is free. Do **not** propose force-closing them; that would
repeat the MRVL error where a manual action replaced the system's own.

---

## Standing prohibitions

- Do **not** tune a dial, widen a filter, swap a prompt version, or re-run a
  null on cleaner data — PERSONAS F1 and STRATEGY_REVIEW §4.
- Do **not** turn `execution.enabled` on. It is a governed state enforced in
  code (CH-033); reversal requires a strategy review, and VISION §7 wins on
  precedence over `config.yaml`.
- Do **not** delete anything on CH-032 condition 6's must-not-delete list
  (`captrader.db` + backups, `research/` + bar caches,
  `research/data/archive/congress_bulk.csv.gz`,
  `tests/test_research_isolation.py`, `prompts/*.md`, the document set).
  **No API key is revoked until the archive and bar-cache backup are
  verified** — they now are (CH-039), but revocation remains the operator's
  decision.
- Do **not** build `data/insiders.py`, file a third insider classification
  variant, or re-run study 1 on its unchanged pre-declaration — its 2029 gate
  rested on a 2× dependence prior that study 2 measured at **3.7×**, so it
  would pass the gate and be underpowered (~110 years at measured dependence).
- A new thesis is a **VISION amendment** (new dependency + new `data/` adapter
  + Architect justification), not a CH, and must be pre-registered before any
  code — the `docs/M1_PREDECLARATION.md` pattern.
- The operator writes invocations and acceptances, **never the orchestrator.**

---

## Critical rules (never violate)

1. **Claude reasons, Python executes.** The risk engine is deterministic
   Python. Claude's output is *data* the risk engine evaluates, never commands
   it obeys. Any risk rule that branches on Claude output is a design
   violation.
2. **No VIP bypass (PERSONAS.md D3).** No flag, parameter, env var, CLI option,
   or "high-conviction override" exists to skip technical filters, Claude
   validation, or risk checks. If you're tempted to build one, re-read
   PERSONAS.md §D3 and refuse.
3. **Every trade is traceable.** Congress disclosure → screening → technical
   filters → Claude decision → risk check → order → fill → stop → exit. Every
   step logged to SQLite with a chain of IDs.
4. **Paper trading is the default.** Live trading requires explicit opt-in:
   `ALPACA_PAPER=false` in `.env` *and* `--live` flag. The operator must never
   trade real money by accident.
5. **Fail safe, not fail open.** If any component fails (API down, parse error,
   timeout, Claude unreachable), the correct response is to skip the trade, not
   to trade without that component. **Never trade a judgment-bearing decision
   without AI validation.** (The Trend Program carve-out that used to sit here
   is **moot** — A2 is dropped, 2026-10-17. The rule it illustrated stands: a
   program with no judgment-bearing decision needs no Claude call, and adding
   one would introduce the discretion the rule exists to remove.)
6. **The Story Map is the spec.** Don't build features that aren't in
   STORY_MAP.md. Don't skip acceptance criteria. Don't gold-plate. New scope
   requires updating the doc first.
7. **The Tinker Lockout is a feature.** Don't build workarounds. The friction
   is intentional (PERSONAS.md D2, D5).
8. **Broker package is `alpaca-py`.** Not `alpaca`, not `alpaca-trade-api`,
   not "alpaka". Import: `from alpaca.trading.client import TradingClient`.

---

## Source-of-truth documents

Before writing or changing any code, read these four. **They are binding, and
if a decision contradicts them, the documents win.** If a document itself seems
wrong, raise it with the operator before deviating — do not silently work
around it. **These are the real paths — three sit under `docs/project/` and the
fourth does not:**

1. **`docs/project/VISION.md`** — what we're building, tech stack (locked),
   phase gates, success criteria
2. **`docs/project/PERSONAS.md`** — operator psychology, failure modes (F1–F3),
   system defenses (D1–D6), anti-personas
3. **`docs/project/STORY_MAP.md`** — the user stories with acceptance criteria,
   journey backbone, explicit "do not build" list. (This said "38 MVP stories"
   until 2026-10-27. The number was never right: the file's own cutline
   enumerates more than that, and has since the initial commit. Count the
   headings if you need a number.)
4. **`docs/RISK_RESEARCH.md`** (*not* under `docs/project/`) —
   research-validated envelope for the 19 risk/strategy dials with citations;
   consulted before authoring any CH that touches risk or technical parameters

**Read `docs/FINAL_RETROSPECTIVE.md` before proposing anything** — thirteen
instrument defects plus one in the review process itself, and the project's
central lesson:

> **A claim in a binding document is not evidence.**

Condition 6 said the bar caches were backed up (false, CH-035, and it recurred
— CH-039) and VISION §7 said `execution.enabled` was governed (false, CH-033).
Both were false for months, and both were found only when someone tried to
**use** the claim rather than cite it. So: when a document tells you a guard
exists, open the guard and read it before building on top of it.

---

## Trend Program (VISION Amendment A2) — DROPPED. Do not build it.

**Dropped 2026-10-17.** CH-038 and CH-038b are closed `superseded` under the
pre-registered §21 stopping rule; VISION Amendment A2 is marked **not
implemented** and STORY_MAP §14 specifies nothing. **No S14 code was ever
written.** Reasoning, the eight findings and the closure's own falsification
conditions: `docs/CHANGE_HYPOTHESIS.md` §24.

Three review rounds raised 53, then 59 conditions; the third revision
introduced five new blocking defects while closing six. Two were decisive: the
design **silently dropped the Tinker Lockout** (trend dials sit outside the
hashed config and `check_tinker_lockout` has one caller, in the cycle the trend
job never enters), and it put an **order-placing path outside every governed
kill switch** (`validate_execution_authorization` had two callers when that
was written and now has three — `main.py`, `core/pipeline.py`,
`core/scheduler.py` — none reachable from a standalone job).

**Prohibitions, now permanent:**

- Do **not** write S14 code, revive CH-038 or CH-038b, or file a fourth
  revision. There is no panel 3 and no backlog.
- Do **not** create `.execution_authorized`, add a `programs:` key, or turn
  `execution.enabled` on. Unchanged by this closure and unchanged by anything
  in it.
- A future trend program is a **new VISION amendment** (§24.7), designed from a
  blank page, and must satisfy both of the things that killed this one: every
  order-placing path reads the same authorization marker and passes through the
  same risk engine, and **no program holds an instrument this project
  benchmarks itself against** unless a separate account is authorized first.
- The congressional program **stays closed**. Nothing here reopens it.
- The service stays `active` and the open position is **not** force-closed —
  CH-032 conditions 3 and 4 still need its fill and Layer 2 reflection.

---

## Governance

Changes go through the CH-NNN process in `docs/CHANGE_HYPOTHESIS.md` citing the
`docs/RISK_RESEARCH.md` envelope. **The ledger is very large — grep it for the
`### CH-NNN` entry, never read it whole.**

Strategy reviews follow `docs/STRATEGY_REVIEW.md` (triggers T1–T8, 5-agent
panel with Trading Expert lead). §2 bars retroactive trigger application; §4
bars a convening text that states its own verdict; **the Reviewer classifies
whether a trigger fires, never the filing lens.** Run panel lenses as
**independent** background agents in detached worktrees, blind to each other.

VISION §7's numeric re-entry bar was **struck** 2026-09-02 and replaced with a
four-part requirement plus the binding **directional rule**: a pre-registration
may be resolved early only toward the conservative outcome, never toward
re-entry.

CH-040 (2026-10-17) widened what `execution.enabled: false` means, and
**CH-048 widened it again the same day: the execution gate now sits above
Step 1**, so with entries off the scan stops entirely — no screening, no
storage, no Quiver or Alpaca quota spent. Claude evaluation and the Layer-3
weekly reflection do not run, and **Layer 2 is never gated.** (CH-040 put the
gate above Step 4 and deliberately kept Steps 1–3 running; that is no longer
the position.) **No new flag exists and none may be added.**

CH-049 (2026-10-17) made startup survive a dependency it no longer uses: only
a **broker** key or broker connectivity failure can abort, the rest are
reported and tolerated. The unit's `StartLimitBurst=5` meant an unused dead key
left the service `failed` and **down**, not merely restarting.

---

## Agent team (declare which lens you're using)

Operate as a team of specialized lenses; declare the active one(s) at the top
of non-trivial responses.

| Lens | Owns |
|---|---|
| **🎯 PM** | The MVP cutline. Story exists in STORY_MAP, acceptance criteria met. Says no to scope creep. |
| **🏗️ Architect** | Module boundaries per VISION §5. data / strategy / ai / execution / monitoring stay separate. Justifies new dependencies. |
| **📈 Trading Expert** | Strategy correctness: indicator math, sizing, trailing-stop mechanics, earnings avoidance, congress-data interpretation. Validates defaults against research. |
| **💻 Developer** | One story at a time in journey-backbone order. Type hints + Pydantic across modules. Explicit error handling, no bare `except`. |
| **🔍 Reviewer** | Runs before every commit on the money perimeter. Checks VIP-bypass (D3), Claude leaking into risk rules (D6), orphaned stops / unconfirmed orders on exception paths, full decision logging, and that `risk.*`/`technical.*` changes cite the RISK_RESEARCH envelope. |

**Order for a new story:** PM → Architect → Trading Expert → Developer →
Reviewer. Simple fixes may skip steps; money-critical changes cannot.

**How many lenses — size by what the change can cause, not by filename**
(`docs/REVIEW_ECONOMICS.md`):

| The change | Lenses |
|---|---|
| Can open, size or exit a position; places/cancels orders; writes `.execution_authorized`; turns a gate on | **5** |
| On the live path but can only **remove or block** an action | **2** — Developer + Reviewer |
| Agent tooling, hooks, shell scripts, docs, CI | **1**, or the lead inline |

Governance requirements override this sizing: any strategy-review trigger
(T1–T8), and any CH on the broker / risk / claude-engine perimeter, still needs
the structured all-five "Reviewers signed off" section filled **before** code
commits. **Review happens on the branch, not after the merge.** A test counts
only if it was shown to go **red** when its control is neutered, and the
neutering was itself shown effective.

---

## Tech stack (locked for v1 — do not substitute)

Python 3.12+ · `alpaca-py` (broker + market data) · `anthropic` (Claude Opus
4.7, bumped from Sonnet 4.6 per CH-003) · Quiver Quantitative API (congress) ·
Finnhub API (earnings calendar, swapped from Alpha Vantage per CH-013 with 24h
SQLite cache) · `pandas` + `pandas-ta` · Pydantic (non-negotiable) ·
`APScheduler` · `rich` · SQLite via stdlib `sqlite3` · `python-dotenv` ·
`pyyaml` · `pytest` + `pytest-mock`.

New dependencies require Architect justification. Adding a dep to "save a few
lines" is not justification.

---

## Commands (essentials — full reference in `docs/PROJECT_CONTEXT.md` §9)

- `make doctor` — config, schema, `.env`, live API connectivity. Exit 0 = pass.
- `make test` (or `venv/bin/python -m pytest -q`) — full suite. **Run it for the
  current count; no number is recorded here, because a hand-maintained one in
  this file goes stale.**
- `make archive-check` — artifact archive vs manifest (CH-039); exit 7 on
  divergence.
- `systemctl --user status captrader` — health. `journalctl --user -u captrader
  -f` — events. `tail -f logs/captrader.log` — app log at INFO.
- `python main.py` — paper mode (default). `--live` needs `ALPACA_PAPER=false`,
  the flag, phase-gate prerequisites and a one-time confirmation. Either opt-in
  alone refuses to start (CH-051).
- **Smoke-test any change to `main.py` / `broker.py` / `risk_manager.py` /
  `claude_engine.py` / the reconciler:** `systemctl --user restart` +
  `journalctl` tail **before** commit. pytest does not exercise the startup
  banner, env wiring or systemd.
