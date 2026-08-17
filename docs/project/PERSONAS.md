# Personas — CapTrader

**Project:** CapTrader
**Document:** Personas v1
**Status:** Draft v1 — for review
**Last updated:** April 11, 2026

---

## Why this doc matters more than usual

This document is borrowed from the earlier project and the lesson carries: **the operator's psychology is the single largest risk factor in any solo trading system.** Bots don't blow up because the strategy was wrong. They blow up because the human operator interferes — chases a hot politician's trade without waiting for technical confirmation, overrides the risk engine "just this once," or tweaks the strategy after every losing week.

CapTrader adds a unique psychological hazard that the earlier project didn't have: **the allure of insider-adjacent information.** When you see a powerful senator buy $500K of a defense stock two weeks before a contract announcement, the temptation to throw discipline out the window and go all-in is immense. The system must defend against this specifically.

---

## The Operator

**Role:** Solo builder, operator, and capital provider for CapTrader
**Technical level:** Intermediate Python developer, uses Claude Code for heavy lifting
**Hardware:** HP Omen 35L, 128GB RAM, RTX 5080 (Windows, can use WSL2)
**Trading experience:** Learning; has studied trailing stops, position sizing, and swing trading through this project's research phase
**Capital at risk:** Starting small, scaling only after 90 days of proven performance
**Stated goals:** Supplemental income (secondary), deep learning of AI-augmented trading systems (primary)
**Earlier work:** a trading-bot design project, the source of several discipline rules below

### Strengths (designed to lean into)

**S1. Analytical response to loss.**
When losing money, the operator's default reaction is calm analysis, not emotional reaction. This is the operator's own assessment, carried over from the earlier project's persona work. The system can deliver unsweetened drawdown reports without worrying about triggering panic.

**Design implication:** Trade logs and daily summaries should be detailed and honest. Don't hide losses or spin them. The operator wants the truth.

**S2. Hardware advantage.**
128GB RAM and an RTX 5080 mean the operator can self-host everything, run GPU-accelerated backtesting when that phase arrives, and potentially run local ML models for screening. Zero infrastructure cost eliminates the "is this worth paying for?" question that kills most hobby trading projects.

**Design implication:** Design for local-first. No cloud dependencies beyond APIs (Alpaca, Claude, Quiver). The system should run entirely on the Omen with no VPS.

**S3. Builder mindset, not gambler mindset.**
The operator's primary goal is learning, not winning. Motivation is durable through losses because the project's value is in the skills, the architecture, and the portfolio piece. This is the operator's own assessment.

**Design implication:** Every component should be built for legibility and learning. Decision logs, reflection outputs, and the prompt templates are features the operator will study, not just byproducts.

**S4. Withdrawn in the public copy.**
This strength claimed that the operator had already run an earlier trading bot through its phases. That project was designed and documented but did not reach them, so the claim is withdrawn.

**Design implication:** Where this document says a defence is "inherited from the earlier project", it inherits that project's written rules, not a track record. The 14-day silence rule and the Tinker Lockout apply in full.

### Failure modes (designed to defend against)

**F1. The Tinkerer's Trap (inherited from the earlier project)**

Same risk, same defense. When CapTrader is underperforming, the temptation to edit Claude's prompts, lower the confidence threshold, widen the RSI filter, or switch from trailing stops to fixed take-profits will be strong. Each tweak resets the experiment. The system must make tinkering possible but never casual.

**F2. The Insider Halo Effect (new to CapTrader)**

This is CapTrader's unique psychological hazard. When a high-profile politician makes a large, dramatic trade — especially one that feels "obviously informed" — the operator will be tempted to:

- Override the technical filters ("the fundamentals don't matter, this senator knows something")
- Increase position size ("this one is a sure thing, let's go bigger")
- Skip Claude validation ("I don't need AI to tell me this is a good trade")
- Chase stale signals ("the disclosure is 30 days old, but the trade is so compelling")

This is extremely dangerous because **the 45-day disclosure window means the easy money has often already been captured by the time retail investors see the trade.** The operator who bypasses discipline to chase a politician's trade is buying momentum that may already be exhausted.

The system must treat every congress signal identically — run it through technical filters, send it to Claude, enforce risk rules — regardless of how "obvious" the trade looks. No trade gets a VIP pass.

**F3. The Volume Trap**

Congress generates hundreds of trades per month. Most are routine portfolio management — diversification, tax-loss harvesting, advisor-directed rebalancing. The temptation will be to lower filters to get more signals, which means more trades, which means more fees (regulatory, even if commission-free), more portfolio complexity, and more noise mistaken for signal.

The system should be conservative about the number of trades it takes. A good week might mean zero trades. A great month might mean three. The bot should be comfortable doing nothing — and the operator should be comfortable watching it do nothing.

---

## System defenses

These are design rules that come out of the Personas work and must be enforced by the system itself, not by the operator's willpower.

### D1. Versioned prompts with change hypothesis log

All Claude prompt templates live as **versioned files** in the repo (e.g., `prompts/claude_decision.v1.md`). Changing a prompt requires:

1. Creating a new version file
2. Writing a `CHANGE_HYPOTHESIS.md` entry: what's changing, why, falsification criterion, minimum observation window (default 14 trading days)
3. Bumping the version in `config.yaml`
4. Restarting the service

Friction is the feature. Inherited from the earlier project's written rules.

### D2. Tinker Lockout during drawdowns

When portfolio equity is below the 14-trading-day rolling high, `config.yaml` strategy parameters are effectively frozen — the service logs a warning if any parameter has changed since the high-water mark and refuses to use the changed values. The lockout releases when equity recovers to within 5% of the prior high.

Override exists: create a file named `I_AM_OVERRIDING_THE_LOCKOUT_AND_I_KNOW_WHY.md` with a written justification (> 100 characters). All overrides are logged.

### D3. No VIP signals

The risk engine treats every trade candidate identically. There is no "high conviction override" that lets a trade bypass technical filters or risk limits. If a senator's $500K purchase doesn't pass the RSI filter, it doesn't get traded. Period.

This is the specific defense against **F2 (Insider Halo Effect)**. The code should not contain any mechanism — flag, parameter, command, or environment variable — that allows a signal to skip validation steps. If such a mechanism is ever requested during development, the correct response is to refuse and reference this document.

### D4. Conservative trade frequency

The config sets a `max_trades_per_week` parameter (default: 3). Even if 10 valid signals appear, the system takes the top 3 by Claude confidence score and skips the rest. This prevents the Volume Trap (F3) and keeps the portfolio manageable.

The operator can increase this limit but it requires a Change Hypothesis entry explaining why more trades will improve outcomes.

### D5. 14-trading-day silence rule for Phase 2

For the first 14 trading days of live trading, no changes of any kind are permitted. No prompt edits, no parameter changes, no risk limit adjustments. The only allowed actions are: read the daily summary, observe, take notes. This is enforced by the Tinker Lockout being active for the entire window regardless of P&L.

Inherited from the earlier project. The muscle must be built before the stakes rise.

### D6. Claude as the only "smart" override

If the operator wants to override a SKIP decision and force a trade, they can't. But they *can* adjust Claude's prompt to be more or less aggressive — through the versioned prompt system with a Change Hypothesis. This means the operator's judgment must be channeled through Claude, never around it.

This keeps Claude in the decision loop at all times and ensures the override is systematic, not impulsive.

---

## Anti-personas

### Anti-persona: The Insider Trader Wannabe

Wants to use CapTrader to front-run congressional trades for guaranteed profit. Treats congress data as insider information and expects every trade to win. CapTrader is designed around the reality that congress data is delayed, noisy, and only useful when combined with technical discipline and AI judgment. If the operator starts thinking of congress trades as "sure things," the system's conservative filters exist specifically to prevent that delusion from becoming costly.

### Anti-persona: The Day Trader

Wants to scalp stocks based on intraday congress signal momentum. CapTrader scans twice per day and holds for days to weeks. It is not designed for, and will not perform well at, intraday trading. If the operator wants a day-trading system, build a separate project — don't warp CapTrader into something it's not.

### Anti-persona: The Automation Absolutist

Wants to deploy CapTrader and never look at it again. CapTrader requires daily review of summaries, weekly review of reflection reports, and periodic strategy evaluation. An unattended bot is a bot that's about to break in a way you won't notice for weeks. If the operator stops checking for more than 5 trading days, the system should auto-pause.

---

## Persona-driven requirements (feeding into Story Map)

These are the concrete things the Personas doc surfaces that must appear in later documents:

1. Versioned prompt files with change hypothesis log (D1)
2. Tinker Lockout during drawdowns (D2)
3. No VIP signal bypass mechanism — enforced by code architecture (D3)
4. Max trades per week limit (D4)
5. 14-trading-day silence window for Phase 2 launch (D5)
6. All overrides channeled through Claude prompt versioning, not execution bypasses (D6)
7. Auto-pause after 5 trading days of operator silence (anti-persona defense)
8. Honest, detailed daily summaries — no sugar-coating (S1)
9. Local-first architecture — no cloud dependencies beyond APIs (S2)
10. All decisions fully traceable from congress signal to order execution (S3)

---

## Open questions

- Should the Tinker Lockout carry over unchanged from the earlier project? — Leaning no: keep CapTrader's rules independent.
- How does the operator handle a genuine bug during a Tinker Lockout? → Bug fixes to the risk engine and execution code are always allowed. Only Claude prompts and strategy parameters are locked. Draw this line clearly in the Story Map.
- What constitutes "operator silence"? → Last time the operator ran the bot's status check or reviewed the daily log. Define in Story Map.

---

*This is a living document. The operator may discover new failure modes during Phase 1 — when they appear, they get documented here and the system gets new defenses.*
