# REVIEW_ECONOMICS.md — what review costs, and how to spend it

**Status:** binding on the lead (Claude Code) from 2026-10-17.
Written after a session that spent roughly **1,000,000 Opus tokens** reviewing
three already-merged pull requests, at the operator's challenge: *"isn't this
too costly — the reason we are using agy is to optimize, right?"*, with the
constraint *"without losing quality."*

This document exists because review is the one activity on this project that
must not be made cheap by being made shallow. Every rule below was chosen
because the session's own evidence says it does not cost quality.

---

## 1. The finding that matters most

**This project's cost has never been the model. It has been reviewing work that
should not have been built.**

CH-038 (the Trend Program implementation hypothesis) has been before two
independent five-lens panels: ~10 Opus agents, 112 blocking conditions, an
effort ruling that rose from 13–16 days to 19–22 days — on a program that
**makes no outperformance claim** and that CH-038 §21's pre-registered stopping
rule may drop outright.

Five of the six convergent second-round findings were *introduced by the
revision answering the first round*. That is the signature of a process that is
not converging, and it is also the single largest line item in this project's
review spend.

> **Rule 1. Kill work earlier.** A decision that drops a workstream saves every
> review the workstream would have consumed. Before convening a panel, ask
> whether the thing being reviewed is going to ship at all.

---

## 2. Review before merge, never only after

The three post-hoc audits that prompted this document found, between them: one
defect that destroys the repository (`find . -- -delete`, allowed), five live
credential-read paths, and three binding documents asserting the opposite of
the code. All of it would have been found at the **same price** on a branch,
before merge, where the finding costs a force-push instead of a follow-up CH.

> **Rule 2.** The review happens on the branch. A post-merge audit is for a
> trigger — a defect found in production, a claim that failed when used, a
> panel condition — not a routine.

---

## 3. Lens count scales to blast radius, not to the filename

`CLAUDE.md`'s "anything touching `risk_manager.py` / `broker.py` /
`claude_engine.py` requires all five" was written for changes that could
**enable a trade**. Applied by filename, it put five Opus lenses on a 61-line
diff whose only effect is to *stop* a Claude call on a system with
`execution.enabled: false`.

| What the change can cause | Lenses |
|---|---|
| Can open, size, or exit a position; places or cancels an order; writes `.execution_authorized`; turns a gate on | **5** — PM, Architect, Trading Expert, Developer, Reviewer |
| On the live path but can only **remove or block** an action | **2** — Developer + Reviewer |
| Agent tooling, hooks, shell scripts, docs, CI | **1**, or the lead inline |
| A binding document's text, with no code | lead inline, plus the one lens that owns the claim |

> **Rule 3.** Size the panel by what the change can *cause*, and record the
> sizing in the CH entry so the choice is auditable.

---

## 4. Prefer the lenses that run experiments

Measured on this session: every defect found came from the two lenses that
**execute** — Developer (neuters a control in a scratch copy and reports red or
GREEN) and Reviewer (induces failures on real code paths and reports what the
pipeline did). The lenses that primarily re-read binding documents restate what
the lead can grep inline.

> **Rule 4.** Developer and Reviewer are the default pair. The other three are
> added when the question is genuinely one of scope, boundaries, or strategy
> correctness — not to fill a quorum.

This is not a licence to skip the five-lens panel where the project requires it
(`feedback_all_five_sign_off_in_ch`, STRATEGY_REVIEW §4, any strategy review
trigger T1–T8). Those are governance, not economy.

---

## 5. Opus where judgment is contested; Sonnet where retrieval is the work

The standing preference was *always* Opus for any lens. Narrowed:

| Work | Model |
|---|---|
| Neutering controls, inducing failures, multi-constraint trade-offs, dissent on a strategy review | **Opus** |
| Cross-checking a document against code, enumerating call sites, collecting file:line evidence, summarising a diff | **Sonnet** |
| Finding files, counting occurrences, locating a symbol | cheapest available |

> **Rule 5.** If the agent's output is a *judgment*, Opus. If it is a *lookup*
> that a human would verify by reading, Sonnet. When unsure, Opus — and say in
> the CH entry which was used.

---

## 6. Verify the findings that change a decision

The lead re-verifies subagent claims, because a subagent's confident NOTE is
indistinguishable in tone from its confident BLOCKING. But re-running a
docstring typo costs the same as re-running a repo-deleter.

> **Rule 6.** Re-verify, in order: anything BLOCKING; anything that will be
> written into a binding document; anything that contradicts a prior claim.
> Accept NOTE-level findings on the subagent's own evidence, and say that is
> what was done.

---

## 7. Context is paid on every turn

`CLAUDE.md` is re-sent in full on every single turn. At 23.8 KB it cost ~4,340
tokens per turn before this document existed. `docs/CHANGE_HYPOTHESIS.md` is
383 KB and must never be read whole — grep it for the `### CH-NNN` entry.

> **Rule 7.** `CLAUDE.md` carries prohibitions, gates and pointers. Narrative
> history, scorecards and architecture trees live in
> `docs/PROJECT_CONTEXT.md` and are read on demand. A prohibition is never
> moved out of `CLAUDE.md` to save tokens.

---

## 8. Fewer, denser turns

Each turn re-sends the system prompt, `CLAUDE.md`, the memory index and the
plan. Returning to the operator four times in one session for four separate
decisions pays that preamble four times.

> **Rule 8.** Batch decisions. Put every open decision in one message, each
> with a recommendation, and keep working on what is not blocked.

---

## 9. Use the implementer

`agy` exists to make *writing* code cheap: a different model family, driven
from a `docs/worknotes/TASK-*.md` spec, with the lead reviewing the diff and
running the bite tests. Quality is held by that gate, not by who typed the
code.

> **Rule 9.** A self-contained change with a written spec and an existing test
> suite goes to agy. The lead writes the spec, reviews the diff, and runs the
> suite — and never claims agy's tests pass without running them
> (`AGENTS.md` §5).

**One standing exception, by construction:** agy may not rewrite its own fence.
`.agents/hooks/guard.py` is on its denied-write list, and an implementer that
can widen its own cage is not fenced. Guard work is the lead's.

---

## 10. What this does not license

- Not a reason to skip the Reviewer lens before a commit touching the money
  perimeter (`feedback_reviewer_step`).
- Not a reason to accept a test that has not been shown to go red when its
  control is neutered, or to count an ineffective neutering as a pass
  (`feedback_verify_tests_bite`).
- Not a reason to assert a property instead of running it. The project's
  central lesson stands above every rule here: **a claim in a binding document
  is not evidence.**
