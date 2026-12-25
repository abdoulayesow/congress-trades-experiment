# Live Go-Live Runbook (Workstream C of live-readiness sprint)

Authored 2026-06-01 (Workstream C of live-readiness sprint). Walks through the exact command sequence to flip CapTrader from paper mode to live trading. **This runbook does not authorize live entry** — Gate B (≥1 completed buy→stop→exit cycle on paper per `PHASE1_RETROSPECTIVE.md §8`) must be satisfied independently. See Workstream D / Friday 2026-06-05 go/no-go.

---

## Pre-flight gate (T-1 day)

Run these on the day before live entry. All must pass.

```bash
cd ~/projects/trader

# 1. Test suite green
venv/bin/pytest -q
# Expect: "397 passed" (or higher) and "1 warning" (websockets DeprecationWarning, pre-existing).

# 2. Doctor green — all four APIs connected + DB + .env + prompts
make doctor
# Expect: "All checks passed."

# 3. Working tree clean, master up to date with origin
git status
git log --oneline -3
# Expect: "nothing to commit, working tree clean" and head matches origin/master.

# 4. Service running stable, no NRestarts since last deliberate restart
systemctl --user status captrader
# Expect: "active (running)", uptime > 24h, no recent restart loops.

# 5. Gate A (S11.1 live prerequisites) passes against current config
venv/bin/python -c "
from core.config import load_config
from strategy.phase_gate import validate_live_prerequisites
cfg = load_config()
missing = validate_live_prerequisites(cfg)
print('Gate A:', 'PASS' if not missing else 'FAIL — ' + str(missing))
"
# Expect: "Gate A: PASS".

# 6. Gate B (Phase 2 entry — ≥1 completed buy→stop→exit cycle) status
venv/bin/python -c "
from data.database import get_open_trades
import sqlite3
conn = sqlite3.connect('captrader.db')
closed = conn.execute(\"SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL\").fetchone()[0]
conn.close()
print(f'Completed cycles: {closed} (need ≥1 for Gate B)')
"
# Expect: "Completed cycles: ≥1". If 0, Workstream D path α (defer) or β (deliberate CH-020) applies.
```

If any check fails, **stop**. Do not proceed.

---

## Sequence T-0 morning (live day, before 09:35 ET scan)

### Step 1 — stop the paper service

```bash
systemctl --user stop captrader
systemctl --user status captrader
# Expect: "inactive (dead)".
```

### Step 2 — flip ALPACA_PAPER from true to false

```bash
cd ~/projects/trader
# Edit .env: change ALPACA_PAPER=true to ALPACA_PAPER=false
nano .env
# Verify:
grep ALPACA_PAPER .env
# Expect: "ALPACA_PAPER=false"
```

`.env` is gitignored — this change is local-only.

### Step 3 — interactive first-live confirmation

Run the bot ONCE in the foreground to trigger the `.live_confirmed` write. This is the operator's deliberate consent moment.

```bash
cd ~/projects/trader
venv/bin/python main.py --live
```

Expected output (verbatim, from `main.py:114-126`):

```
ERROR / WARNING / banner ...
WARNING: LIVE TRADING MODE
  This will execute real trades with real money.
  Type 'I UNDERSTAND' to confirm:
  > 
```

Type **`I UNDERSTAND`** (exact, uppercase, no quotes) and press Enter. The bot will:
- write `.live_confirmed` to `~/projects/trader/.live_confirmed` (gitignored, persistent across restarts per `.gitignore:45`)
- stamp `first_live_trade_at` in `system_state` table (starts the 14-trading-day silence-period clock per S11.2)
- log `WARNING: Live trading confirmed by operator`
- log `WARNING: LIVE TRADING MODE ENABLED`
- continue startup as normal

Once the banner renders with `Mode: Live`, **press Ctrl+C** to stop the foreground run. The confirmation marker and the first-live-trade timestamp persist.

If anything other than "I UNDERSTAND" is typed, the bot exits without writing the marker. No state mutated; re-run to retry.

### Step 4 — edit the systemd unit to pass `--live` to ExecStart

```bash
cd ~/projects/trader
# Edit deployment/captrader.service line 12:
# FROM: ExecStart=%h/projects/trader/venv/bin/python main.py
# TO:   ExecStart=%h/projects/trader/venv/bin/python main.py --live
nano deployment/captrader.service
# Verify:
grep ExecStart deployment/captrader.service
# Expect: ExecStart=%h/projects/trader/venv/bin/python main.py --live

# Reinstall the unit (the install script handles daemon-reload + verify)
./deployment/install.sh
# Expect: "systemd-analyze verify: ok"
```

The systemd unit edit is committed (not gitignored). Stage and commit:

```bash
git add deployment/captrader.service
git commit -m "ops: enable --live in systemd unit for Phase 2 entry"
git push origin master
```

### Step 5 — start the live service

```bash
systemctl --user start captrader
sleep 5
systemctl --user status captrader
journalctl --user -u captrader -n 30 --no-pager
```

Expected journal lines (key ones to verify):

```
Trading mode: LIVE       (NOT PAPER — bold red in console; logged at WARNING)
WARNING: LIVE TRADING MODE ENABLED
... banner with Mode: Live ...
INFO: Position reconciliation: all consistent
INFO: Orphan-stop detection: none
INFO: Scheduled pipeline scan at 09:35 US/Eastern
INFO: Scheduled pipeline scan at 13:00 US/Eastern
```

Since CH-051 (2026-10-28) the service **refuses to start** if Step 2 was done and Step 4 was not, or the reverse — the journal names both settings. Fix the one that is missing; neither is resolved for you.

If `Trading mode: LIVE` does NOT appear, abort: `systemctl --user stop captrader`, investigate `.env` `ALPACA_PAPER` flag.

### Step 6 — first live scan watch

The first scan fires at the next scheduled time (09:35 ET or 13:00 ET, whichever comes first). Monitor:

```bash
tail -f logs/captrader.log
# In another terminal:
journalctl --user -u captrader -f
```

Watch for:
- `Pipeline cycle cycle-YYYYMMDD-HHMMSS started`
- Funnel breakdown (signals → screening → technical → Claude → risk)
- Any `WARNING: CRITICAL` lines = stop immediately

---

## Rollback (any phase)

If anything goes wrong between Step 2 and Step 6:

```bash
# 1. Stop the service
systemctl --user stop captrader

# 2. Flip ALPACA_PAPER back to true
sed -i 's/^ALPACA_PAPER=false/ALPACA_PAPER=true/' .env
grep ALPACA_PAPER .env  # verify

# 3. Revert systemd unit (if Step 4 was completed)
git checkout deployment/captrader.service
./deployment/install.sh

# 4. Restart in paper mode — steps 2 and 3 must BOTH be done first, or the
#    service refuses to start (CH-051)
systemctl --user start captrader
systemctl --user status captrader
# Expect: "Trading mode: PAPER" in journal.
```

Note: `.live_confirmed` and the `first_live_trade_at` system_state row PERSIST after rollback. They are records of a deliberate consent moment, not toggles. If you want to require a fresh "I UNDERSTAND" on the next live attempt, delete `.live_confirmed` (the silence-period clock stays running regardless — that's by design).

---

## What this runbook does NOT cover

- **Authorizing live entry.** The Gate B (≥1 completed cycle) gate is enforced by [[PHASE1_RETROSPECTIVE]] §8, not by code. Workstream D / Friday 2026-06-05 go/no-go was where that decision lived; **see Workstream D outcome below**. The next live-entry decision is owed to a third retrospective triggered by the gates in [[PHASE1_EXTENDED_RETROSPECTIVE]] §6.
- **Live mode in CI.** GitHub Actions runs only `pytest`. No live mode exercises in CI; never will (per VISION.md security model).
- **MRVL re-hedge mid-incident.** If a stop goes missing during live ops, use `execution.broker.place_trailing_stop` directly (per the 5/29 incident response pattern). Do NOT use the Alpaca web dashboard per [[feedback_full_automation_principle]].

---

## Verification end-to-end (paper rehearsal, performed 2026-06-01 14:35 CDT)

This is the rehearsal evidence — `--live` was NOT invoked during Workstream C; only the paper restart cycle was exercised to validate:

- `validate_live_prerequisites(load_config())` → returns `[]` (Gate A passes)
- All six S11.1 thresholds are configured: `drawdown_halt_pct=20`, `drawdown_warning_pct=10`, `drawdown_critical_pct=15`, `max_position_size_pct=20`, `max_open_positions=5`, `trailing_stop_pct=15` — all > 0
- `count_trading_days_since` + `silence_period_days_remaining` paths exist and tested (`tests/test_phase_gate.py`)
- `make doctor` → "All checks passed" (4/4 APIs + config + prompts + DB + .env)
- `pytest tests/test_drawdown.py` → 29/29 pass (auto-halt mechanics solid)
- `tests/test_position_tracker.py` → 23/23 pass (CH-019 hardening shipped 14:35 CDT)
- Service restart cycle clean (post-CH-018 + post-CH-019 startups in `logs/captrader.log` show no errors)

**The technical readiness gate is met. The discipline gate (Gate B) is independent and assessed Friday 2026-06-05.**

---

## Workstream D outcome — 2026-06-05

- **Technical readiness gate:** ✓ MET (above).
- **Discipline gate (Gate B, ≥1 completed cycle):** ✓ MET 2/1 on 2026-06-04 (MRVL both legs closed).
- **Phase 2 entry decision:** **DEFERRED** per `docs/PHASE1_EXTENDED_RETROSPECTIVE.md §6`.
- **Why deferred (one-line summary):** n=2 winners on a single ticker driven by a single fundamental catalyst is insufficient evidence to switch to real money; the funnel needs to demonstrate it can produce at-bats consistently before the strategy hypothesis can be evaluated, and going live before then is the textbook overfitting-to-recent-success bias.
- **Next live-entry decision:** triggered by `PHASE1_EXTENDED_RETROSPECTIVE.md §6` gates — ≥10 Claude calls observed, OR 30 additional calendar days elapsed (~2026-07-05), OR CH-018 kill-switch fires. **This runbook is the playbook for executing live entry when that future decision says go; it does not pre-authorize anything.**
- **Status of this runbook:** unchanged. The six-step T-0 sequence, rollback procedure, and verification evidence above remain the canonical playbook for live entry. The gating is just owed to a different document now.
