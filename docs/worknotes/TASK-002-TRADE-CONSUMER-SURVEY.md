# TASK-002 — survey: who reads the trade tables, and what breaks when a second program writes to them

**Type:** read-only survey. **No code changes.** No CH required — nothing in
this task modifies behaviour.

## 1. Why this exists

Today every row in the trade tables came from one place: the congressional
program. A second program (a monthly trend rule on SPY) is being designed, and
its positions will be written to the **same tables**. Before any of it is
built, we need to know exactly who reads those tables and which of them would
silently start counting, averaging, or gating on rows that are not
congressional trades.

This survey becomes a section of the implementation change hypothesis. It is
the input to the design, not a report on a design that already exists.

## 2. Deliverable

One file: `docs/worknotes/SURVEY-002-trade-consumers.md`. Nothing else.

## 3. What it must contain

### 3.1 The consumer table

Every call site in the repository that reads trade rows — open positions,
closed positions, counts, aggregates, P&L, win rates, streaks, anything.
Start from `data/database.py` (the only SQLite access point) and follow every
caller of every function that queries a trade table.

| # | `file:line` | Function | Table + the actual `WHERE` clause, quoted | What the result is used for | Verdict |
|---|---|---|---|---|---|

`Verdict` is exactly one of:

- **CONTAMINATED** — a trend-program row would change this result, and the
  change would be wrong.
- **SAFE** — a trend row cannot change this result. Say why in one clause.
- **DEPENDS** — you cannot tell from the code alone. Say precisely what
  determines it.

Quote the real predicate from the source. Do not paraphrase it, and do not
write a `WHERE` clause that is not in the file.

### 3.2 Concrete failure, per contaminated consumer

For every row you marked CONTAMINATED, one sentence naming the **wrong outcome
a person would see** — a number on a report, a gate that opens or closes, an
alert that fires or does not. Not "it would be affected".

### 3.3 Measurement integrity

There is an accepted governance condition that keeps this service running until
a target number of *completed trade cycles* has been observed. Find the code
that produces that count. Report:

- its `file:line` and exact query
- whether a trend-program position closing would increment it
- what the count is currently used to decide

Also: does anything in the benchmark / performance comparison path read the
same rows?

### 3.4 Broker-truth consumers

Some safety code deliberately compares **broker state against broker state**
and never consults our database. List those separately with `file:line` and the
line that proves it. They are the consumers a database column cannot poison,
and knowing which ones they are is the point of this section.

### 3.5 What you could not determine

Anything you could not classify, could not find, or found ambiguous. An honest
gap here is worth more than a confident guess.

## 4. Constraints

- **Read-only.** Change no code, no test, no configuration.
- Do not propose a fix, a schema change, or a design. Not even in passing.
  The design decision is the lead's and is already partly made; an unprompted
  suggestion here would contaminate the review.
- Do not run shell commands.
- Cite `file:line` for every claim. A claim without a citation is the exact
  failure mode this repository is trying to stop.
- Do not guess how many consumers there are, and do not stop when the list
  "looks complete". Follow the callers.

## 5. Report

The six headings in `AGENTS.md` §9. Under **Assumptions**, list every place you
decided a consumer's verdict on judgement rather than on something the code
states outright.
