# Improvement Proposal: Multi-Agent LangGraph Architecture Graft

**Status:** Deferred to Phase 3. Do not implement before CapTrader has produced ≥ 3 months of paper-trade data showing measurable edge against SPY.

**Origin:** Cross-project comparison review between CapTrader and an earlier trading-bot design on 2026-04-21. The earlier project's thesis and market choice were judged weaker than CapTrader's and development there was halted, but its *architectural pattern* is independently worth revisiting.

**Owners on review:** PM (scope-gate), Architect (module boundary impact), Trading Expert (edge impact), Reviewer (D3/D6 violation audit).

---

## The Pattern

The earlier project separates the single "Claude decision" call into three specialized agents orchestrated by LangGraph:

```
Fact Agent          — analyzes structured market signals (price, RSI, MAs, volume)
Subjective Agent    — analyzes unstructured signals (news, sentiment, narrative shifts)
Decision Core       — synthesizes both outputs + retrieved memory into the final decision
```

Each agent has:
- A dedicated, versioned prompt
- A Pydantic output schema
- Its own model choice (different agents can use different models/sizes)

The Decision Core is the only one that produces the execution-shaped output — the upstream agents produce *analyses*, not *actions*.

---

## What this would add to CapTrader

Today, `ai/claude_engine.py` makes one Claude call per candidate with a single prompt that has to reason about everything simultaneously: the congress disclosure, the technical filters, the macro context, any relevant historical reflections. That's a lot of load on one prompt.

A multi-agent version would look like:

| Agent | Input | Output |
|---|---|---|
| **Fact Agent** | Technical indicators, filter results, earnings calendar | Structured technical opinion (`bullish/neutral/bearish`, confidence, key concerns) |
| **Subjective Agent** | Congress disclosure + politician profile + sector narrative (Phase 3: news headlines) | Structured conviction opinion (`strong/moderate/weak`, thesis summary, risks) |
| **Decision Core** | Fact output + Subjective output + reflection context | Final BUY/SKIP with confidence, reasoning, thesis |

### Concrete benefits

1. **Smaller, better prompts.** Each agent's prompt is tightly scoped. Easier to evolve. Easier to A/B.
2. **Better observability.** You can log Fact vs Subjective disagreement as a signal. When they agree, higher confidence; when they disagree, flag for review.
3. **Reflection targeting.** Weekly reflection can surface which agent was more often right in which regime.
4. **Cost/latency tuning.** The Fact Agent could run on a cheaper/faster model (Haiku) since its job is structured pattern recognition; Decision Core stays on Sonnet.
5. **Cleaner testing.** Each agent can be unit-tested against a fixture of its own inputs in isolation.

### Concrete costs

1. **2–3× API cost per decision** (multiple calls per candidate).
2. **2–3× latency** (unless parallelized — LangGraph supports parallel branches for independent agents).
3. **More surface area for schema drift and prompt-version mismatches.**
4. **LangGraph introduces a new runtime dependency** that needs Architect justification per CLAUDE.md.
5. **Risk engine boundary must not leak.** Currently `risk_manager.py` takes one `ClaudeDecision`. Adding upstream agents must not tempt us into letting the risk engine read Fact/Subjective outputs directly — that would be a D6 violation (Claude dependency leaking into risk rules).

---

## Why this is Phase 3, not now

Per PERSONAS.md D1/D5 and CLAUDE.md rule #6 (no scope creep outside STORY_MAP.md MVP set):

- **No live-traded data yet.** We don't know if the *existing* single-prompt architecture works. Refactoring before we have a baseline is a pre-mature optimization.
- **Multi-agent architecture adds complexity without adding edge until the base edge is proven.** If the base system doesn't beat SPY, splitting the prompt into three prompts won't save it.
- **The friction of the Tinker Lockout applies here.** This is exactly the kind of "it would be better if…" change the Lockout exists to gate.

### Re-evaluation triggers

Only reconsider this proposal when **all** of the following are true:

- [ ] CapTrader has completed Phase 1 paper observation (14-day silence window + follow-on observation) with ≥ 3 months of data
- [ ] Phase 1 shows measurable alpha vs SPY
- [ ] Phase 2 live transition has completed per S11.1 prerequisites
- [ ] A specific failure mode has been identified in live data that the single-prompt architecture is demonstrably causing (e.g., Claude's confidence scores are uncalibrated because the prompt mixes too many concerns)
- [ ] A `CHANGE_HYPOTHESIS.md` entry has been written with falsifiable criteria for the refactor (what observable outcome would prove this change *didn't* help?)

If those five gates aren't met, the correct answer to "should we add multi-agent orchestration?" is **no, not yet**.

---

## If We Do This: Implementation Sketch

**Module impact:**
```
ai/
  claude_engine.py        → split into three:
  ├── fact_agent.py       (NEW)
  ├── subjective_agent.py (NEW)
  └── decision_core.py    (NEW — becomes what claude_engine.py is today)
  graph.py                (NEW — LangGraph state machine wiring)
  prompts.py              → gains per-agent loader methods
prompts/
  fact_agent.v1.md        (NEW)
  subjective_agent.v1.md  (NEW)
  decision_core.v1.md     (RENAME of claude_decision.v1.md)
```

**Risk engine:** unchanged. Still consumes one `Decision` Pydantic object from Decision Core. This is non-negotiable — the multi-agent split must not leak into `risk_manager.py`.

**Parallelism:** Fact and Subjective are independent; run them in parallel via LangGraph branches. Decision Core joins.

**Versioning discipline:** each agent's prompt version is tracked separately in `config.yaml` under `claude:`. `config_hash()` must include all three versions so config-change detection still works.

**Testing:** each agent gets its own `tests/test_<agent>.py` with input fixtures. The existing integration tests (`tests/test_sprint2_integration.py`) get extended with a multi-agent path.

---

## Non-Goals

This proposal is **not**:
- A recommendation to adopt ChromaDB for memory retrieval (current SQLite-based reflection is adequate; vector search is overkill for our memory volume)
- A recommendation to support multiple local models (Qwen, etc.) — we stay on Claude
- A recommendation to add Reddit/social sentiment as an input — that was the earlier project's weakest thesis and is not transferred
- A recommendation to move to crypto or any non-equities market

Only the **architectural pattern of splitting reasoning into role-specialized agents with a final synthesizer** transfers.
