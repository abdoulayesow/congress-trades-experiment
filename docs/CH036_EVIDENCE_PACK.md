# CH-036 evidence pack — strategy review on the Trend Program (VISION Amendment A2)

*Committed as assembled, with the Reviewer's two strikes applied as strike-through rather than deletion. The Reviewer also noted the pack omits the `RISK_RESEARCH.md` §2 envelope table that D-B deviates from; it is at `docs/RISK_RESEARCH.md` §2 and is incorporated by reference.*
Assembled 2026-09-04 21:35 CDT by the orchestrator BEFORE any lens opined (STRATEGY_REVIEW §5 step 2).
Every figure below was read from the database, config or git at assembly time, not from a document.

## The question before the panel (neutral form)
Whether execution may be authorized for the Trend Program (VISION Amendment A2, adopted 2026-09-04) under
`docs/TREND_PROGRAM_AMENDMENT.md`, while the congressional entry path remains off — and if so, under what conditions.
The panel may answer: AUTHORIZE / AUTHORIZE WITH CONDITIONS / DECLINE. The panel may also find the invocation defective.

## The invocation, verbatim
The operator's words on 2026-09-04, in reply to the orchestrator's message that (a) named T5 as the trigger the
orchestrator believed applied, (b) stated the question above, and (c) asked for an invocation in the operator's own words:
    "OK proceed"
The orchestrator did NOT draft an invocation. Whether these words constitute a valid T5 invocation is for the Reviewer.
CH-032 precedent: the first invocation there was ruled defective because it stated merits findings; this one states nothing.

## Governing texts (read them; do not trust this summary)
- docs/project/VISION.md §7 — execution.enabled is a governed state; reversal requires a strategy review; directional rule
- docs/STRATEGY_REVIEW.md §2 (triggers T1–T8), §4 (forbidden moves — esp. "no un-pausing execution outside a strategy review",
  "no convening text that states its own verdict"), §5 (process, 24h cool-off)
- docs/TREND_PROGRAM_AMENDMENT.md — the program spec (§1), evidence (§2), the eight confirmed decisions (§3), applied text (§4–§6),
  operational gates (§7), sequence (§8)
- docs/project/STORY_MAP.md §14 — S14.1–S14.6
- CLAUDE.md — Critical Rules (Rule 5 now scoped), the header paragraphs on CH-032 closure and on the Trend Program
- docs/CHANGE_HYPOTHESIS.md — CH-032 (verdict + 6 binding conditions + close-out), CH-033 (.execution_authorized enforcement), CH-034 (lockout)
- docs/project/PERSONAS.md — F1–F3, D1–D6
- docs/RISK_RESEARCH.md §2 envelope, §3.2 (stops)
- docs/NEXT_THESIS_SCREEN.md §3.5 and §5.2 — why the trend rule is "adopt-not-test"
- docs/FINAL_RETROSPECTIVE.md §5 — "a claim in a binding document is not evidence"

## Live state at assembly (paper account; no real money has ever been deployed)
- config.yaml execution.enabled = false; system_state.execution_paused = 1; .execution_authorized ABSENT; .live_confirmed ABSENT;
  ALPACA_PAPER=true; first_live_trade_at NEVER SET; trading_halted = not set
- paper equity 2026-09-04 = $116,157.56; equity HWM = $120,811.24; drawdown from HWM = 3.85%
- Tinker Lockout advisory ACTIVE (tinker_lockout_advisory_active = 1); clean_config_hash = 6a44f4aa185a93df
  (adding a `programs:` section to config.yaml will change the hash while below HWM — amendment decision D-H)
- open paper positions (ticker, qty, entry, trailing stop %): [('IBP', 65, 222.66, 16.0), ('NVDA', 71, 214.01, 15.0), ('UBS', 289, 52.785, 15.0)]
  CH-032 conditions 3–4: NOT to be force-closed; service stays up until they close
- completed cycles: 5 realized $13,247.17 (of which MRVL +$17,340.85 on an operator-set 10.28% stop; ex-MRVL negative)
- service: active, NRestarts=0, running since 2026-09-02 20:00 CDT; no production module changed since
- master = 80b68c8; suite 607 passed, 1 xfailed

## What the amendment proposes to authorize (summary; the spec is §1 of the amendment)
Monthly 10-month-SMA rule on SPY; fixed-dollar allocation (programs.trend.allocation_usd: 500 in Phase 2, 2,000–5,000 in Phase 3);
buy floor(alloc/price) on OUT→IN, sell all on IN→OUT, nothing otherwise; ≤1 order/side/month; restart-idempotent;
NO trailing stop (D-B, documented deviation from RISK_RESEARCH §3.2); NO Claude call (D-A, Rule 5 rescoped);
congress entry path hard-off by its own switch independent of execution.enabled (D-D); live only after IBP/NVDA/UBS close (D-E);
first 09:35 scan of the month (D-F); SPY (D-G); Tinker Lockout honoured via this review's authority (D-H).
Gates are OPERATIONAL ONLY — no P&L/Sharpe criterion at any phase (amendment §7).

## What this review is NOT
Not a re-opening of CH-032 (the congressional program stays closed). Not a test of the trend rule's edge (declared unmeasurable
at 3.5 decisions/yr; NEXT_THESIS_SCREEN §3.5). Not an implementation review — the CH that implements S14 comes after, with
all-five sign-off. The panel's output is a verdict on AUTHORIZATION and its CONDITIONS.

## Facts the panel should weigh (the orchestrator's list; the panel may add or reject)
1. Published evidence for the rule is drawdown reduction, not return (10.2% vs 9.3%/yr; Sharpe 0.55 vs 0.32; maxDD −50% vs −84%, S&P 1901–2012;
   OOS 2006–2012 held). 2013–2025 is UNVERIFIED and likely lagged buy-and-hold. Tax drag from 3–4 sales/yr may exceed the return edge.
2. The program cannot be validated from this account: at 3.5 decisions/yr the sample-size math says never.
3. ~~Two thesis families (congress, insiders) were tested the right way round this month and both resolved to stop; the machine
   (execution, reconciliation, alerts, phase gate, governance) is built and idle.~~ **STRUCK by the Reviewer (sunk-cost argument, not a fact).**
4. ~~The operator's stated goal: a system that invests real money for them. Real money has never been deployed.~~ **STRUCK by the Reviewer (motivational premise; STRATEGY_REVIEW §4 — "paper isn't motivating enough" is not a finding).**
5. Every previous "claim in a binding document" that was USED rather than cited turned out false at least once (FINAL_RETROSPECTIVE §5).
   The amendment's claims (e.g. "restart-idempotent", "hard-off") are claims until the implementation CH's bite tests exist.
