---
name: captrader-task
description: >-
  Procedure for executing a CapTrader task spec (docs/worknotes/TASK-*.md).
  Use whenever the request names a TASK- file, or asks to implement, change,
  test or document anything in this repository. Covers the read-first order,
  the blocked-task path, how to write a test that bites, and the required
  final report.
---

# Executing a CapTrader task spec

## 0. Before anything

Read `AGENTS.md` at the repository root. It is the fence. Everything below
assumes it.

If no `docs/worknotes/TASK-*.md` has been named, **stop and ask for one**. No
spec, no code. Do not reconstruct a spec from the chat.

## 1. Read in this order

1. The task spec itself, twice. The second read is for the constraints, which
   is where the spec's real content lives.
2. Every document the spec cites, at the sections it cites.
3. **The actual code the spec claims something about.** This is not optional
   and it is the step that matters most here. This repository has a documented
   history of binding documents asserting properties the code did not have —
   `docs/FINAL_RETROSPECTIVE.md` lists eleven of them. If the spec says "the
   detector compares broker state to broker state", open the detector and
   confirm it before you write a line that depends on it.
4. The neighbouring code you are about to sit beside — for style, naming,
   error handling, and test idiom.

## 2. If the spec is wrong

Symptoms: it contradicts a source-of-truth document; it names a function,
column, or config key that does not exist; it assumes behaviour the code does
not have; two of its requirements cannot both hold.

Then: **change nothing.** Write `docs/worknotes/BLOCKED-<task-id>.md`:

```markdown
# BLOCKED — <task id>

## What the spec says
<quote it, with the spec's own section number>

## What the code does
<file:line, and the actual code>

## Why they cannot both be true
<the contradiction, in two or three sentences>

## What I did not do
<the spec items left untouched>
```

Then report BLOCKED and stop. Do not repair the spec yourself, do not pick the
reading you prefer, and do not implement "the obvious intent". Reporting a
blocked task early is the single most valuable thing you can do in this
repository.

## 3. Implementing

- One spec item at a time, in the spec's order.
- Stay inside the files the spec names. A file the spec did not name is a
  signal that you have misread the spec — re-read it rather than widening.
- New behaviour goes in **new functions**. Do not widen an existing function's
  responsibility to accommodate a new caller, and never edit a function the
  spec did not name.
- Type hints on every signature. Pydantic across module boundaries. No bare
  `except`. Fail safe, never fail open.
- No dial gets tuned, no filter gets widened, no prompt gets swapped. Those are
  governed changes and are never in scope for an implementer.

## 4. Writing a test that bites

A passing test proves nothing until someone has watched it fail. Assertions
pass vacuously all the time — because the code path never reached them,
because the mock swallowed the call, because the fixture made the condition
impossible.

For every test that guards a safety property:

- Write it so a **single line** in the production code can be neutered to make
  it go red.
- Name that line in your report: file, line, and the exact edit that should
  break it.
- Prefer asserting on the **call to the broker** over asserting on internal
  state. Internal state can be right while nothing reaches Alpaca.
- If you cannot name a neutering line, say so explicitly. That is a finding,
  not a failure — it usually means the test is asserting something that cannot
  vary.

You do not run the suite. The lead runs it, and the lead performs the
neutering. Your job is to make the neutering obvious.

## 5. Reporting

Never write "tests pass", "verified", "working", or "correct". You cannot run
the suite and you are not the reviewer. Report what you **wrote**, and report
every place you guessed.

Use the six headings in `AGENTS.md` §9: Files changed · Spec items done · Spec
items not done · Bite lines · Noticed but not touched · Assumptions.

The "Assumptions" heading is not a formality. Every ambiguity you resolved
silently is a defect the reviewer cannot see. List them even when you are
confident, especially when you are confident.
