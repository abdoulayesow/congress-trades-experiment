# Phase 1-extended Mid-Window Checkpoint — 2026-05-28

**Window position:** Day 15 of Phase 1-extended (Phase 1 closed 2026-05-08). Not a window close — a deliberate mid-window assessment.
**Trigger:** 6-day gap in daily journaling (last entry 2026-05-21 Day 8 mid-day) prompted a step-back review of the bot's behavior against original intent.
**Audience:** operator + future-me, durably checked into the repo. Not for external consumption.

---

## Against original intent

CLAUDE.md frames the project as: "Self-hosted, Claude-powered stock trading bot that follows U.S. congressional trade disclosures, validates them against technical indicators, consults Claude for structured judgment, and executes swing trades with trailing stops through Alpaca."

### Engineering brief — delivered

The framework does what it was designed to do.

- **Service uptime:** 9+ days continuous (PID 2313486 since 2026-05-19 14:01:56 CDT), NRestarts=0, hash `910b6edada054f03` unchanged.
- **Pipeline integrity:** every scan since CH-014 ship (2026-05-19) has completed cleanly — zero `Fill timeout`, zero orphan warnings, zero broker errors across 10+ scans.
- **Defenses holding:** D1 (15 CHs through the falsification process), D3 (no VIP bypass, confirmed by Reviewer audits), D6 (Claude output is data, never command — held during the 2026-05-19 orphan-position incident).
- **CH discipline as real engineering practice:** the math-error correction commit (`c768b71` on 2026-05-21) demonstrated the process self-heals when followed. Two CHs (CH-010, CH-015) directly unlocked or hardened production behavior.

### Economic brief — not delivered

Phase 2 entry gates on **≥1 buy→stop→exit cycle AND ≥30 trades**. After 14 days of post-Phase-1 operation:

- **Trades:** 2 opened, 0 closed, 0 failed (Gate A: 0/1; Gate B: 2/30).
- **Pace:** ~0.14 trades/day. At this rate, Gate B takes ~7 more months.
- **Implicit design assumption:** the original Phase 1 spec implicitly assumed 2–5 trades/week, not ~1 trade/week.
- **Funnel choke:** the same 5-6 tickers fail the technical volume filter every scan. The bot is functioning but *barely trading*.

---

## What's working well

| # | Win | Evidence |
|---|-----|----------|
| 1 | Trailing-stop mechanics | MRVL position: stop ratcheted $141.94 → $159.58 → $162.39 → $163.45 → $165.26 → $183.26 over 9 days; Alpaca-server-side stops survived process restarts and a holiday weekend |
| 2 | CH-015 collapse doing real work | Prevents the 2026-05-19 MRVL incident from recurring — visible in every scan log |
| 3 | CH-014 schedule fix | Zero pre-market broker-timeout rows since 2026-05-19; CH-014 Day 9 falsification clean |
| 4 | Multi-agent loop catching what implementer misses | Architect found 4 files I'd missed in 3.11-drop audit; Trading-Expert vetoed auto-sell on orphan reconciliation as a D3 boundary |
| 5 | Position-math arithmetic-traceability rule | Codified after the Day 7 math error (`feedback_reviewer_step.md`); now in active use — see math block below |

---

## What's not working

### 1. Technical volume filter is structurally choking the funnel

**Evidence:** 7+ consecutive scans (2026-05-20 09:35 + 13:00, 2026-05-21 09:35 + 13:00, 2026-05-26 09:35 + 13:00, 2026-05-27 09:35 + 13:00, 2026-05-28 09:35) — same 5 core tickers (AMD, MSFT, MRVL, LLY, UNH; STE intermittent), 100% rejection on `volume`. **This is not noise — it's a calibration mismatch between the filter and the market regime actually showing up.** CH-018 promotion from "watch" to "author next" was justified on 2026-05-21 with 3 sessions of evidence; we're now at 7+. Authoring is overdue.

### 2. Selection concentration

Even with 920 signals/scan from Quiver, only ~5 unique tickers ever pass screening — the same 5 daily. The bot is effectively running a 5-ticker watchlist with congressional + technical confirmations, **which was not an explicit design choice**. Either we own this as a feature (sparse, conviction-driven sample) and stop pretending Gate B is reachable at scale, or we accept the strategy as specified doesn't generate enough qualifying setups to be a meaningful trading system.

### 3. Trailing stop wider than meaningful intraday moves

**MRVL math (per arithmetic-traceability rule):**
```
146 sh @ avg cost $167.39
Current price:    $200.62
Unrealized PnL:   +$4,851 (+19.85%)
Stop price:       $183.26
HWM (implicit):   $183.26 / 0.84 = $218.17

Locked-in if both stops fire:
  (183.26 − 167.39) × 146 = +$2,317

Peak-to-realized give-back:
  HWM-implied peak unrealized = (218.17 − 167.39) × 146 = +$7,414
  Current unrealized = +$4,851
  If stops fire at trail = +$2,317
  Give-back from peak = $7,414 − $2,317 = $5,097 (~69% of peak)
```

`RISK_RESEARCH.md` envelope cites 7–10% as swing-literature consensus; the 16% trail is 60% wider. The tradeoff was "avoid whipsaw" but on a winner this size we surrender ~69% of paper gain. Worth a CH to tighten.

### 4. Open positions blind to earnings

The earnings filter (CH-013 / Finnhub) blocks new BUYs near earnings but does nothing for *open* positions. On 2026-05-22 the filter flagged MRVL for earnings within lookahead — the open 146-sh MRVL position will ride through the event. Gap-down past stop = we eat the gap.

### 5. No exit logic beyond trail

No take-profit ladders, no time-based exits, no thesis-decay review. Once open, only the trailing stop closes a position. The MRVL position would benefit from a partial scale-out at +20% (which is here) and let the rest run.

### 6. Operator-in-the-loop discipline is the single point of failure

The 6-day journal gap (2026-05-22 → 2026-05-28), the three closed CH windows without verdicts (CH-013, CH-007/008, CH-010), the un-authored CH-017 + CH-018 — all are operator-loop work. The bot runs autonomously; the human-loop work doesn't.

### 7. No outbound notifications

Telegram channel paired but unused by the bot. Stops ratcheting, earnings approaching, HWM crossings — all silent until operator runs queries.

---

## Recommended improvements, ranked by ROI

| Priority | Change | Why | Effort | Type |
|---|---|---|---|---|
| 1 | **Author CH-018** — re-calibrate or replace volume filter | Funnel is dead until this is fixed. Gate B unreachable otherwise. | M (~1 session) | CH |
| 2 | **Author CH-017** — reconciler hardening | Closes active capital-at-risk gap; orphan auto-stop. Architect-spec'd. | M (~1 session) | CH |
| 3 | **Tighten trail 16% → 10%** as a CH | Per RISK_RESEARCH.md envelope; cuts give-back ~50%. Risk: whipsaws. | S (~30 min) | CH |
| 4 | **Outbound Telegram alerts** — stops ratchet, HWM cross, scan failures | Closes notification gap; channel already paired | M (~1 session) | Feature |
| 5 | **Pre-earnings exit alert for open positions** | MRVL ride-through is a known hazard; alert-only respects D3 | S (~30 min) | CH |
| 6 | **Funnel-stage rolling stats / dashboard** | Catch "choke migrated" patterns earlier | M-L | Feature |
| 7 | **Backfill journal + close CH windows** (CH-007/008/010/013) | Process hygiene; 0 LOC | S (~30 min) | Process |
| 8 | **Take-profit ladder on open positions** | MRVL at +20% would benefit from a partial scale-out | M | CH |

---

## The strategic question to surface

The thing Trading-Expert would push back hardest on if asked: **the 5-ticker concentration is not a bug — it's the actual strategy at current parameters.** Either:

- **Option α — own the concentration.** Accept that congressional convergence + technical screening produces a sparse 5-ticker watchlist, lower Gate B expectations from 30 trades to something realistic (e.g., 10 trades), and treat this as a high-conviction low-frequency system.
- **Option β — restore breadth.** Loosen filters (CH-018 volume, possibly RSI bounds), or reduce convergence requirement from 2 → 1 (with offsetting risk safeguards), to widen the funnel.

These are mutually exclusive strategy bets. The bot can run on either set of parameters; the question is which one matches what the operator *actually wants the system to be*. This is a phase-gate-level decision, not a CH-level decision. Worth a dedicated tri-pane (PM + Architect + Trading-Expert) before any of the CH-018/019/020 work begins.

---

## Operational snapshot at checkpoint (2026-05-28 09:51 ET)

- **Service:** active, PID 2313486, uptime 9d 19h, NRestarts=0
- **Open positions:** 1 ticker, 2 trades — MRVL 146 sh @ avg $167.39, current $200.62, uPnL +$4,851 (+19.85%)
- **Stops:** 2 × 73 sh trailing stops, 16%, GTC, status `new`, stop_price $183.26 (locked-in floor +$2,317)
- **Equity:** $104,850.52 (new Phase-1-extended HWM, +4.85% vs baseline $100,000)
- **Trades to date:** 2 (both `status='stop_placed'`)
- **Claude decisions to date:** 9 total (4 BUY / 5 WATCH), zero since 2026-05-19 — funnel choke is upstream of Claude
- **Active CH windows:**
  - CH-005 (4 weekly reflections from 2026-05-17): **2/4 fired clean** (5/17, 5/24)
  - CH-010 (closes 2026-05-29): Day 10 of 10 — close tomorrow with verdict
  - CH-011, CH-014, CH-015 (close 2026-05-30): Day 9 of 10
  - CH-007/008 (closed 2026-05-27): **verdict overdue**
  - CH-013 (closed ~2026-05-23): **verdict overdue**

---

## Process commitment from this checkpoint

The operator-loop work is a single point of failure (point 6 above). The minimum hygiene this checkpoint commits to:

- **Journal backfill** for Days 9–14 (one entry, not seven)
- **CH-007/008/010/013 verdict writes** in `docs/CHANGE_HYPOTHESIS.md`
- **CH-018 + CH-017 author** in the next 2 sessions per the PM-recommended sequence
- **Strategy α vs β decision** before CH-018 author-stage — answering "which system do we want this to be" first

If those four items aren't done by 2026-06-04 (one week), the discipline gap has crystallized and we should treat that as a process-level CH candidate, not just a backlog.
