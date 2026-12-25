# TASK-003 — close two coverage gaps in the CH-040 tests

**Scope: `tests/test_pipeline.py` only. No production module is touched.**
If you find yourself editing anything under `core/`, `data/`, `strategy/`,
`ai/`, `execution/` or `monitoring/`, stop — the spec is wrong, write
`docs/worknotes/BLOCKED-003.md`.

## Background you need, and may verify but must not act beyond

CH-040 moved the pipeline's execution gate above Step 4, so when entries are
blocked the Claude call is skipped. Two independent review lenses audited the
merged commit and found the tests sound but under-asserted in exactly two
places. Both findings are reproduced below with the evidence. Your job is to
close them and nothing else.

Useful orientation (read-only):
- `tests/test_pipeline.py` lines 20-60 hold `_PATCHES`, the mock registry. The
  mock named `congress_store` is `data.congress.store_signals` — the only
  function that writes the signal series.
- `class TestExecutionKillSwitch` begins near line 323.

## Change 1 — `test_execution_disabled_still_screens_and_stores` does not test storage

The test is named "...and stores" and its docstring says it keeps the signal
series continuous "so a strategy review that reopened the question would find
no hole in it". Its only assertions today are
`pipe.quality_gate.assert_called_once()` and `pipe.bars.assert_called_once()`.
**The write itself is never asserted.**

**Do:** add an assertion that the signal store was called exactly once, using
the existing `congress_store` mock, placed with the other assertions at the end
of the test. Do not change the test's name, its docstring, its setup, or any
existing assertion.

## Change 2 — `test_blocked_entries_still_monitor_stops` is a near-duplicate

Its four assertions are identical to the pre-existing
`test_execution_disabled_still_monitors_stops_and_reflections` in the same
class. The only difference is that it calls the `_signal_through_to_step_4`
helper first — and then asserts nothing about Step 4, so it does not
distinguish "Step 4 was skipped and Steps 6-7 still ran" from "entries were
disabled and Steps 6-7 still ran", which was already covered.

**Do:** add one assertion proving the Claude call was skipped on this path, so
the test establishes the thing its docstring claims. Use the `claude` mock.
Keep the existing four assertions and the helper call. Do not rename the test
and do not delete the other one.

## Constraints

- Match the surrounding style exactly: same assertion idiom, same ordering
  convention, same comment density. Add a short comment only where a reader
  would otherwise ask "why this assertion".
- Do not add a helper, a fixture, a parametrisation, or an import.
- Do not touch any other test.
- Do not run pytest — you cannot, and the lead runs it (`AGENTS.md` §5).
- Do not commit, stage, branch or push. Leave the work uncommitted.

## Done means

`git diff` shows changes to `tests/test_pipeline.py` only, adding exactly two
assertions (plus at most two short comments). Your final report states the two
line numbers you changed and, for each, which mock you asserted on and why that
mock is the right one.
