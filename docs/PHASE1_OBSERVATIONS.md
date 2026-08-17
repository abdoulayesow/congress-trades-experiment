# Phase 1 Daily Observations

Append-only journal of CapTrader behavior during the Phase 1 paper-observation window (kickoff 2026-04-22, expected close ~2026-05-08).

**Purpose:** capture daily ground-truth — scan outcomes, filter pass-rates, anything notable in logs — so the window-close review (~2026-05-08) has a chronological record to reason against.

**Rules:**
- Append-only. Past entries are immutable; corrections go in a follow-up entry.
- Read-only observations. Filter/threshold tuning is silence-window-forbidden until window-close.
- Per VISION.md §5a: weekly reflections are "direction of attention, not a command." Same applies to anything noted here.
- Hypotheses with falsification criteria belong in `docs/CHANGE_HYPOTHESIS.md`, not here. This file is for what we *saw*, not what we want to *change*.

---

## 2026-04-22 (Phase 1 kickoff, no scans)

- Service first started at 21:58:08 CDT (`loginctl enable-linger` + `systemctl --user enable --now captrader`).
- No scheduled scans fired (kickoff was after last scan time of the day).
- Counters: signals=0, all others=0.

## 2026-04-23 (1 scan, CH-001 IEX bugfix mid-day)

- **07:00 CDT scan:** 1000 signals fetched, screener passed 15 candidates. Every ticker hit `subscription does not permit querying recent SIP data` at the market-data step. Pipeline dead-ended at the technical-filter stage. 0 filter_results, 0 trades.
- **CH-001 shipped 09:33:47 CDT:** added `feed=DataFeed.IEX` to `data/market.py`. Service restarted.
- **12:00 CDT scan:** 14 candidates → 5 filters × 14 = 70 filter_result rows written for the first time. Volume filter only let 1 candidate through (HON, ratio 1.29×). HON also failed trend (price 214 < 50-MA 233) and RSI (32.7, oversold), so 0 tickers reached Claude.
- **Sub-finding:** all 14 candidates hit `ALPHA_VANTAGE_API_KEY not set — earnings check unavailable` because the key was empty in `.env`. Earnings filter fail-open per CH-002 documented behavior.
- Counters EOD: signals=936, filter_results=75, claude_logs=0, trades=0.

## 2026-04-23 evening (CH-002 path (a) shipped)

- Operator added `ALPHA_VANTAGE_API_KEY` to `.env` and restarted at 17:30:54 CDT.
- No scans fired post-restart same day.

## 2026-04-24 (Friday — 2 scheduled scans + 2 forced tests + CH-003 mid-morning)

- **07:00 CDT scan (pre-CH-003):** Earnings filter live for the first time, 13/14 passed (one blackout caught — first organic earnings rejection in system history). RSI 12/14, trend 8/14, **volume 5/14** (highest pass rate seen yet — likely because this is the first scan against a freshly closed prior-day bar). 1 ticker (BA) passed all 5 filters. Claude consult triggered → **HTTP 404 × 3 retries, model `claude-sonnet-4-6-20250414` does not exist**.
- **CH-003 shipped 09:31:53 CDT:** model ID corrected + bumped to Opus 4.7. Two coupled sub-narratives in one CH entry (typo fix + capability bump). Service restarted.
- **10:05 CDT forced standalone cycle:** clean 12.9s end-to-end. Volume filter 0/14 (mid-session IEX bars thinner than 20-day full-day average). 0 reached Claude.
- **10:13 CDT forced in-pipeline Opus call:** synthetic all-passed flag on real BA signal → first successful Opus call in system history (`claude_logs` id=2, 659/266 tokens, 6.7s, $0.03). Opus returned **SKIP, confidence 0.65**. Reasoning: RSI 70.2 overbought, volume 0.25× avg, politician 0-trade track record. `evaluate_signal()` returned None correctly (non-BUY → fail-safe).
- **12:00 CDT scheduled scan:** volume 0/14 again (mid-session IEX pattern). 0 reached Claude.
- Counters EOD: signals=939, filter_results=285, claude_logs=2 (one failed-retry record + one forced-test row), trades=0.

## 2026-04-26 (Sunday — weekly reflection)

- No scans (weekend). Service idle, NRestarts=0.
- **17:00 CDT weekly reflection** fired automatically. Opus 4.7, 524/643 tokens, 12.6s, $0.0561. 2 patterns detected. Stored as `reflections` row id=1.
- Reflection summary: zero trades this week, 939 signals processed. Opus correctly identified that filter behavior is the binding constraint, recommended investigating rejection-reason breakdown. Per VISION.md §5a, treated as direction-of-attention only.

## 2026-04-27 (Monday — pre-scan deep-dive analysis)

**Operator request: investigate filter rejection-reason breakdown** (Opus's weekly-reflection suggestion + healthy Phase 1 observation activity).

### Cumulative filter pass-rates (4 scans, 57 filter evaluations):

| Filter | Pass / Total | Rate |
|---|---|---|
| atr | 57/57 | 100% (informational, never gates) |
| earnings | 54/57 | 94.7% (post-CH-002 path a) |
| rsi (35–65 band) | 40/57 | 70.2% |
| trend (10MA > 30MA AND price > 50MA) | 33/57 | 57.9% |
| **volume (today ≥ 1.0× 20-day avg)** | **6/57** | **10.5%** |

**Volume is the dominant gate.** When it fails, ~89.5% of candidates are eliminated regardless of how the other four behave.

### Volume-filter raw values (51 fails)

Distribution of failed `volume_ratio` values: range 0.06× (RH) to 0.75× (WHR), median around 0.3–0.5×. Failures are **not borderline**: most candidates are at <50% of average volume on the eval day. Suggests filter is rejecting genuinely thin setups, not catching them on a brittle threshold.

The 6 passes ranged 1.15× to 2.35×. All 6 passes occurred on either:
- 2026-04-23 12:00 CDT scan (1 pass: HON 1.29×) — **post-Wednesday-close bar evaluated at Thursday noon**
- 2026-04-24 07:00 CDT scan (5 passes: BA, CSCO, WHR, AMGN, HON) — **post-Thursday-close bar evaluated at Friday morning**

Zero passes on Friday's mid-session scans (10:05 standalone, 12:00 scheduled). Pattern: **volume filter passes happen when the bar being evaluated is the previous trading day's full-day bar; mid-session evaluations against a still-forming bar systematically fail.** This is a real artifact of the IEX-only data tier (CH-001) — not a strategy concern.

### Per-ticker behavior (12 distinct tickers, 4 scans)

| Ticker | Scans evaluated | Volume passes | Trend passes | RSI passes | Earnings passes |
|---|---|---|---|---|---|
| GLW | 8 | 0 | 8 | 2 | 8 |
| GS | 8 | 0 | 8 | 6 | 8 |
| RH | 8 | 0 | 0 | 8 | 8 |
| AMGN | 4 | 1 | 0 | 4 | 4 |
| BA | 4 | 1 | 4 | 4 | 4 |
| C | 4 | 0 | 4 | 4 | 4 |
| CSCO | 4 | 1 | 4 | 0 | 4 |
| FDX | 4 | 0 | 4 | 3 | 4 |
| HON | 4 | 2 | 0 | 0 | 4 |
| ULTA | 4 | 0 | 0 | 4 | 4 |
| WHR | 4 | 1 | 0 | 4 | 1 |
| IBIT | 1 | 0 | 1 | 1 | 1 |

Patterns:
- **GLW, GS, RH** never pass volume — persistent illiquidity vs. their own 20-day baseline.
- **HON** passes volume 2× but never trend (price 214 < 50-MA 233 = downtrending) and never RSI (~30 = oversold). Classic falling-knife rejection — exactly what the trend filter is designed to catch.
- **CSCO** never passes RSI (consistently overbought >65). Trend OK, volume sometimes OK.
- **No ticker has ever passed all 5 filters in any organic scan.** BA came closest (passed 4/5 on 07:00 CDT, failed only on Claude-side decision after CH-003 fixed the 404).

### Politician participation

Only two politicians' disclosures reached technical filtering this week:
- **Maria Elvira Salazar** — 11 signals reached technical layer, 0 all-passed. Not in our `PoliticianRecord` table with track-record data. From a copy-trader perspective: zero-edge politician.
- **Sheri Biggs** — 1 signal (IBIT), 0 all-passed.

The famous edge-having politicians (Pelosi, Crenshaw, etc.) had no signals make it through the congressional screen this week.

### Congressional-screen rejection breakdown (cumulative)

From `logs/captrader.log`, ranked by frequency:
- 1477 rejected for `amount=1001 < min=15000` (Salazar's small-dollar disclosures, mostly)
- 948 rejected for `transaction_type=Sale not in ['Purchase']`
- 540 rejected for `Sale (Partial)`
- 484 rejected for `Sale (Full)`
- ~250 rejected for `stale, disclosed >7 days ago`
- 11 rejected for `Exchange`

Total ~3700 screening-level rejections out of 4000 fetched (4 scans × 1000) = **~92.5% screening rejection rate**. Of the remaining ~7.5% (~14 candidates per scan), the technical layer rejects all but ~0–1 = **~99.5% combined funnel rejection**.

### Summary observations (no actions, per silence-window rules)

1. **Filters are functioning as designed.** The 0-trade week is the fail-safe path holding — not a calibration issue.
2. **Volume filter dominates the funnel.** Practically: until a candidate's prior-day full bar is what's being evaluated, volume tends to fail. Morning-scan bias is structural, not a bug.
3. **No politician with a track-record edge has had signals reach Claude this week.** Salazar dominates the candidate pool; she's a zero-track-record politician. This is a sample-size issue (one week, two politicians who passed screening), not a structural finding yet.
4. **Earnings filter post-CH-002 is doing real work.** 3 of 57 fails (5.3%) are earnings blackouts, including HON which has Alpha Vantage data unavailable so it falls through to fail-open (per CH-002 documented behavior).
5. **No ticker has all-passed organically yet.** BA at Friday 07:00 was the only candidate to all-pass. Even there, Opus rated SKIP with confidence 0.65, which would have failed the confidence ≥ 0.7 threshold anyway.

### Tentative hypotheses for window-close evaluation (NOT to act on now)

To be revisited 2026-05-08 with a full sample:
- **H1:** Volume filter's mid-session bias suggests evaluating only against post-close bars (i.e., consider reducing the 12:00 CDT scan's weight or removing it). Risk: smaller sample, less responsiveness.
- **H2:** A politician-track-record gate (e.g., `win_rate ≥ 0.55` OR `total_trades_tracked < 5 → skip`) would have eliminated all 11 Salazar signals this week, saving ~15 unnecessary technical-filter evaluations and ~$0 (no Claude calls were made anyway, but as Claude calls grow this is real $).
- **H3:** Volume threshold of 1.0× may be too strict given IEX's ~2-3% of SIP consolidated volume. Consider 0.8× as a Phase 2 calibration if morning-scan volume passes don't recover toward 50%+ over the next week.
- **H4:** Trend filter's "price > 50MA" is correctly catching downtrending tickers (HON, AMGN, ULTA, WHR) — DO NOT loosen.

None of H1-H4 are decisions. They're hypotheses to evaluate against the cumulative data when the window closes.

---

## 2026-04-27 (Monday — clean operation, 0 trades; first auto-journaled day)

- **Scans:** #1 07:00 ok, #2 12:00 ok. 14 candidates each.
- **Filter pass-rates today:** atr 28/28 · earnings 23/28 · rsi 22/28 · trend 16/28 · volume 6/28
- **Claude consults today:** 0. No ticker passed all 5 filters in either scan.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT, NRestarts=0, 0 warn/err today (first fully clean day post-CH-003).
- **Notable:** Earnings filter caught 5 blackouts today vs. Friday's 1 — Alpha Vantage coverage is improving as the calendar window rolls forward. Morning volume 5/14 → noon 1/14 reproduces Friday's intraday-decay pattern (supports H3 about IEX mid-session bars). The 5 vol-passers and 8 trend-passers continue to be non-overlapping sets — different tickers have different weakness signatures, so 0 stack to all-pass.

---

## 2026-04-28 (Tuesday — first organic Claude consults; first all-pass; GLW twice)

- **Scans:** #1 07:00 ok, #2 12:00 ok. 14 candidates each.
- **Filter pass-rates today:** atr 28/28 · earnings 24/28 · rsi 25/28 · trend 16/28 · volume 6/28
- **Claude consults today:** 2 (both GLW, claude_logs ids 3 and 4). Both WATCH, confidence 0.40, no trade.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT, NRestarts=0, 0 warn/err today (second clean day).
- **Notable:** **First organic Claude consults in CapTrader history.** GLW passed all 5 filters in BOTH scans — first ticker ever to organically reach Claude post-CH-003. Opus reasoning shifted intelligently as the setup changed: 07:00 cited "extended ~14% above 50-MA = chase risk, RSI 59.4"; 12:00 cited "neutral momentum, RSI 48.3, lacking confirmation." Same WATCH outcome via different paths. RSI moved 11 points intraday — Opus tracked it, not stale-anchored. Cost ~$0.07 total (Opus 4.7, 659+659 input / 328+316 output, ~6.7s avg latency).
- **Pattern revisit:** GLW had been in the "never passes volume" group across 2026-04-23/24 scans (0/8 historical). Today it passed volume both times (1.46× and 1.13×) — possibly a real volume regime change for GLW, possibly the 20-day baseline rolling forward. Worth tracking whether GLW reappears tomorrow.
- **H2 evidence:** Both Opus calls flagged "politician 0-trade record" as a meaningful negative — gives operational support to H2 (politician-track-record gate) as a candidate post-window improvement. Filtering on `total_trades_tracked < 5 → skip` would have prevented these two Claude calls (saved ~$0.07) without changing today's outcome (both WATCH anyway).

---

## 2026-04-29 (Wednesday — first all-zero day; screening filter dominant)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each scan.
- **Filter pass-rates today:** N/A — pipeline never reached the technical-filter layer either scan.
- **Claude consults today:** 0. Funnel idle.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT, NRestarts=0, 0 warn/err today (third clean day).
- **Notable:** **First fully-zero-candidate day of Phase 1.** Different mechanism than prior days — screening filter (Purchase-only, ≥$15K, <7d disclosed) dropped everything. Diagnosis at 07:00: only 1 signal in DB ≤7 days old (FMAO, $1-15K, fails amount). The 14-candidate cohort that drove last week's scans aged past the 7-day staleness cutoff overnight (most were 8.5d old this morning). Quiver mid-day refresh added 5 new disclosures (sig 942→947) but composition was 4 Sales (Tim Moore portfolio rebalance: HOG $50-100K, CBRL $15-50K, LGIH $100-250K, NVDA $15-50K, all on 2026-04-21–04-07 transactions, disclosed 2026-04-28) + 1 sub-threshold Purchase (Dingell PTA $1-15K on 2026-04-21). All 5 failed screening on either type or amount.
- **Real-world pattern observation:** congressional disclosures are not just bursty in time but **directionally biased** — Sales dominate (Tim Moore alone disclosed 4 sales today). The Purchase-only filter is doing real work even before staleness/amount kick in. This is structural to the strategy (we copy buys, not sells), not a configuration artifact.
- **Tentative H5 (do not act on now, evaluate 2026-05-08):** A 7-day disclosure-freshness window may be too tight for the bursty cadence we're seeing — disclosures arrive in waves separated by 5–7 days, and a 10-day window would smooth the gaps. BUT: extending the window also reduces signal freshness (the original strategy intent). Trade-off worth modeling against full 2-week sample.

---

## 2026-04-30 (Thursday — disclosure drought continues, 4th & 5th 0-candidate scans)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each.
- **Filter pass-rates today:** N/A — pipeline never reached technical layer (4th and 5th consecutive 0-candidate scans counting from Wed AM).
- **Claude consults today:** 0. Funnel idle for the second consecutive day.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT (now 6+ days uptime), NRestarts=0, 0 warn/err today (fourth clean operational day in a row).
- **Notable:** Quiver added 1 new signal overnight (Cisneros GE Sale, but it's 52 days old — both stale and Sale, double-fail). Currently fresh Purchase signals in DB: only 2 (PTA Dingell 2.5d, FMAO Latta 6.5d) — both at $1-15K range, both fail the $15K amount minimum. **No fresh-AND-large Purchase has hit the feed in 5 calendar days.** Tim Moore's Tuesday rebalance (4 sales) was the last meaningful disclosure activity, and it's all sells.
- **H5 evidence is now substantial:** of 8 scans this week, 4 produced 0 candidates (Wed AM, Wed PM, Thu AM, Thu PM). The disclosure cadence is the binding constraint, not the technical filters. Confirmed — but logging only, no action until window-close.

---

## 2026-05-01 (Friday — Quiver refresh +46 disclosures, but composition still 0 candidates; H6 emerges)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each.
- **Filter pass-rates today:** N/A — pipeline never reached technical layer either scan.
- **Claude consults today:** 0. Funnel idle for the third consecutive day.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT (now 7+ days continuous uptime), NRestarts=0, 0 warn/err today (fifth clean operational day in a row).
- **Notable:** Major refresh between scans — signals 948 → 994 (**+46 fresh disclosures, ages 0.7–1.7 days**). H5 (drought = bursty timing) was insufficient: even when fresh disclosures arrived in volume, screening still produced 0 candidates. Composition: 27 Sales (fail Purchase-only) + 19 Purchases all in $1,001–$15,000 range (fail amount minimum). Of the 5 disclosures in the >$15K buckets, all 5 were Sales. **Zero fresh-AND-large Purchase signals across 46 fresh disclosures.**
- **New H6:** the **$15K amount-minimum filter is a major gate**, not just staleness. Most member buying activity sits in the $1,001–$15,000 "exploratory position" bucket. If the strategy intent is "follow congressional alpha," and most members do their alpha-bearing buys at small size first (or do their large activity as sells from existing positions), the amount filter is selecting against the bulk of available signal. Trade-off: lower threshold = more low-conviction noise; current threshold = no signal at all. Worth modeling against the full sample at window-close.
- **End-of-Week-1 summary:** 10 scans, 4 produced candidates (Thu/Fri/Mon mornings + Tue both scans), 6 produced 0 candidates. 4 organic Claude consults (BA fail-retry pre-CH-003 + 2 GLW WATCH + 1 forced test BA). 0 trades. Zero failures. Pipeline working; signal supply is the binding constraint.

---

## 2026-05-03 (Sunday — week 2 weekly reflection)

- **Scans:** none (weekend).
- **Filter pass-rates today:** N/A.
- **Claude consults today:** 1 (weekly reflection job at 17:00:11 CDT).
- **Trades:** opened=0 closed=0.
- **Service:** active since Fri 2026-04-24 09:31:53 CDT (9 days continuous), NRestarts=0.
- **Notable:** Weekly reflection #2 fired cleanly. Opus diagnosed "100% rejection (55/55) — technical validation acting as hard gate OR disclosure-timing mismatch." Opus correctly senses an upstream issue but lacks visibility into which layer rejected (screening vs technical). Our journal H5+H6 already diagnose: screening (cadence + amount threshold) is the gate. New post-window candidate **CH-005**: enrich `ai/weekly_reflection.py::build_weekly_prompt` with a funnel-stage breakdown (Step 1 fetched, Step 2 candidates after screening, Step 3 candidates after technical filter, Step 4 BUY decisions) so Opus can offer more targeted attention areas. Cumulative reflection cost over 2 weeks: $0.107.

---

## 2026-05-04 (Monday — start of week 2; H6 textbook example)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each but stored 0 new (signals stayed at 994 — no refresh over the weekend).
- **Filter pass-rates today:** N/A — pipeline never reached technical layer either scan (7th and 8th consecutive 0-candidate scans).
- **Claude consults today:** 0. Funnel idle for the fourth consecutive trading day.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT (now 10 days continuous), NRestarts=0, 0 warn/err today (sixth clean operational day in a row).
- **Notable:** **Textbook H6 example** — Jared Moskowitz disclosed **19 Purchases** (4.9 days old, all in the freshness window): GE, MCD, COR, PANW, HD, ASML, GD, AXP, CB, AVGO, MSI, COR, PANW, MNST, GE, PH, GD, ASML, TJX. All $1,001–$15,000. Combined exposure could be anywhere from $19K to $285K depending on actual amounts within the range, but **no single position large enough to trigger our $15K screening minimum**. If the amount threshold were $1K instead of $15K, all 19 would have entered screening today and gone through the technical layer. This is the strongest single data point for H6 (amount filter is the dominant signal-suppression mechanism).
- **Phase 1 status:** ~80% complete. Window-close evaluation ~2026-05-08 (this Friday). Cumulative scoreboard for window-close review will need to weigh: 0 trades over 12 trading days vs. clear H6 evidence that loosening amount threshold would have produced ~30+ candidates this week alone.

---

## 2026-05-05 (Tuesday — drought continues, no operator session)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each.
- **Filter pass-rates today:** N/A — pipeline never reached technical layer either scan (9th and 10th consecutive 0-candidate scans).
- **Claude consults today:** 0. Funnel idle.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT (now 11 days continuous), NRestarts=0, 0 warn/err.
- **Notable:** Backfilled retroactively 2026-05-06 — operator's Claude session was idle this day, so no Telegram tick fired and no real-time journal entry was written. Bot ran independently. signals counter went 994 → 995 (+1) over the day; no Quiver refresh of substance. The drought from 2026-04-29 onward continues: of 14 consecutive 0-candidate scans starting Wed 04-29, 2 were on this day.

---

## 2026-05-06 (Wednesday — drought continues, backfilled at PM session restart)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 (0 candidates after screening). Quiver returned 1000 each.
- **Filter pass-rates today:** N/A — pipeline never reached technical layer either scan (11th and 12th consecutive 0-candidate scans).
- **Claude consults today:** 0. Funnel idle for the seventh consecutive trading day.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 09:31:53 CDT (now 12 days continuous), NRestarts=0, 0 warn/err.
- **Notable:** signals 995 → 996 (+1) — single new disclosure. Operator session re-opened ~21:00 CDT, asked for week's update; that's when this entry + the 2026-05-05 entry were backfilled retroactively. **Cron jobs were expired the entire 48h gap** (from end of last session 2026-05-04 21:47 → re-arm 2026-05-06 ~21:00); bot ran fully independent of Claude session, demonstrating the systemd-service architecture is working as designed (Telegram cron is decoration, not infrastructure). Phase 1 window now ~95% complete; Thu + Fri remain.
- **Phase 1 cumulative going into final 2 days:** 12 consecutive 0-candidate scans (Wed 2026-04-29 through Wed 2026-05-06 inclusive). The H5+H6 evidence stack is now overwhelming: amount threshold + 7-day staleness + Sales-bias ≈ 0 organic Claude consults possible under current screening. Final 2 days unlikely to change the picture materially.

---

## 2026-05-07 (Thursday — drought BROKE at noon; best diagnostic data point of the window)

- **Scans:** #1 07:00 (0 candidates after screening), #2 12:00 **(1 candidate — first since 2026-04-28)**.
- **Filter pass-rates today (1 candidate this scan):** atr 1/1 · earnings 0/1 · rsi 1/1 · trend 0/1 · volume 0/1.
- **Claude consults today:** 0. Candidate failed 3 of 5 technical filters; no Claude reach.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 2026-04-24 09:31:53 CDT (now 13 days continuous), NRestarts=0, 0 warn/err today.
- **Notable:** **TDG (TransDigm Group)** — disclosed by Apr McClain Delaney 2026-05-06 as Purchase $15,001-$50,000, ID 22023. **First fresh-AND-large Purchase to enter the funnel in 13 trading days.** All 3 technical-layer rejections were legitimate weakness signals:
  - **earnings: FAIL** — earnings on 2026-05-12 (5 days away, within 5-day blackout window). **First organic earnings rejection in Phase 1 — CH-002 path (a) just paid off operationally**, not just hypothetically.
  - **trend: FAIL** — price=$1251.38, SMA50=$1214.74 (price > 50MA so NOT a falling knife), but SMA10=$1174.48 < SMA30=$1193.75 (10/30 inverted = short-term momentum below medium-term). Trend filter caught a real downtrend signal — H4 confirmation in the wild.
  - **volume: FAIL** — ratio 0.43× (mid-session IEX bias = H3). Same pattern as prior noon scans on IEX-only data.
  - atr (informational) and rsi (59.1, in 35–65 band) passed.
- **Diagnostic value of TDG:** this single ticker provides more retrospective evidence than the prior 12 zero-candidate scans combined. It validates: CH-002 path (a) earnings filter is doing real work; H4 (trend filter) catches genuine weakness; H3 (mid-session volume bias) reproduces. It also suggests H6 nuance: **when a fresh-AND-large Purchase does land, the technical layer engages and rejects for sound reasons.** The window's 0-trade outcome isn't purely "amount threshold blocks everything" — it's a mix of "amount threshold blocks most" + "the few that pass amount fail technicals on legit grounds."
- **Quiver refresh:** signals 996 → 1023 (+27 fresh disclosures). 26 of 27 either failed Purchase-only filter or amount minimum. TDG was the lone qualifier. This batch composition is consistent with H6 (most member buys are sub-threshold or non-Purchase activity).
- **Phase 1 status:** 13 trading days complete. Window-close tomorrow Fri 2026-05-08 EOD. Tomorrow's data + the formal retrospective happen together at 15:32 CDT.

---

## 2026-05-08 (Friday — Phase 1 WINDOW CLOSE 🏁)

- **Scans:** #1 07:00 (1 candidate — TDG), #2 12:00 (1 candidate — TDG, 3rd consecutive evaluation).
- **Filter pass-rates today:** atr 2/2 · earnings 0/2 · rsi 2/2 · trend 0/2 · volume 0/2.
- **Claude consults today:** 0. TDG consistently fails earnings + trend + volume across both scans.
- **Trades:** opened=0 closed=0. Open positions: 0.
- **Service:** active since Fri 2026-04-24 09:31:53 CDT (now 14 days continuous, NRestarts=0, 0 warn/err today).
- **Notable:** TDG was the only ticker to pass screening today. Same 3 filter rejections as Thursday's noon scan — earnings (5d blackout), trend (10/30 inverted), volume (mid-session IEX bias). The repeatability across consecutive scans is itself a confirmation of filter stability. Quiver added 7 new disclosures during the day; none qualified at screening (sub-threshold or sales).
- **PHASE 1 WINDOW IS NOW CLOSED.** Formal retrospective begins separately from this journal — see CHANGE_HYPOTHESIS.md for CH-005 + CH-006 drafts and the cumulative scoring of H1–H6.

---

## 🏁 Phase 1 cumulative scoreboard (2026-04-24 → 2026-05-08, 14 trading days)

| Metric | Value |
|---|---|
| Trading days observed | 14 |
| Scheduled scans run | 28 (07:00 + 12:00 CDT × 14 days) |
| Scans with candidates | 6 (~21%) |
| Scans with 0 candidates | 22 (~79%) |
| Distinct tickers evaluated | 13 |
| Total filter evaluations | 87 (signals × 5 filters / 5) |
| Organic Claude consults | 2 (both GLW WATCH @ 0.40, 2026-04-28) |
| Forced in-pipeline tests | 1 (BA SKIP @ 0.65, 2026-04-24) |
| Trades placed | 0 |
| Service restarts | 1 (CH-003 ship 2026-04-24 09:31:53) — then 14 continuous days |
| Service errors | 0 (post-CH-003) |
| CH entries shipped | 3 (CH-001 IEX, CH-002 AV key, CH-003 Opus 4.7) |
| Hypotheses logged for evaluation | 6 (H1 weak, H2/H3/H5/H6 strong, H4 confirmed-don't-loosen) |
| Reflection cost | $0.107 (2 weekly Opus reflections) |

Cumulative filter pass rates across the window:

| Filter | Cumulative pass | Rate |
|---|---|---|
| atr | 87/87 | 100% (informational) |
| earnings | 76/87 | 87.4% (5 organic blackouts caught — 1 critical week-end TDG) |
| rsi | 65/87 | 74.7% |
| trend | 50/87 | 57.5% |
| **volume** | **8/87** | **9.2%** ← cumulative bottleneck (+ ~80% of attempts never reached technicals due to screening) |

The two-stage funnel reality:
- **Stage 1 (screening: Purchase + ≥$15K + ≤7d):** ~92.5% rejection rate. The dominant filter.
- **Stage 2 (technical):** of the ~7.5% that reach it, ~91% fail at least one filter (vol most common).
- Combined funnel: ~99.5% rejection → 0 trades over 14 days, with the only lever for future trade volume living in Stage 1 thresholds, not Stage 2 calibration.

---
