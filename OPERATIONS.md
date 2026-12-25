# CapTrader operating notes

This is the operator's original README: how to install, run and check the service, and where each document is. Present-tense statements describe the project as of 2026-10-28.

> ## The trading program is CLOSED.
>
> Strategy review **CH-032** returned `stop` — a 4/1 panel split, filed
> 2026-08-15 — and the operator **accepted it on 2026-09-02**. `execution.enabled`
> is `false` in `config.yaml`; **no new positions are opened**, and the screening
> half of each cycle is skipped entirely — no Quiver or Alpaca quota is spent
> looking for trades that cannot be placed (CH-048). The cycle itself still runs,
> to check stops and record exits. This is a closure, not a pause.
>
> The service is still `active` for one reason only: the remaining open
> position(s) carry **server-side Alpaca trailing stops**, and the service must
> stay up so the position tracker records their fills, close timestamps, realized
> P&L and post-trade reflections — CH-032 conditions 3 and 4. Do not propose
> force-closing them.

> ## No real money was ever deployed. Every account figure is paper.
>
> This project ran paper-only from first commit to closure. The documents require
> the word **"paper"** next to any dollar figure, and so does any summary of them.
> Every **account and performance** figure in `docs/` is paper. Planned *real*
> capital does appear — `docs/project/VISION.md` §9 ladders $500, then
> $2,000–$5,000 — and those rungs were never reached.

---

## What it is

A self-hosted, Claude-powered swing-trading bot for a single builder-operator:

```
congressional disclosures  →  technical filters  →  Claude judgment  →  swing trades
(Quiver)                      (Alpaca bars,         (Anthropic API)      with trailing
                               pandas-ta)                                stops (Alpaca)
```

Python 3.12–3.13 (`setup.sh` refuses anything else), SQLite via stdlib
`sqlite3`, APScheduler, Pydantic throughout. Deterministic Python is the
gatekeeper; Claude's output is *data* the risk engine evaluates, never commands
it obeys.

---

## Quickstart

There is **no bare `python` or `pytest` on this box.** Both live in the venv, so
every invocation is `venv/bin/python` (the `Makefile` sets `PY ?= venv/bin/python`
for this reason).

```bash
make install        # ./setup.sh — creates the venv, installs requirements
make doctor         # config, schema, .env, live API connectivity. Exit 0 = pass
make test           # full pytest suite — also records the counts into captrader.db
make archive-check  # artifact archive vs manifest (CH-039); exit 7 on divergence
```

Those are the targets in the `Makefile`. Run `make` targets from the repo root.

---

## Running it

```bash
venv/bin/python main.py          # paper mode — this is the default
```

**Live trading needs all four of these:**

1. `ALPACA_PAPER=false` in `.env`
2. the `--live` flag on the command line
3. the phase-gate prerequisites in `strategy/phase_gate.py` passing
4. a one-time interactive confirmation (typing `I UNDERSTAND`, recorded in a
   marker file)

**Either of the first two on its own refuses to start** — `--live` without
`ALPACA_PAPER=false`, and `ALPACA_PAPER=false` without `--live`, which is what
a `.env` edit alone produces, because the service unit runs `main.py` without
the flag. The decision is made once, by `resolve_paper_mode` in
`core/config.py`, before logging, the database or any API call. Before CH-051
(2026-10-28) the second case passed no gate and reached the live endpoint while
logging "Paper trading mode"; see `docs/CHANGE_HYPOTHESIS.md` CH-051.

The gate that actually holds right now is a different one:
`execution.enabled: false` plus `validate_execution_authorization`, which is why
no order can be placed at all. See the closure note at the top.

---

## Which database a process uses

`captrader.db` at the repo root, unless `CAPTRADER_DB_PATH` says otherwise.

That override is read from the **process environment only — never from `.env`**,
because `main.py` imports the database layer before it parses `.env`. Set it
with systemd `Environment=` or inline on the command line. It must be an
absolute path to a file that already exists; to create a new database, also set
`CAPTRADER_DB_PATH_CREATE=1`. Those refusals are deliberate — a one-character
slip in the filename would otherwise give you a fresh empty database that
reports success and returns nothing for every query.

`make doctor` prints the path it resolved, which is the way to check that your
shell and the service agree.

**Why the refusals are strict.** Pointing a process at an empty database on a
machine that holds open positions is not harmless. Observed on 2026-10-27,
starting the service against a fresh database while the real NVDA position was
open:

```
WARNING: ORPHAN trailing stop detected: 00000000… for NVDA qty=71.
         Not cancelling (set CAPTRADER_RECONCILER_CANCEL_ORPHANS=1 to enable).
```

`detect_orphan_stops` compares the broker's resting orders against
`get_open_trades()`. An empty database returns nothing, so the live trailing
stop protecting a real position looks unrecognised. Nothing was cancelled —
that action is opt-in — but a deployment that sets one `CAPTRADER_*` variable is
the kind that sets two. Hence: absolute paths only, the file must already
exist, and creating one is a separate explicit opt-in.

---

## Service commands

```bash
systemctl --user status captrader      # health
journalctl --user -u captrader -f      # service events
tail -f logs/captrader.log             # application log (INFO)
```

---

## Module map

The module-boundary rule — **data / strategy / ai / execution / monitoring stay
separate** — is in `CLAUDE.md`'s Architect row, and the directory tree with "do
not collapse layers" is `docs/PROJECT_CONTEXT.md` §6.
`docs/project/VISION.md` §5 is the *component*-level architecture and names no
directories, so do not cite it for this. Nothing enforces the rule in code:
`tests/test_research_isolation.py` only forbids production code importing
`research/`.

| Path | What lives there |
|---|---|
| `data/` | Inbound facts: congress disclosures, market bars, the SQLite layer |
| `strategy/` | Deterministic logic: screener, technical filters, risk manager, drawdown halt, phase gates |
| `ai/` | The Claude decision engine and the three reflection layers |
| `execution/` | Broker calls and position tracking — orders, fills, trailing stops |
| `monitoring/` | Logging, console output, notifications |
| `core/` | Config, Pydantic models, the pipeline and the scheduler that wire the above together |
| `prompts/` | Versioned prompt files (`*.v1.md`, `*.v2.md`, …) loaded at runtime, never inlined |
| `research/` | Offline studies and bar caches. Isolated from the live path by test |
| `scripts/` | Operator, backfill and ops scripts — **not purely offline**: `main.py` imports `push_state.py` at runtime, and `make test` runs `record_test_counts.py` |
| `tests/` | The pytest suite |
| `dashboard/` | Separate Next.js read-only dashboard (its own `package.json`) |
| `deployment/` | systemd units, backup and archive shell scripts |

Entry points at the root: `main.py` (the service) and `doctor.py` (preflight).

---

## Where the documents are

**Four binding source-of-truth documents.** If a decision contradicts them, the
documents win. Note that the fourth is **not** under `docs/project/`:

1. `docs/project/VISION.md` — what this is, the locked tech stack, phase gates,
   success criteria
2. `docs/project/PERSONAS.md` — operator psychology, failure modes F1–F3, system
   defenses D1–D6
3. `docs/project/STORY_MAP.md` — the MVP user stories with acceptance criteria,
   plus an explicit "do not build" list
4. `docs/RISK_RESEARCH.md` — the researched envelope for the risk and technical
   dials, with citations

Then:

- **`docs/README.md`** — the full index of the `docs/` tree. Start there.
- **`docs/PROJECT_CONTEXT.md`** — narrative history, the scorecard (§3), the
  architecture tree, the full command reference (§9). Performance numbers live
  here, not in this file.
- **`docs/FINAL_RETROSPECTIVE.md`** — what went wrong with the *instrument*: the
  defects found in the measuring apparatus itself, and the project's central
  lesson, *a claim in a binding document is not evidence.*
- **`docs/CHANGE_HYPOTHESIS.md`** — the CH-NNN change ledger. **This file is very
  large. Grep it for the `### CH-NNN` anchor you want; never read it whole.**

```bash
grep -n "### CH-032" docs/CHANGE_HYPOTHESIS.md
```

- `docs/STRATEGY_REVIEW.md` — the strategy-review process (triggers T1–T8, the
  five-lens panel).

---

## Before you change any code

**Read `CLAUDE.md` at the repo root.** It is short, it is re-sent to every agent
turn, and it carries the binding prohibitions — the standing prohibitions, the
eight Critical Rules (among them: Claude reasons / Python executes; no VIP
bypass; every trade traceable; paper by default; fail safe, not fail open — read
all eight there), the locked tech stack,
and the governance process every change goes through. It applies to humans and
agents equally.

Two of those prohibitions are worth repeating here, because they are the ones a
newcomer is most likely to trip:

- Do **not** turn `execution.enabled` on. It is a governed state enforced in
  code (CH-033), reversing it requires a strategy review, and
  `docs/project/VISION.md` §7 **wins on precedence over `config.yaml`** — so
  editing the YAML does not change the answer.
- Do **not** tune a dial, widen a filter, swap a prompt version, or re-run a
  null on cleaner data. Quoted in full on purpose: this prohibition has no
  motive clause, because "I'm not making a null look better, I'm fixing a bug"
  is the rationalisation it exists to block (PERSONAS F1, STRATEGY_REVIEW §4).
