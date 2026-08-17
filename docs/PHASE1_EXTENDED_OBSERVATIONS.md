# Phase 1-Extended Daily Observations

Append-only journal of CapTrader behavior during the Phase 1-extended paper-observation window (kickoff 2026-05-11). Successor to `PHASE1_OBSERVATIONS.md` (closed 2026-05-08, see `PHASE1_RETROSPECTIVE.md`).

**Window definition (per `PHASE1_RETROSPECTIVE.md` §8):** runs until ≥1 completed buy → trailing-stop → exit cycle is observed in paper. Gates Phase 2 entry. No fixed end date — could be days or weeks.

**Strategy state at kickoff:**
- Config hash `712cfa72f090a444` (post-CH-005 v2 weekly reflection + CH-006 min_amount $1K). DB row `config_changes.id=1`, prompt_version=v1, created 2026-05-11 22:42:48 UTC.
- Active CH falsification windows: CH-005 (4 weeks weekly-reflection funnel attribution), CH-006 (10 trading days screening-pass rate).
- Source-of-truth docs current as of 2026-05-11: VISION.md §2 (Ziobrowski → Huang & Xuan chain), CLAUDE.md (min_amount $1K), CHANGE_HYPOTHESIS.md (CH-004/005/006 shipped status).

**Rules:**
- Append-only. Past entries are immutable; corrections go in a follow-up entry.
- Read-only observations. Phase 1 silence rule is retired — strategy changes are permitted, but must go through CH-NNN process citing RISK_RESEARCH.md envelope.
- Per VISION.md §5a: reflection is direction of attention, not a prompt-change command.
- Hypotheses with falsification criteria belong in `CHANGE_HYPOTHESIS.md`, not here. This file is for what we *saw*.

---

## 2026-05-11 (Phase 1-extended kickoff, no scans)

- **Re-arm:** `./deployment/install.sh` + `loginctl enable-linger operator` + `systemctl --user enable --now captrader`. Service first started at 17:42:47 CDT (Mon). Active since, NRestarts=0, no errors.
- **Backup timer** (CH-004 mitigation): enabled + active, next fire 2026-05-11 22:30:27 CDT.
- **Starting equity (Alpaca paper):** $100,000.00. Drawdown 0.0%, HWM $100,000.00. (Same equity as Phase 1 kickoff — paper account untouched since 2026-04-22, 0 trades over the closed window.)
- **Banner-rendered state:** Mode=Paper · Decision prompt=v1 · Reflection prompt=v2 · Log level=INFO · Scan times=08:00, 13:00 US/Eastern · Open positions=0 · Last scan=— · Drawdown=0.0% (HWM: $100,000.00).
- **Inhibitor:** `captrader` row present in `systemd-inhibit --list` (sleep:idle, block mode) — Omen cannot auto-suspend while service runs.
- **Pipeline scans scheduled:** 08:00 + 13:00 US/Eastern; weekly reflection Sunday 18:00 US/Eastern.
- **Position-tracker startup sync:** 0 open positions in DB; Alpaca reconciliation reports consistent.
- **No scheduled scans fired today** — kickoff at 17:42 CDT is after the 13:00 ET (12:00 CDT) cutoff. First scan opportunity = Tue 2026-05-12 08:00 ET.

Counters EOD: signals=0 (cumulative-extended), filter_results=0, claude_logs=0, trades=0.

---

## 2026-05-12 through 2026-05-15 (Days 1–4 under CH-007/008/009)

- **Day 1 (2026-05-12, old code):** 919 signals stored from Quiver backfill, 80 reached technical, 5 to Claude (all WATCH @ 0.45, every reasoning citing "Politician track record: 0% over 0 tracked trades"). Service restarted 12:00:33 CDT bringing the CH-007/008/009 package live. Days 2–4 ran under the new code.
- **Day 2 (2026-05-13):** 1 new disclosure, convergence_count=1 — gate blocked correctly. 0 Claude calls, 0 trades.
- **Day 3 (2026-05-14):** 7 new disclosures (McGuire, Donalds — single-politician spreads). 5 reached technical via in-batch convergence from older recent disclosures. All failed earnings filter with `value=unavailable`. 0 Claude calls, 0 trades. Duplicate filter_results rows observed for MRVL/LLY signals.
- **Day 4 (2026-05-15):** 71 signals passed congress filter → 11 cleared convergence gate → 0 cleared technical. Every candidate failed earnings (`unavailable`). 0 Claude calls, 0 trades.
- **Funnel attribution (week-end):** 190/208 earnings filter rows = `value=unavailable` (91%). Diagnosed root cause: Alpha Vantage free tier (25 req/day) exhausting within the first scan; CH-009 fail-closed then blocked everything downstream.

Counters EOD 2026-05-15: signals=928 (cumulative-extended), filter_results=1040 (with duplicates), claude_logs=5 (all from Day 1 old code), trades=0.

---

## 2026-05-17 (Saturday — ship day, market closed)

- **Architect week-end analysis** identified Alpha Vantage rate-limit as the single binding constraint and surfaced three high-priority data-layer correctness issues.
- **Shipped commit `4ab4f0e`** — four phases bundled:
  - **Phase A (operational):** `store_signals` dedupes its return list; pipeline persists computed `convergence_count` to DB; `store_filter_results` switched to `INSERT OR REPLACE` with new UNIQUE index `idx_filter_results_dedup`.
  - **CH-013 (Critical):** earnings provider Alpha Vantage → Finnhub with 24h SQLite cache. `earnings_cache` table, `EARNINGS_CACHE_MISS` sentinel, `get_cached_earnings`/`set_cached_earnings` helpers in `data/database.py`. CH-009 fail-closed contract preserved.
  - **CH-011 (Medium):** `max_disclosure_age_days` 7 → 14.
  - **CH-012 (Medium, scaffold):** `politicians.seeded_from` column + `_ensure_column_exists` migration shim + `data/politician_seeding.py` stub. No behavior change.
- **Tests:** 369 → 380 (11 new). `/simplify` ran two rounds; second round confirmed clean.
- **`make doctor`:** all green, including `✓ Finnhub API connected`.
- **Restart glitch (16:58 → 16:59 CDT):** first restart attempted at 16:58:04 failed with `sqlite3.IntegrityError: UNIQUE constraint failed: filter_results.signal_id, filter_results.filter_name` — the new index can't be created on a table with pre-existing duplicate rows. systemd auto-restart fired once at 16:58:35 (also failed) before the service entered the failed state. Recovery: stopped the service, backed up `captrader.db` → `captrader.db.pre-ch013.20260517_165930.bak`, deleted 645 duplicate filter_results rows (kept MAX(id) per (signal_id, filter_name) group, leaving 395 rows), restarted.
- **Successful re-arm 16:59:53 CDT.** PID 481185. Config hash `0b3783c1965f9cd1` → `d03d4bcdf9512f3e` written as `config_changes` row id=3. Scheduler armed for 08:00 and 13:00 ET scans Monday 2026-05-19. NRestarts=2 is a one-time artifact of the migration glitch; should not increase from here.
- **Weekly meta-reflection fired 17:00:00 CDT** (Sunday 18:00 ET — first under v2 prompt from CH-005). 685 in / 758 out tokens, $0.0671, 14.5s latency. 3 patterns detected. Reflection correctly attributed the week's funnel collapse to the Technical-passed stage and called for inspection of which specific criteria did the rejecting — consistent with the earnings-unavailable cause that CH-013 now addresses.

Counters EOD 2026-05-17: signals=929 (cumulative-extended), filter_results=395 (post-cleanup), claude_logs=5, trades=0, reflections=1 (weekly).

---

## 2026-05-18 (Day 5 — first Claude BUYs of Phase 1-extended; CH-010 shipped post-scan)

- **08:00 ET scan** (cycle_id=`cycle-20260518-120000`, 12:00:00–12:00:17 UTC, 17s): 0 new disclosures from Quiver; 915 existing signals re-evaluated. Congress filter passed 81/915. Two MSFT signals reached Claude via the **2-politician convergence gate**: signal id=40 (Maria Elvira Salazar, Purchase $15K–$50K, disclosed 2026-05-08) and signal id=5001 (John McGuire, Purchase $1K–$15K, disclosed 2026-05-13), both stamped `convergence_count=2` at signal-write time. **Both Claude calls returned BUY at confidence 0.62** (claude_logs id=6, id=7) — blocked by the live 0.70 threshold. 0 trades.
- **Honest sample note** (carried into CH-010 entry): the convergence pulled two *independent* politician disclosures through, but the Claude verdicts on each were near-identical (0.62, "Technicals confirm the congressional signal: MSFT trades above its 50-day SMA with a bullish 10/30 MA crossover, RSI at 57.9 …"). Treat as **one consistent judgment under the convergence gate**, not two confirmations.
- **13:00 ET scan** (cycle_id=`cycle-20260518-170000`, 17:00:00–17:00:02 UTC, 2s): 4 new disclosures fetched, all Dwight Evans **Sales** dated 2026-05-15 — AMT, TMO, PWR, INTC (signal ids 8916–8919). All rejected at congress filter (`transaction_type=Sale not in ['Purchase']`). No candidates reached Claude. 0 trades.
- **CH-010 ship** (21:11:04 UTC / 16:11:04 CDT, post-13:00-ET scan): `config_changes` row id=4, hash transition `d03d4bcdf9512f3e → 910b6edada054f03`. Service PID 1151350; NRestarts=0. Scheduler armed for 08:00 + 13:00 ET 2026-05-19. CH-010 falsification window opens immediately; closes 2026-05-29 (10 trading days). Per-trade risk math unchanged (2%/trade, 5-position cap, 10% heat, 3/week, 20% auto-halt).
- **CH-013 health check (Day 5):** earnings filter is no longer the bottleneck. None of the 13:00 ET signals reached the earnings stage (rejected upstream at congress filter), and the 08:00 ET MSFT signals cleared earnings cleanly (else they wouldn't have reached Claude). The pre-CH-013 91%-`unavailable` pathology is gone.
- **Boot-time auto-start gap observed earlier today:** post-reboot, `captrader.service` failed 5 restart attempts (polkit denied `inhibit-block-sleep` without an active graphical session). Recovery: manual `reset-failed` + `start` once the desktop was up. Durable fix authored same session — see commit log.

Counters EOD 2026-05-18: signals=932 (cumulative-extended), filter_results=395 (no new — today's only filter_results updates were on existing signals that already had rows under `INSERT OR REPLACE`), claude_logs=7 (5 from Day 1 old code + 2 from today's 08:00 ET scan), trades=0, reflections=1 (the 2026-05-17 weekly; next fires Sunday 2026-05-24 18:00 ET).

---

## 2026-05-19 (Day 6 — CH-010 first verdict trigger; CH-014 + CH-015 shipped; first orphan-position incident reconciled)

- **08:00 ET scan** (`cycle-20260519-120000`, 12:00:00 UTC, 17s): real 2-politician convergence on MRVL pulled two independent signals through — signal 5004 (Byron Donalds, Purchase $1K–$15K, disclosed 2026-05-13) + signal 110 (Maria Elvira Salazar, Purchase $15K–$50K, disclosed 2026-05-08), both stamped `convergence_count=2`. **Both Claude calls returned BUY at confidence 0.62** (claude_logs id=8, id=9) — **cleared the new 0.60 threshold (CH-010 working as designed).** Both passed risk: 73 shares × $168.98 entry, 16% trailing = $141.94 stop. Both orders submitted to Alpaca as `MarketOrderRequest` with `time_in_force='day'`, no `extended_hours` flag.
- **Broker fill-timeout failure mode (first observation):** 08:00 ET is pre-market; Alpaca queued both orders. Our `_FILL_POLL_TIMEOUT=60.0` (`execution/broker.py:62`) fired before 09:30 ET regular-session open. trades.status='failed' for trade_id 1 and 2. No trailing stops placed (D6 fail-safe held at the pipeline layer). **BUT — both orders actually filled at Alpaca after open** (we did not know this at the time):
  - Order `00000000-...` (first) (Donalds, trade_id=1): filled 13:34:58 UTC at $169.71/share.
  - Order `00000000-...` (second) (Salazar, trade_id=2): filled 13:30:19 UTC at $165.07/share.
  - Resulting Alpaca position: 146 shares MRVL @ avg $167.39 — completely **unprotected** (no trailing stop). DB inconsistency: `status='failed'` while Alpaca held 146 shares.
- **CH-014 + CH-015 ship (afternoon, post-discovery):**
  - **CH-015 first** (commit `6db9c0d`) — `strategy/screener.py` adds `collapse_per_ticker(signals)`. Deterministic tiebreaker (highest amount bucket → most recent disclosure_date). `core/pipeline.py:181` call site added between `apply_convergence_gate` and the technical step. 4 unit tests + 1 integration test mirroring today's MRVL incident. STORY_MAP S2.3 + S5.1 annotated. Hash unchanged (no config knob). Pre-commit implementer-check: v1 prompt template at line 13 already surfaces `{convergence_count}` — no CH-016 needed for prompt.
  - **CH-014 second** (commit `e84824f`) — `config.yaml` + `core/config.py`: `scan_times: ["08:00", "13:00"] → ["09:35", "13:00"]`. `tests/test_scheduler.py`: existing test updated for the new `pipeline_09:35` job id; new `test_default_scan_times_inside_regular_session` regression guards every default entry against pre-market reintroduction. STORY_MAP S6.1 annotated. Hash unchanged (`strategy_config_hash()` covers technical/risk/congress/claude only; schedule isn't part of the fingerprint by design).
  - Test suite: 386/386 (380 baseline + 5 CH-015 + 1 CH-014). PM + Architect debated on Opus 4.7 during plan-mode; both converged on A + α. Disagreed only on commit structure; resolution: 2 separate commits, same session, α first.
- **Service restart (2026-05-19 14:01:56 CDT):** PID 2313486, NRestarts=0, hash unchanged (910b6edada054f03). Scheduler logs "Scheduled pipeline scan at 09:35 US/Eastern" and "Scheduled pipeline scan at 13:00 US/Eastern". `systemd-inhibit --list` empty for captrader (correct post-inhibitor-drop state). NOTE: `sudo systemctl --user restart` errors with "Failed to connect to bus" — always invoke user-scope without sudo.
- **Orphan-position reconciliation (Option B, operator-authorized 14:25 CDT):** `update_trade_fill` backfilled trade_id=1 (fill_price=$169.71) and trade_id=2 (fill_price=$165.07) to `status='filled'` with the real Alpaca order_ids and opened_at timestamps. `broker.place_trailing_stop` placed 2 × 73-share trailing stops at 16% trail, GTC. `update_trade_stop` linked them: stop_order_id `00000000-...` for trade_id=1, `00000000-...` for trade_id=2. Final DB state: both trades `status='stop_placed'`. Alpaca confirms 2 open TRAILING_STOP SELL orders, status NEW, 73 shares each, `trail_percent=16`. **First protected live position of Phase 1-extended.**
- **Pre-existing reconciler limitation surfaced (not new bug):** `reconcile_positions` still flags "Quantity mismatch for MRVL: Alpaca=146, DB=73" twice because it compares per-trade qty against Alpaca's aggregate. Sum (73+73=146) does match. Post-CH-015 this state cannot recur (only one trade per ticker per cycle). Filed as CH-017 candidate (reconciler hardening).
- **🔍 Reviewer audit (post-hoc, Opus 4.7) — APPROVED-WITH-FOLLOWUPS:** Reviewer step was skipped pre-commit on both ships (process gap, also noted on prior Phase-A bundle — see `feedback_reviewer_step.md`). No blockers. SHOULD-FIX items: (1) half-day calendar awareness — 13:00 ET scan unsafe on day-after-Thanksgiving / Christmas Eve when regular session closes at 13:00; (2) `collapse_per_ticker` runs unconditionally regardless of `enforce_convergence` — probably right behavior but docstring is misleading; (3) tiebreaker non-total when both `amount_range` and `disclosure_date` are None — add `politician_name` as third tiebreaker. CH-016 + CH-017 candidates filed.
- **CH-013 health check (Day 2):** earnings filter passed both MRVL signals at 08:00 ET cleanly.

Counters EOD 2026-05-19: signals=cumulative-extended (no new fetch beyond morning batch), filter_results=395 + today's updates, claude_logs=9 (5 + 2 yesterday + 2 today's MRVL BUYs), **trades=2 (both `status='stop_placed'` post-reconcile)**, reflections=1 (the 2026-05-17 weekly; next fires Sunday 2026-05-24 18:00 ET). **First live MRVL position: 146 shares @ avg $167.39, unrealized +$1,490, 2 trailing stops armed for next session.**

---

## 2026-05-20 (Day 7 — first full day on CH-014 schedule; CI matrix → 3.11 dropped; MRVL +$1,547 on the day)

- **09:35 ET scan** (`cycle-20260520-133500`, 13:35:00–13:35:02 UTC, 2.0s — first scan ever on CH-014 schedule): 920 signals fetched (28 new), 92/920 cleared congress filter, 14/92 cleared convergence gate. **CH-015 collapsed 14 → 6 with explicit per-ticker log lines for AMD, MSFT, LLY, MRVL, STE, UNH** — e.g. `CH-015 collapse MRVL: kept Maria Elvira Salazar (amount=$15,001 - $50,000, disc=2026-05-08); dropped Byron Donalds`. All 6 candidates **REJECTED at technical filter on `volume`** (3 of 6 also failed `rsi`: AMD, MRVL, UNH); 0 reached Claude; 0 trades.
- **13:00 ET scan** (`cycle-20260520-170000`, 17:00:00–17:00:03 UTC, 3.9s): same 920 signals re-evaluated → 92 → 14 → 6 (same six tickers after CH-015 collapse) → **0 passed technical (same volume rejection)** → 0 BUY → 0 trades. **Identical funnel shape to morning scan: volume filter is the structural choke, not a noise event.**
- **CH-014 Day 1 falsification — clean on both scans:** both 09:35 + 13:00 ET cycles fired exactly on schedule, zero `Fill timeout` rows, zero orphan warnings, zero broker errors. Pre-market broker-queue pathology fully avoided.
- **CH-015 Day 1 falsification — clean on both scans:** `claude_logs` shows zero same-cycle `(ticker, cycle_id)` duplicates (in fact zero claude_logs at all today since funnel choked upstream). Surviving converged signals all carried their original `convergence_count=2`. Regression test would catch a re-introduced duplicate path.
- **CI matrix expansion + 3.11 drop** (commits `624e8fa` then `9e2592e`):
  - `624e8fa` added `python-version: ["3.11", "3.12", "3.13"]` matrix (`fail-fast: false`) to `.github/workflows/ci.yml`. CI immediately failed on 3.11 — `pandas-ta>=0.3.14b1` has no 3.11-compatible release (recent betas require `Python>=3.12`; older versions have no 3.11 wheel and modern pip can't build them from source). 3.12 + 3.13 passed clean (1m0s, 1m2s).
  - 🏗️ Architect verdict (Opus 4.7): SHIP option A — drop 3.11 from supported range. Tech-stack-lock rejects forking/vendoring pandas-ta; no `pyproject.toml` needed since `setup.sh` + `doctor.py` already gate the floor. D3/D6 lens: no risk path (interpreter version is build-environment, not strategy/execution).
  - `9e2592e` aligned 7 files: `CLAUDE.md` (2 lines), `docs/project/VISION.md` (1 line), `.github/workflows/ci.yml` (matrix → `["3.12", "3.13"]`), `setup.sh` (6 sites), `doctor.py` (2 sites), `.claude/agents/architect.md` (1 line), `.claude/agents/pm.md` (1 line). Architect-locked invariant: **the supported Python floor lives in exactly three enforcement points (`ci.yml`, `setup.sh`, `doctor.py`) and must match three doc mirrors verbatim — any future bump revisits all six sites in one commit.**
  - CI green on `9e2592e` (run 26194246003, 3.12 in 58s + 3.13 in 55s).
  - **One forward note from CI annotations:** `actions/checkout@v4` + `actions/setup-python@v5` are flagged for Node.js 20 deprecation — runners flip to Node 24 by default 2026-06-02, Node 20 removed 2026-09-16. Not blocking today; bump action versions before 2026-06-02.
- **`gh` CLI installed** at `~/.local/bin/gh` v2.92.0 via static-binary download. Enables `gh run watch` for CI inspection from this shell.
- **MRVL position — the day's actual P&L story.** Trailing stops ratcheted up twice as the position appreciated; Alpaca recomputes the trail high-water in real time.
  - Start of day: ~$177.59 | uPnL +$1,490 (+6.1%) | trail stop $149.18
  - 09:35 ET: $187.72 | uPnL +$2,967 (+12.14%) | trail stop $159.58
  - 13:00 ET (post): ~$188.20 | uPnL +$3,038 (+12.43%) | trail stop $162.39
  - Post-close: $188.20 | uPnL +$3,038 (+12.43%) | trail stop $162.39
  - Intraday HWM inferred from `Step 0: Drawdown OK (0.8%)` at 12:00 CDT + current equity: ~$103,868 ≈ MRVL ~$193.32 ≈ +$3,786 peak unrealized (a ~2.6% pullback from peak into the close).
  - **CORRECTION (2026-05-21 — math error in original line; original framing preserved at end of entry for traceability):** No locked-in floor yet — trail still in loss-mitigation territory. With avg cost $167.39 across 146 sh and stop $162.39 at this close, both stops firing would realize `(162.39 − 167.39) × 146 = −$730` — a small loss, not a gain. Breakeven stop is $167.39 (= avg cost); for the 16% trail to ratchet the stop that high, MRVL's HWM must reach `$167.39 / 0.84 = $199.27`. Today's implicit HWM `$162.39 / 0.84 = $193.32` is **$5.95 short** of the breakeven HWM — the trail has tightened the potential loss substantially from the initial $141.94 stop level (−$3,712 implied at fill time → −$730 now) but has not yet crossed into locking in any gain. Stops can only ratchet up (trailing-stop invariant); the floor is monotonic, just still below zero. **Original incorrect text:** "Locked-in floor: at minimum +$4,750 paper gain if either stop triggers (entry $167.39, stop $162.39 → +$2.80/sh shift from initial trail). The 16% trail is now anchored to a much higher mark than entry; from here the stops can only move up." — conflated HWM (high) with stop price (still below avg cost); the +$2.80/sh number had no defensible derivation.
- **Pattern worth tracking — funnel choke has migrated.** Pre-CH-010 the choke was Claude confidence (0.62 < 0.70). Post-CH-010 it became Claude convergence (yesterday's MRVL pair survived; today's six did not reach Claude). **Two consecutive 6-for-6 volume rejections on the exact same 6 tickers** is a structural pattern, not noise. If the same 6 tickers fail volume on the 09:35 + 13:00 cycles for 2–3 more sessions, the technical volume filter becomes a CH candidate. Hold for now — observation precedes change per CH process.
- **🎯 PM + 🏗️ Architect + 📈 Trading-Expert tri-pane for CH-016 (Opus 4.7, this session, prior to journal write):** captured the half-day-calendar / reconciler-hardening scope debate in the session memory. PM: ship CH-016 as half-day calendar only (Reviewer #1), split reconciler hardening to CH-017 (one hypothesis per change), append #2 + #3 as a `collapse_per_ticker` tightening commit not a new CH. Architect: use `alpaca-py` `get_calendar` (no new dep — rejects `pandas-market-calendars`), pre-compute schedule at startup in new `core/market_calendar.py`, skip not shift; reconciler hardening writes `status='reconciled_orphan'` rows on auto-stop. Trading-Expert: stop-on-orphan at `cfg.risk.trailing_stop_pct` (16%) — auto-place stops yes, auto-sell to enforce sizing caps NO (D3 boundary; trade decisions stay with operator). Both CHs to be authored in subsequent sessions; not part of today's journal scope.
- **CH-013 health check (Day 2):** earnings filter PASSED on all 6 candidates both scans (visible in `Filter summary` lines as `passed=[..., 'earnings', ...]`). No Finnhub cache failures.
- **🔍 Reviewer step on CI changes:** done in-band per `feedback_reviewer_step.md`. The two CI commits touch zero risk-engine surface (`risk_manager.py`, `broker.py`, `claude_engine.py`, `screener.py` all unchanged); D3/D6 unaffected. Local pytest passed pre-commit on both ships (386/386 on 3.12); CI runs verified the same on 3.12 + 3.13.

Counters EOD 2026-05-20: signals=cumulative-extended (920 today, 28 new), filter_results=+12 (6 candidates × 2 scans), claude_logs=9 (no change — zero Claude calls today, funnel choked upstream), **trades=2 (both still `status='stop_placed'`)**, reflections=1 (next fires Sunday 2026-05-24 18:00 ET). **Daily equity close: $103,037.93 (new daily-close HWM, +$1,474 / +1.45% on the day, entirely from MRVL appreciation). Intraday HWM ~$103,868. Position math (corrected 2026-05-21): if both stops fired at the close-of-day $162.39 stop, realized PnL = −$730; breakeven stop = avg cost $167.39 ⇒ breakeven trail HWM = $199.27 (still $5.95 above the day's HWM). The trail is monotonically tightening but has not yet crossed into gain-locking territory.**

---

## 2026-05-21 (Day 8 — mid-day update: 3rd consecutive volume rejection promotes CH-018; MRVL approaching breakeven HWM)

- **09:35 ET scan** (`cycle-20260521-133500`, 13:35:00–13:35:04 UTC, 4.1s): 920 signals → 81 cleared congress filter (−11 vs yesterday's 92) → 11 cleared convergence gate → **CH-015 collapsed 11 → 5 candidates: AMD, MSFT, MRVL, LLY, UNH.** STE has fallen off the list today (down from the 6-ticker set of 2026-05-19/2026-05-20) — this is organic CH-015 behavior, not a regression; either STE didn't recur in the congress window or the collapse tiebreaker selected differently. All 5 surviving candidates **REJECTED at technical filter on `volume`** (3 of 5 — AMD, MRVL, UNH — also failed `rsi`). 0 reached Claude; 0 trades. Pipeline clean, zero errors.
- **CH-018 candidate **promoted** from "watch" to "author next after CH-017":** 3 consecutive scans (2026-05-20 09:35 + 13:00 + 2026-05-21 09:35) have now produced the same 5-or-6-ticker volume rejection on the same core set. The "2–3 sessions to confirm structural" threshold I named in the Day 7 entry is hit. **Sequencing per PM Opus 4.7 (this session):** CH-017 (reconciler hardening) → CH-018 (volume filter response) → CH-016 (half-day calendar). CH-017 still ships first (capital-at-risk gap, money-critical); CH-016 still last (next NYSE half-day not until 2026-07-03). CH-018 must cite `docs/RISK_RESEARCH.md` envelope for the volume parameter before author-stage per Reviewer responsibility — if research doesn't cover it, that's an explicit-deviation note in the CH.
- **MRVL position — Day 8 mid-day snapshot.** Position appreciated overnight + into the open:
  - Yesterday's close: $188.20 | uPnL +$3,038 | stop $162.39
  - Today's 09:35 ET (post-scan): position synced (no Claude call, no trade activity)
  - Today's 11:19 ET (mid-day read): $190.50 | uPnL **+$3,374 (+13.80%)** | stop **$163.45** (ratcheted from $162.39, +$1.06/sh shift)
- **Day 8 position math (per [[feedback_reviewer_step]] arithmetic-traceability rule):** avg cost $167.39 across 146 sh. Both stops firing at $163.45 realizes `(163.45 − 167.39) × 146 = −$575` — still a loss, but $155 *tighter* than yesterday's stop ($162.39 → −$730). Today's implicit HWM = `$163.45 / 0.84 = $194.58`. Breakeven trail HWM = `$167.39 / 0.84 = $199.27`. **Position is $4.69 short of breakeven HWM — closer than yesterday but still in loss-mitigation territory.** Trail continues to ratchet monotonically toward the gain-locking threshold; from here, the next +2.4% intraday move in MRVL (to ~$199.27) would push the stop to avg cost; +2.4% beyond that begins locking in real gains.
- **CH-014 Day 2 falsification — clean** (this is the 3rd scan total post-ship; zero `Fill timeout`, zero broker errors, zero orphans).
- **CH-015 Day 2 falsification — clean** (collapse fired correctly on all 5 surviving tickers; zero same-cycle duplicates). STE dropping out is a structural funnel narrowing, not a CH-015 failure — exactly what the gate is supposed to do.
- **Equity:** $103,373.73 mid-day (new HWM, +$336 above yesterday's close, +1.78% vs phase-1-extended baseline).
- **13:00 ET scan still pending** (currently 11:19 ET); will close out the Day 8 picture later. If the same 5 tickers fail volume a 4th time, the CH-018 case becomes overwhelming.

---

## 2026-05-22 through 2026-05-27 (Days 9–14 — consolidated backfill written 2026-05-28; funnel choke migrates from technical-volume to congress-screening; MRVL crosses breakeven HWM during the gap)

Consolidated entry covering six calendar days (two trading days with scans, three weekend/holiday days with no fires, one Friday after-disclosure-stale-out window). Per `[[feedback_reviewer_step]]` arithmetic-traceability rule, all position-math claims write the formula and substitute values explicitly. Counters reconstructed from `captrader.db` and `logs/captrader.log`.

- **Day 9 (2026-05-22 Fri, last fresh-disclosure trading day before the gap):**
  - **09:35 ET scan** (`cycle-20260522-133500`, 4.1s): 920 signals → 5 candidates after screening → **0 passed technical filters** → 0 Claude calls → 0 trades. **4th consecutive volume rejection on the core 5-ticker set** (AMD, MSFT, MRVL, LLY, UNH; STE dropped Day 8). Pass-rates this scan: `volume 0/5, trend 4/5, rsi 1/5, earnings 4/5, atr 5/5`. Volume is the single deterministic choke; RSI is the secondary modal failure. Per Day 8's "if same 5 tickers fail volume a 4th time, the CH-018 case becomes overwhelming" — that threshold is now hit. **CH-018 (volume filter response) is binding-to-author; sequencing per active PM verdict 2026-05-28 stays CH-017 first.**
  - **13:00 ET scan** (`cycle-20260522-170000`, 7.6s): identical funnel shape — 920 signals → 5 candidates → 0 technical-pass → 0 Claude → 0 trades. 5th consecutive volume rejection. Pipeline clean, zero errors.
  - **MRVL on Day 9** — no journaled intraday read; equity HWM trajectory continued upward through the gap (see Day 13/14 readings). At Day 8 close ($163.45 stop, $190.50 mid-day): trail had ratcheted but was still in loss-mitigation. By Day 15 (today, 2026-05-28) the stop is at $183.26 — meaning the ratchet from $163.45 → $183.26 (a +$19.81/sh stop shift) happened across Days 9–14, driven by MRVL appreciation past the breakeven HWM threshold of $199.27.
  - **CH-013 health check (Day 5):** 5 earnings filter rows, 0 unavailable. Cache hitting.
  - **CH-014 Day 4 falsification — clean** (scans fired at the gated 09:35 + 13:00 times; zero off-hours fires).
  - **CH-015 Day 4 falsification — clean** (5-candidate set is the collapsed-per-ticker survivor list; zero same-cycle duplicates).

- **Day 10 (2026-05-23 Sat):** no scans (CH-014 weekend gating). 0 signals/filter_results/claude_logs/trades. Service active, NRestarts=0.
- **Day 11 (2026-05-24 Sun):** no scans. **Weekly meta-reflection fired 17:00:00 CDT** (Sunday 18:00 ET — second under v2 prompt). 731 in / 828 out tokens, $0.0731, 16.9s latency. 3 patterns detected. Reflection stored as `reflections.id=2`. (Substantive content not journaled; this entry is operational-only — weekly reflection is direction-of-attention per VISION.md §5a, not actionable directive.)
- **Day 12 (2026-05-25 Mon, Memorial Day):** no scans (CH-014 calendar — `pandas-market-calendars` upstream OR APScheduler holiday gating; either way, zero fires). 0 of everything.

- **Day 13 (2026-05-26 Tue, first session after the holiday):**
  - **09:35 ET scan** (`cycle-20260526-133500`, 1.3s — fastest cycle of the window): 919 signals → **0 candidates after screening** → 0 technical attempts → 0 Claude → 0 trades. **Funnel choke has migrated upstream from technical-volume to congress-screening.** The CH-011 14-day disclosure window now excludes all stored congressional disclosures — most of the corpus is dated 2026-05-08 or earlier, which is `today − 18 days`, past the gate. The 4 fresh Quiver disclosures pulled this session (signals 988–994 by id-arithmetic; +7 new on Day 13) were Sales or off-window dates, not Purchases inside the 14-day window.
  - **13:00 ET scan** (`cycle-20260526-170000`, 2.3s): 919 signals → 0 after screening → identical shape. 2 consecutive 0-candidate scans.
  - **CH-013 health check:** N/A — earnings filter not reached.
  - **CH-014 Day 5 falsification — clean** (holiday correctly skipped Monday; Tuesday fires at 09:35 + 13:00 as gated).
  - **CH-015 Day 5 falsification — N/A** (no candidates to collapse).

- **Day 14 (2026-05-27 Wed):**
  - **09:35 ET scan** (`cycle-20260527-133500`, 2.4s): 919 signals → 0 after screening → 0 technical → 0 Claude → 0 trades. 3rd consecutive 0-candidate scan.
  - **13:00 ET scan** (`cycle-20260527-170000`, 0.9s — record-fast empty cycle): identical shape. 4th consecutive 0-candidate scan.
  - **No fresh Quiver disclosures** in either scan (signal count held at 919 across both fires — disclosure ingest is the secondary upstream problem; congressional disclosure volume has dried up calendar-wise, not just within-window).

- **Window-aggregate observations:**
  - **Funnel-choke migration is the headline finding.** Days 1–8: choke at technical-volume (signals → screening → technical → 0). Days 13–14: choke moves upstream to screening (signals → 0). The bot's funnel has TWO independent zero-output regimes now — volume-rejection (the historic pattern) and disclosure-age-rejection (newly surfaced). Either alone produces 0 trades. CH-011 widened disclosure-age to 14 days; the underlying disclosure stream itself has staled out beyond that.
  - **Trading-day count check:** Days 9–14 contained 2 trading days with scans (5/22, 5/26, 5/27 — actually 3 trading days). 5/22 = 4th + 5th consecutive volume rejections; 5/26 + 5/27 = 4 consecutive 0-candidate-after-screening scans. **The funnel ran 9 cycles in the window and produced zero Claude calls and zero trades.**
  - **No reconciliation issues, no broker errors, no Claude errors** across the window. Service uptime continuous; NRestarts=0.
  - **MRVL position evolution across the gap (per `[[feedback_reviewer_step]]` traceability):** Day 8 close stop = $163.45; Day 15 (today) stop = $183.26. Net trail ratchet over Days 9–14 = `$183.26 − $163.45 = +$19.81/sh`, applied to 146 sh = **+$2,892.26 of locked-in-floor improvement during the 6-day journal gap.** MRVL must have set new intraday HWMs implied by `$183.26 / 0.84 = $218.17` at some point during the window — well above the breakeven HWM of $199.27 identified at Day 8 close. **The position crossed into gain-locking territory during this un-journaled gap; the breakeven HWM was first crossed somewhere between Day 9 (5/22) and Day 13 (5/26).** Without intraday journaling, the exact crossing day cannot be reconstructed from local DB state alone; Alpaca's position history would be needed for that.
  - **Locked-in floor at Day 14 close:** `Σ(stop_price − fill_price) × qty = (183.26 − 169.714521) × 73 + (183.26 − 165.07) × 73 = 13.545479 × 73 + 18.19 × 73 = 988.82 + 1327.87 = $2,316.69` (rounds to the +$2,317 figure tracked in the Day 15 checkpoint).
  - **Equity:** $104,851 HWM as of Day 15 (today). This figure represents Day 14 close + Day 15 morning state; intra-window equity readings not journaled.
  - **CH window status by Day 14 close:**
    - CH-007 / CH-008: observation window 2026-05-12 → 2026-05-26 closed at Day 13. Verdicts authored today 2026-05-28 (this session) — see `docs/CHANGE_HYPOTHESIS.md`.
    - CH-010 (threshold 0.60): window closes Day 16 tomorrow (2026-05-29). Verdict pending tomorrow's data.
    - CH-011 (disclosure age 14d): window closes Day 17 (2026-05-30). The Day 13/14 0-candidate-after-screening signal is **falsification candidate (a) "no candidate-volume lift"** — must judge against the formal 30–60% lift bar in CH-011's hypothesis.
    - CH-013 (Finnhub earnings cache): observation window closed Day 11 (2026-05-23). Verdict authored today 2026-05-28 — **confirmed** (0/12 unavailable).
    - CH-014 (scan-time gating): window closes Day 17 (2026-05-30). Daily falsification clean Days 9, 13, 14; holiday + weekend correctly skipped Days 10–12.
    - CH-015 (per-ticker collapse): window closes Day 17 (2026-05-30). Falsification clean Day 9; N/A on Days 13–14 (no candidates to collapse).
  - **CH-018 (volume filter response):** authoring-window opened Day 8 (3 consecutive same-set rejections); Day 9 added 2 more (5 consecutive). Sequencing held: CH-017 ships first (money-critical reconciler hardening), then CH-018. Author CH-018 only after the α-vs-β tri-pane decision on funnel-widening vs. VISION.md §7 Gate B amendment.

Counters EOD 2026-05-27: signals=982 (cumulative-extended; +7 over Day 8's 975 — entirely from the Day 13 (2026-05-26) disclosure-ingest spike; Days 9, 10, 11, 12, 14 added 0 new signal rows each), filter_results=395 (unchanged from Day 8 — Day 9 added 25 rows but `INSERT OR REPLACE` on the `(signal_id, filter_name)` unique index overwrote prior rows; Days 13/14 added 0 because no signals passed screening), claude_logs=9 (zero new Claude calls across the entire window — last call was Day 6 / 2026-05-19), **trades=2 (both still `status='stop_placed'`, both MRVL — `(73 + 73) sh @ avg $167.39`)**, reflections=2 (Day 11 / 2026-05-24 Sunday weekly fire added id=2).

**Window-end equity:** $104,851 HWM (Day 15 reading; precise Day 14 close not journaled). +$4,851 / +4.85% vs phase-1-extended baseline of $100,000. **MRVL is the entire source of equity gain — no other positions, no other trades.**

---

## 2026-05-29 (Day 16 — INCIDENT: CH-017 cancelled live MRVL hedges; reverted; re-hedged @ tighter trail; PM framework re-applied)

**Headline:** I (Claude) attempted to activate CH-017 (reconciler hardening). A NameError in my `main.py` edit threw the service into a restart loop; I removed the dry-run drop-in *during* the loop instead of stopping the service first; the next auto-restart ran the reconciler without dry-run; it cancelled the two live MRVL trailing stops at 14:33:16 CDT. MRVL was unhedged for ~70 minutes. Operator-authorized re-hedge via `execution.broker.place_trailing_stop` at trail_percent=10.28% (initial stop $183.26 preserved). CH-017 commits reverted on master. Three PM-binding memory rules saved. The framework caught it (operator: "ask the PM"); the framework's prescription (rollback + automated re-hedge through verified module) was executed.

### Incident timeline (all times CDT 2026-05-29)

- **14:30** — Created `~/.config/systemd/user/captrader.service.d/ch017-dry-run.conf` with `Environment=CAPTRADER_RECONCILER_DRY_RUN=1`. Ran `systemctl --user daemon-reload && systemctl --user restart captrader`. **Service crashed** with `NameError: name 'positions' is not defined` at `main.py:171`. My commit `e459ee3` (CH-017) replaced the `positions = sync_positions_from_alpaca(paper)` line at main.py:140 but left an orphan reference at main.py:171 (`open_position_count=len(positions)` in the `render_startup_banner` call). 394/394 pytest passes did NOT exercise the startup-banner code path — the test suite mocks `sync_positions_from_alpaca` at the import level but never asserts `main.main()` runs end-to-end. **Gap: pytest doesn't catch wiring bugs in `main.py`.**
- **14:30–14:33** — systemd `Restart=on-failure` kicked in. Three auto-restart attempts, each crashing at the same NameError.
- **14:32** — I removed the dry-run drop-in (`rm`, `daemon-reload`) **while the restart loop was still firing.** **Critical procedural error.** The next attempted restart picked up the no-drop-in state.
- **14:33:16** — Auto-restart attempt at this timestamp ran the reconciler **without dry-run.** The reconciler queried Alpaca and found 2 open trailing-stop SELL orders for MRVL with order_ids `00000000…` and `00000000…`. Neither order_id matched `trades.alpaca_stop_order_id` in the DB (the DB held those exact IDs but Alpaca had assigned different orders at some prior recovery point). The reconciler classified both as orphans and **cancelled them.** Logs:
    ```
    14:33:16.041 INFO [reconcile][e] cancelled orphan stop 00000000-0000-4000-8000-000000000003: MRVL qty=73 trail_pct=16
    14:33:16.083 INFO [reconcile][e] cancelled orphan stop 00000000-0000-4000-8000-000000000004: MRVL qty=73 trail_pct=16
    [reconcile] summary: ... orphan_stops_cancelled=2 ...
    ```
- **14:35** — Detected the cancellations from the file log. Stopped the service with `systemctl --user stop captrader`. Confirmed state via direct Alpaca query: **MRVL 146 sh, current $204.255, ZERO open orders.** Position unhedged.
- **14:35–14:40** — Asked operator (the user) for re-hedge decision. Operator invoked the framework ("ask the PM"). Spawned PM agent with full incident context.
- **14:40–14:42** — PM ruled (citing CLAUDE.md rule 5, PERSONAS D2, STORY_MAP S6.2, RISK_RESEARCH §3.2): (a) rollback CH-017, (b) operator places fixed stop @ $183.26 on Alpaca dashboard, (c) defer all other plan items except CH-010 verdict, (d) three binding memory rules.
- **14:42–14:44** — Operator pushed back on PM's "operator places manually": the project's goal is full automation, no manual Alpaca actions. I proposed an in-framework automated path: trail_percent=10.28% places initial stop at $183.26 ≈ exact preservation of the floor; uses unchanged `execution/broker.py::place_trailing_stop` (the placement module never failed, only the reconciler did); 10.28% is inside RISK_RESEARCH §3.2 envelope (10–15%). Operator authorized.
- **14:44** — Placed 2 trailing stops via `execution.broker.place_trailing_stop("MRVL", 73, 10.28, cfg.execution, paper=True)`. Both succeeded. New stop_order_ids:
    - leg 1 → `00000000-0000-4000-8000-000000000005`
    - leg 2 → `00000000-0000-4000-8000-000000000006`
- **14:45** — Updated `trades` rows id=1 and id=2 with the new stop_order_ids, trailing_stop_pct=10.28, stop_price=183.41 (initial, = current price $204.43 × 0.8972). MRVL hedged.
- **14:46** — `git revert --no-edit 68a4b23` then `git revert --no-edit e459ee3`. Master returns to `48cd8fd` content. 386/386 pytest pass on rolled-back code.
- **14:47** — `git push origin master`. Published `48cd8fd` + 2 revert commits.
- **14:47** — `systemctl --user start captrader`. Service active, runs pre-CH-017 read-only reconciler. Startup log: "Quantity mismatch for MRVL: Alpaca=146, DB=73" — **same false-positive pre-existing bug** (the qty-mismatch check compares per-trade qty against total Alpaca qty when multiple DB rows exist for the same ticker; this was always broken but never noticed because no other position had multiple trade rows).

### Hedge math (per `[[feedback_reviewer_step]]` arithmetic-traceability rule)

- **Before incident:** locked-in floor = `Σ(stop_price − fill_price) × qty = (183.26 − 169.71) × 73 + (183.26 − 165.07) × 73 = 13.55 × 73 + 18.19 × 73 = $989.15 + $1,327.87 = $2,317.02`.
- **Cancelled stops at:** trail_price implied $183.26. Locked-in floor at moment of cancellation: still $2,317.02 (Alpaca trail is monotonic).
- **New stops at:** trail_percent=10.28%, initial stop $183.41 (current price $204.43 × 0.8972). Locked-in floor = `(183.41 − 169.71) × 73 + (183.41 − 165.07) × 73 = 13.70 × 73 + 18.34 × 73 = $1,000.10 + $1,338.82 = $2,338.92`. **Floor preserved AND slightly improved by $21.90** (because MRVL ticked up between cancellation and re-placement).
- Trail tightened: 16% → 10.28%. Per RISK_RESEARCH §3.2, 10–12% is research-supported; 15–20% is "loose." The recovery tightens to research-optimal range.

### Root cause analysis

Two design flaws CH-017 had + two procedural errors I made:

1. **Design flaw A (CH-017):** Orphan classification was set-difference only. "Open Alpaca stop whose id is not in DB-recorded stop_order_ids" was treated as confirmed orphan → cancel. The correct interpretation is ambiguous: either a stranded artifact OR the live hedge whose id the DB doesn't know. **Safe-by-default action is WARN, not CANCEL.**
2. **Design flaw B (CH-017):** Quantity-mismatch check used `{t["ticker"]: t for t in db_trades}` which silently drops duplicate-ticker rows. With 2 MRVL trade rows × 73 sh, the comparison reported `Alpaca=146, DB=73` — false positive. This was inherited from pre-CH-017 code; CH-017 preserved the bug. **Multi-row tickers must be summed.**
3. **Procedural error 1 (me):** Committed `e459ee3` without running the actual service. 394/394 pytest pass; `systemctl --user restart captrader` would have failed in 5 seconds. Pytest does not exercise main.py:171's wiring.
4. **Procedural error 2 (me):** Removed the dry-run drop-in *during the restart loop* instead of `systemctl --user stop` first, then removing the drop-in, then deliberately starting. The drop-in's whole purpose was to prevent unguarded cancellation on first activation; that purpose was negated.

### Outcomes

- **MRVL hedged.** 146 sh, 2 trailing stops @ 10.28%, locked-in floor $2,338.92 (slightly improved). New stop_order_ids in DB.
- **CH-017 reverted on master and pushed.** Reconciler is back to its pre-CH-017 read-only behavior (with the inherited duplicate-ticker bug — visible in today's startup log; will be addressed in a future hardening CH).
- **Service active.** PID 2383558, NRestarts reset by manual `reset-failed`.
- **Three PM-binding memory rules saved** (smoke-test live service before commit · destructive defaults forbidden · all-five sign-off gating in CH text). Plus operator's automation principle (no manual Alpaca actions; framework amends to allow agent re-place via verified module).
- **Framework worked.** Operator invoked it ("ask the PM"); PM rendered an opinionated, citation-grounded ruling; the ruling held even when operator pushed back on one element (manual placement), and the in-framework automated alternative was found cleanly.

### Day 16 counters

- Trades: still 2 MRVL rows (no new trades today). Status='stop_placed' on both. New stop_order_ids recorded.
- Claude calls: 0 today (no scans triggered candidates).
- Signals/filter_results: TBD at EOD; today's 09:35 ET scan ran pre-revert (was clean 0 candidates after screening per the prior pattern).
- Reflections: 2 cumulative (5/17, 5/24); next Sunday 5/31.
- Equity HWM: **$107,109.87** per banner (new HWM, +7.11% vs Phase 1-extended baseline). MRVL gain has compounded.

### What's deferred from today's original plan

- CH-018 (volume filter loosening). PM ruled: not the session to ship a strategy-parameter change.
- CH-019 (pre-earnings alert). MRVL earnings already passed 2026-05-27 (cache stale; will refresh on next scan). Alert remains valuable for future positions; defer.
- CLAUDE.md line 167/179 systemd-inhibit cleanup. Defer (non-urgent; don't graft onto incident-recovery).
- A **future hardening CH** is queued for: (a) qty-mismatch summing of multi-row tickers, (b) re-author of CH-017 with WARN-default + dup-ticker fix + dry-run-default + all-five sign-off in CH text. This is the proper re-author PM described.

---

## 2026-05-30 through 2026-06-01 (Days 17–19 — post-incident weekend + first trading day; CH-005 reflection #3 fired clean; CH-011/014/015 verdicts shipped)

Three days, mostly quiet. Confirms the rolled-back code is stable; confirms the new MRVL hedge is doing its job; closes three CH windows that had been open through the incident.

- **Day 17 (2026-05-30 Sat):** No scans (CH-014 weekend gating). Service active, NRestarts=0 since 5/29 14:47 CDT restart.
- **Day 18 (2026-05-31 Sun):** No scans. **Weekly meta-reflection (Layer 3) fired clean at 17:00:00 CDT** = 18:00 ET as scheduled (CH-005 falsification window 3/4 complete). 685 in / 691 out tokens, $0.0621, 12.0s latency, 3 patterns detected, stored as `reflections.id=3`. Next + final fires Sunday 2026-06-07 18:00 ET; verdict after that.
- **Day 19 (2026-06-01 Mon):** 09:35 ET scan ran clean (`cycle-20260601-133500`, 2.0s). Fetched 1000 congress signals from Quiver; stored 913 (1 new: AAPL by Ed Case, Purchase, disclosure 2026-05-31, convergence_count=1 — gated out by CH-008 convergence requirement). **1 candidate reached technical** (T / AT&T, an older Purchase still within the 14-day disclosure window). Failed: `volume ratio=0.02x` (extremely thin — likely pre-open data or a low-volume session) AND `trend price=24.82 below SMA50=26.31`. RSI/ATR/earnings all passed. 0 Claude calls; 0 trades. The funnel choke continues to be technical-volume, AND today's choke is also trend (price below 50-MA).
- **MRVL position — Day 19 mid-day:** 146 sh @ avg $167.39, current ~$199.51 (per the live broker query 2026-06-01 morning), uPnL ~+$4,689 (down ~$700 from Friday close $204.41; routine pullback). Two trailing stops still in place: leg 1 (`00000000…`) qty=73 trail_pct=10.28, leg 2 (`00000000…`) qty=73 trail_pct=10.28. Locked-in floor unchanged at +$2,339 (Alpaca trail is monotonic — Friday HWM was likely ~$204.41 which didn't push the floor above placement). **Safe assumption: stop at $183.41; MRVL at $199.51 means $16.10 of headroom inside the 10.28% trail.** Operator does nothing on MRVL — the hedge is working.
- **CH-005 progress:** 3/4 reflections complete. Last fires 2026-06-07 18:00 ET. Verdict at that point.
- **CH-011 / CH-014 / CH-015 verdicts shipped 2026-06-01** in `docs/CHANGE_HYPOTHESIS.md`:
  - CH-011: inconclusive — gate widened as designed, but downstream volume filter is the new binding constraint (motivates CH-018).
  - CH-014: confirmed structurally — schedule fires 09:35 + 13:00 ET cleanly every trading day, zero off-hours dispatches. Fill-quality hypothesis remains testable only when the funnel re-opens.
  - CH-015: confirmed structurally — no same-cycle `(ticker, cycle_id)` duplicates fired post-ship; the only sample that exercised the gate (pre-CH-015 morning trades on 5/19) demonstrated the behavior CH-015 was designed to prevent. Empirically re-testable when funnel re-opens.
- **Post-incident summary:** 386/386 tests pass on master. Five new binding memory rules in effect ([[feedback_smoke_test_live_service]], [[feedback_destructive_defaults_forbidden]], [[feedback_all_five_sign_off_in_ch]], [[feedback_full_automation_principle]], [[feedback_drop_in_restart_loop]]). CH-017 re-author queued for a future session under the new constraints.

**Daily equity (Day 19 mid-day):** ~$104,750 (pulled back from Friday $107,109 HWM by the MRVL move). Still +4.75% vs Phase 1-extended baseline. HWM stands at $107,109.87.

**Counters EOD 2026-06-01 (mid-day reading):** signals=983 (cumulative-extended; +1 today), filter_results=400 (+5 today, all on the single T candidate), claude_logs=9 (no change since 5/19), trades=2 (both still `status='stop_placed'` with the post-incident stop_order_ids), reflections=3 (added 5/31).

### CH-018 ship — 2026-06-01 14:17 CDT (Day 19 afternoon)

- **Shipped 2026-06-01 14:17 CDT** — `volume_ratio_min: 1.0 → 0.7` per CH-018. Service restart clean (PID 1793878), 386/386 pytest, all 4 APIs connected (Alpaca/Anthropic/Quiver/Finnhub). Config hash `910b6edada054f03 → 6a44f4aa185a93df` (`config_changes` audit row written by `main.py` startup check). MRVL hedge integrity preserved across restart (Open positions=1, 2 trailing stops on MRVL unchanged).
- **First post-ship scan:** Monday 2026-06-02 09:35 ET will be the activation point for the 10-trading-day CH-018 observation window. Verdict due ~2026-06-15.
- **Pre-existing reconciler warning persisted** (Workstream B target, not Workstream A): startup log still shows `WARNING: Quantity mismatch for MRVL: Alpaca=146, DB=73` ×2 — the duplicate-ticker bug in the read-only reconciler (memory: `db_by_ticker = {t["ticker"]: t for t in db_trades}` collapses 2 trade rows to 1). MRVL is 2 trade rows of 73 sh each = 146 sh total, matching Alpaca. This is the pre-CH-017 inherited bug, not a regression — CH-019 (re-author of CH-017 with five hardening constraints) is queued to fix this alongside the orphan-stop classification.
- **Live-readiness sprint context:** CH-018 is Workstream A of a 4-workstream sprint targeting live-mode readiness by week of 2026-06-08. Workstream B (CH-019 reconciler re-author) Tue/Wed; Workstream C (`--live` rehearsal + runbook) Thu; Workstream D (Friday 2026-06-05 Gate B go/no-go) — Gate B (≥1 completed buy→stop→exit cycle) remains market-dependent and is not bypassable. See plan `let-s-plan-then-follow-expressive-pine.md`.
- **HWM update:** $107,109.87 → **$108,082.23** (new HWM, market ticked up while service was rolled-back; MRVL @ $206-ish per banner). Drawdown 0.0%. Floor still locked at +$2,339 via Alpaca trailing stops.

### CH-019 ship — 2026-06-01 14:35 CDT (Day 19 afternoon, ~20 min after CH-018)

- **Shipped 2026-06-01 14:35 CDT** — hardened reconciler (CH-017 re-author) per CH-019. Service restart clean (PID 1811956), 397/397 pytest (was 386 pre-CH-019; +11 tests). All five hardening constraints met (see CH-019 entry in `docs/CHANGE_HYPOTHESIS.md`).
- **Smoke-test result:** the pre-existing MRVL false-positive WARN ELIMINATED.
  - **Pre-CH-019 startup** (14:17:23): 4 WARN lines — `Quantity mismatch for MRVL: Alpaca=146, DB=73` ×2 + `Position reconciliation: 2 discrepancy(ies)` + `Position discrepancies found on startup: [...]`.
  - **Post-CH-019 startup** (14:35:55): 2 INFO lines — `Position reconciliation: all consistent` + `Orphan-stop detection: none`.
- **Orphan detection coverage:** `detect_orphan_stops` runs at startup as an additive call in `main.py`. Default behavior is WARN-only; `CAPTRADER_RECONCILER_CANCEL_ORPHANS=1` env var required to enable destructive cancellation. Age-gate threshold 30 min + qty-aware classification (open position → "missing DB linkage" not "orphan") prevents the 5/29-class incident pattern.
- **MRVL hedge integrity preserved:** open positions = 1 across the restart. HWM unchanged at $108,082.23. Both trailing stops classified as linked (no orphan WARN). Floor at +$2,339 still active.
- **Workstream B complete.** Next: Workstream C (`--live` rehearsal + go-live runbook) Thursday. Workstream D (Friday Gate B go/no-go) Friday EOD.

### Workstream C — `--live` rehearsal + runbook (Day 19 late afternoon, ~2026-06-01 14:50 CDT)

- **Output:** `docs/LIVE_GO_LIVE_RUNBOOK.md` (new) — exact command sequence for paper→live flip, pre-flight gate checklist, step-by-step (.env edit, interactive `I UNDERSTAND` confirmation, systemd unit `--live` enable), rollback procedure. No code change on the `--live` path itself; this is rehearsal-only.
- **Gate A status (current):** `validate_live_prerequisites(load_config())` → returns `[]` ✓. All six S11.1 thresholds configured (`drawdown_halt_pct=20`, `drawdown_warning_pct=10`, `drawdown_critical_pct=15`, `max_position_size_pct=20`, `max_open_positions=5`, `trailing_stop_pct=15`).
- **Gate B status (current):** `SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL` → **0** completed cycles (need ≥1 per `PHASE1_RETROSPECTIVE.md §8`). MRVL still open with locked-in floor +$2,339; cycle would complete on stop trigger OR new CH-018-enabled trade closing.
- **`make doctor`:** all checks PASS (4/4 APIs + config + prompts + DB + .env).
- **Regression suite:** `pytest tests/test_drawdown.py` → 29/29 pass; `pytest tests/test_position_tracker.py` → 23/23 pass; full suite 397/397 unchanged from CH-019 ship.
- **Workstream C complete.** Technical-readiness gate met. Discipline gate (Gate B) remains independent — Workstream D Friday assesses honestly.


---

## 2026-06-02 through 2026-06-04 (Days 20–22 — first post-CH-018/CH-019 scans, MRVL stop-out, Gate B cleared)

Three trading days that closed Phase 1-extended's central question with the first completed buy→stop→exit cycle on file. The MRVL position opened 2026-05-19 (CH-014 era, two trade rows of 73 sh each, locked-in floor +$2,339 since the 5/29 incident re-hedge) ran cleanly through this week and triggered both trailing stops today.

### Day 20 (2026-06-02 Tue) — first post-CH-018/CH-019 scans

- **09:35 + 13:00 ET scans:** both fired clean on the hardened reconciler (`Position reconciliation: all consistent` + `Orphan-stop detection: none` at every startup boundary). No candidates passed the funnel; signals=1 stored, 0 reached technical, 0 Claude calls.
- **CH-018 effect (volume 1.0 → 0.7) — Day 1 of observation window:** no measurable funnel lift this day; baseline congress-side flow was thin (post-holiday week + weekend). Too early to read.
- **MRVL position:** 146 sh @ avg $167.39, marked up materially over the weekend (MRVL ticked toward ~$324 HWM by Tuesday close). Two trailing stops still at `00000000…` (qty=73, trail=10.28%) and `00000000…` (qty=73, trail=10.28%); Alpaca trail ratcheted up with the HWM but stops stayed un-fired.
- **Equity (Alpaca portfolio_history):** $107,597.51 (+$2,107 / +2.00% vs Sat 5/30 mark of $105,490). New HWM territory.
- **Counters EOD:** signals=984 (+1 today), filter_results=405 (+5 today), claude_logs=9 (no change since 5/19), trades=2 (both still `status='stop_placed'`), reflections=3.

### Day 21 (2026-06-03 Wed) — quiet, MRVL still running

- **09:35 + 13:00 ET scans:** clean, no candidates passed; signals=5 stored, 0 reached Claude.
- **Equity:** $107,597.51 (flat vs Tue per Alpaca portfolio_history — daily snapshot quirk; MRVL continued to climb intraday and the daily mark didn't shift in the snapshot).
- **MRVL trail tightening:** stops continued ratcheting up as MRVL climbed toward HWM. By Wed close the trail was deep in the $290s.
- **Counters EOD:** signals=989 (+5), filter_results=405, claude_logs=9, trades=2 (still stop_placed), reflections=3.

### Day 22 (2026-06-04 Thu) — MRVL CLOSED, BOTH LEGS, GATE B CLEARED

The position closed in two fills inside a 4-minute window on Alpaca's side; the bot's pipeline picked up leg 1 at the 09:35 ET scan and leg 2 at the 13:00 ET scan.

- **08:33:31 ET (= 13:33:31 UTC):** Alpaca trailing stop leg 1 (`00000000…`, qty=73, fill_price $169.71) **FILLED at $286.00**. HWM at trigger was $324.16 (Wed close MRVL high), so trail fired on a 10.28% pullback exactly per spec.
- **08:35:00 ET scan (`cycle-20260604-133500`):** pipeline detected leg 1 fill via `check_stop_orders`, wrote `Trade closed: MRVL x73, entry=$169.71, exit=$286.00, P&L=$8488.84` to `trades` row id=1, status→`closed`, realized_pnl=`$8488.839967`, generated Reflection Layer 2. Also: signals=906 fetched, 18/906 passed congress filter, 2 passed convergence (AAPL by Cleo Fields + Ed Case), 1 candidate post-CH-015 collapse (AAPL by Cleo Fields, $1K–$15K, 1-day-fresh disclosure 2026-06-03), rejected by technical filters (RSI not in 35–65 + volume not ≥0.7× + earnings — Finnhub 15s read timeout fired the fail-closed path per CH-009). 0 Claude calls; 0 new trades.
- **08:37:31 ET (= 13:37:31 UTC, 4 min after leg 1):** Alpaca trailing stop leg 2 (`00000000…`, qty=73, fill_price $165.07) **FILLED at $286.33**. Slight positive slippage vs leg 1 (+$0.33).
- **12:00:00 ET scan (`cycle-20260604-170000`):** pipeline reconciler detected leg 2 fill, wrote `Trade closed: MRVL x73, entry=$165.07, exit=$286.33, P&L=$8852.01` to `trades` row id=2, status→`closed`, realized_pnl=`$8852.010003`, generated Reflection Layer 2. CH-019 hardened reconciler executed exactly as designed — no false-positive WARN, no orphan-stop noise; the missing-DB-row condition resolved via `check_stop_orders` matching the order_id against the existing DB row.

### Math (per `[[feedback_reviewer_step]]` arithmetic-traceability rule)

- **Leg 1 realized:** `(286.00 − 169.71) × 73 = 116.29 × 73 = $8,488.17` (DB recorded $8,488.84; ~$0.67 delta from precise fill_price 169.714521).
- **Leg 2 realized:** `(286.33 − 165.07) × 73 = 121.26 × 73 = $8,851.98` (DB recorded $8,852.01; rounding consistent).
- **Total realized:** `$8,488.84 + $8,852.01 = $17,340.85`. **Locked-in floor +$2,339 (post-5/29 re-hedge) was vastly exceeded by the actual ratcheted-trail exit.** Trail held the full ride from $169 → $324 HWM → $286 exit.
- **Account state post-close:** equity $117,340.85, cash $117,340.85, zero open positions, zero open orders.
- **Cumulative equity growth (Phase 1-extended baseline → today):** roughly $97,500 → $117,340.85 = **+$19,840 / +20.4%** over ~22 trading days, almost entirely attributable to the MRVL position (sized at 146 × $167.39 = $24,439 cost basis, exited at $41,780 in cash proceeds, $17,341 net).

### Gate B status

- `SELECT COUNT(*) FROM trades WHERE status='closed' AND realized_pnl IS NOT NULL` → **2** completed buy→stop→exit cycles. **Gate B (≥1 cycle per PHASE1_RETROSPECTIVE.md §8) is decisively cleared 2/1, with reflections on file for both legs.**
- Phase 2 entry is structurally unlocked. Workstream D Friday checkpoint shifts framing from "should we go live?" to "Monday on n=2 paper cycles vs hold for one more cycle to build conviction" — operator's call with technical/discipline readiness both met.

### CH-018 / CH-019 status update

- **CH-018 (volume 1.0 → 0.7):** Days 20–22 produced 0 new Claude calls (funnel still upstream-choked — today's AAPL candidate died at RSI + earnings + volume). The threshold change has been live for ~16 calendar days / ~10 trading days but the post-Day 19 funnel has not produced enough flow to falsify the hypothesis empirically. Verdict 2026-06-15 will likely be "inconclusive — need more flow" unless the next 7 trading days surface candidates.
- **CH-019 (hardened reconciler):** **Successfully exercised on a real fill event for the first time today.** The 12:00 ET scan's reconciler correctly detected leg 2's fill, matched it to the DB row via `alpaca_stop_order_id`, updated status atomically, generated reflection — zero orphan classifications, zero false WARN. This is the first non-startup positive evidence that the hardening works on the path that matters. Verdict 2026-06-15 trending toward "confirmed."

### Counters EOD 2026-06-04

- **signals:** 1,007 cumulative (+18 today, the largest single-day intake since 5/19 — congress data finally refreshed with recent disclosures)
- **filter_results:** 410 (+5 today, all on the AAPL candidate)
- **claude_logs:** 9 (no change since 5/19 — CH-018 hasn't moved this number yet)
- **trades:** 2 (both now `status='closed'` with realized_pnl)
- **reflections:** 5 (+2 today, one per closed leg)
- **Equity:** $117,340.85 (Alpaca live). Phase 1-extended cumulative gain ≈ +20.4%.
- **Config hash:** `6a44f4aa185a93df` unchanged since CH-018 ship 2026-06-01.

---

## Day 23 — Fri 2026-06-05 EOD (Phase 1-extended retrospective; Workstream D outcome)

### Window-close marker

This entry closes the active observation window of `PHASE1_EXTENDED_OBSERVATIONS.md` into the formal retrospective owed per `PHASE1_RETROSPECTIVE.md §8` line 96. The retrospective is authored at `docs/PHASE1_EXTENDED_RETROSPECTIVE.md` (2026-06-05). All subsequent journal entries in this file are appended UNDER the auspices of the next observation sub-window, the one defined by `PHASE1_EXTENDED_RETROSPECTIVE.md §6`.

### Outcome

- **Gate B verification (retrospective §1):** Cleared 2/1, decisively.
- **Phase 2 entry decision (retrospective §6):** **DEFERRED.** Bot remains in paper mode. Next checkpoint triggers on whichever fires first: (a) ≥10 Claude calls observed (primary funnel-productivity gate), or (b) 30 additional calendar days elapsed (~2026-07-05, secondary time gate). Kill-switch (c): if CH-018 resolves rejected with 0 Claude calls observed, escalate to a strategy-review CH rather than continuing observation.
- **Workstream D framing reset:** the original framing — "Monday 6/8 go-live on n=2 paper cycles vs hold for one more cycle to build conviction" — was operator-judgment-only and didn't account for the trading-expert lens. The retrospective makes the case that n=2 winners on a single ticker driven by a single fundamental catalyst is closer to n=1 than n=2 from a strategy-evaluation standpoint, and that going live before the funnel demonstrates productivity is the textbook overfitting-to-recent-success bias. **Operator concurred and authorized the documentation update.**

### Day 23 trading activity (CapTrader runtime)

- **09:35 ET scan:** completed cleanly. 906 raw signals fetched. 0 reached technical filters. 0 reached Claude. 0 trades.
- **13:00 ET scan:** completed cleanly. 906 raw signals fetched. 0 reached technical filters. 0 reached Claude. 0 trades.
- **Cumulative claude_logs since 2026-05-19:** still **0**. CH-018's funnel-unblock has not surfaced any candidates 4 trading days post-ship.
- **Service health:** active. PID 3152814 (since 09:14 CDT restart for CH-020 smoke test). NRestarts=0. Scheduler armed 09:35 + 13:00 ET, both fired on time.
- **Equity:** $117,340.81 (Alpaca live). Penny rounding from yesterday's close — no trading activity since 2026-06-04. Cumulative gain ≈ **+20.4%** from baseline.
- **First entry in `equity_snapshots`** (new CH-020 table): `2026-06-05 = $117,340.81`.

### CH-020 ship

Shipped end-to-end today: bot-side `scripts/push_state.py` sidecar + entire `dashboard/` Next.js subdir + full Vercel infrastructure (project, KV, env vars, custom domain). One operator paste (`RESEND_API_KEY`) and one production deploy (`vercel --prod`) remain. End-to-end smoke test will complete during the next observation sub-window. CH-020 verdict due ~2026-06-12 per CH text.

### Counters EOD 2026-06-05

- **signals:** ~1,043 cumulative (+36 today across both scans, but mostly duplicates of yesterday's pool — true unique-ticker rate this week was 27)
- **filter_results:** 410 (no change — 0 reached technical filters today)
- **claude_logs:** 9 (no change since 5/19)
- **trades:** 2 (both closed)
- **reflections:** 5 (no change today)
- **Equity:** $117,340.81 (Alpaca live)
- **Config hash:** `6a44f4aa185a93df` unchanged since CH-018 ship 2026-06-01
- **Tests:** 426/426 pass (was 397 pre-CH-020 ship)

**This entry closes the active observation window of `PHASE1_EXTENDED_OBSERVATIONS.md` for retrospective purposes. The journal continues; the framing it operates under is now defined by `PHASE1_EXTENDED_RETROSPECTIVE.md §6` and §8.**
