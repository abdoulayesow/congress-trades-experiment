# TASK-004 — close two fail-safety gaps in the execution authorization gate

**Scope: `strategy/phase_gate.py`, `core/scheduler.py`, and tests. Nothing
else.** If you find yourself editing `core/pipeline.py`, `config.yaml`, or
anything under `data/`, `ai/`, `execution/` or `monitoring/`, stop — the spec
is wrong. Write `docs/worknotes/BLOCKED-004.md` saying why and change nothing.

This is CH-041. Both gaps were reproduced against the live code before this
spec was written; the evidence is given so you can re-verify, not so you can
re-litigate.

## Orientation (read-only)

- `strategy/phase_gate.py:148` — `EXECUTION_AUTHORIZATION_FILE = Path(".execution_authorized")`
- `strategy/phase_gate.py:156` — `validate_execution_authorization() -> list[str]`
  returns a list of reasons entries may **not** open; empty list means
  authorized. An unreadable or unparseable marker must therefore produce a
  **non-empty** list, never an empty one and never an exception.
- `strategy/phase_gate.py:191` — `authorizing_change_id() -> str | None`, used
  for logging only.
- `core/scheduler.py:75` — `_weekly_reflection_job`, the Layer 3 weekly
  reflection. It makes a Claude call.

## Gap 1 — a non-UTF-8 marker file aborts the whole pipeline cycle

Both functions wrap `read_text()` in `except OSError`. `UnicodeDecodeError`
subclasses `UnicodeError`, which subclasses `ValueError` — **not** `OSError` —
so it is not caught and propagates out.

Reproduced with a marker whose first bytes are `\xff\xfe`:

```
validate_execution_authorization RAISED UnicodeDecodeError
authorizing_change_id            RAISED UnicodeDecodeError
```

The call site, `core/pipeline.py:374-380`, is not inside a `try`. The exception
therefore escapes `run_pipeline_cycle`, so Step 6 (stop detection) and Step 7
(post-trade reflections) at `core/pipeline.py:599-622` never run. Those are
CH-032 conditions 3 and 4 — the service exists right now to record the
remaining position's fill and its Layer 2 reflection. A corrupt marker file
must not be able to stop that.

**Do, in `validate_execution_authorization`:** widen the `except` so a decode
failure is caught alongside `OSError`, and return a reason naming the file and
the error — the same shape as the existing `OSError` branch. The marker is
treated as **not** authorizing. Do not use `errors="replace"` or any other
lossy decode: silently repairing the bytes would let a corrupt marker
authorize entries, which is the opposite of the required direction.

**Do, in `authorizing_change_id`:** widen its `except` the same way so it
returns `None` rather than raising. It is a logging helper; it must never be
the reason a cycle dies.

Use one `except` clause naming both exception types. Do not add a bare
`except`, and do not catch `Exception` — the project forbids both
(CLAUDE.md, Developer lens).

## Gap 2 — Layer 3 is gated on the config flag but not on the authorization

`_weekly_reflection_job` returns early when `not config.execution.enabled`.
The pipeline gates entries on **two** conditions: the config flag *and*
`validate_execution_authorization()` returning empty. Layer 3 checks only the
first. So with `execution.enabled: true` and no `.execution_authorized` file,
entries are correctly blocked but the weekly Claude call still runs — paying
to reflect on a program whose entries are unauthorized. CH-040's whole point
was to stop paying for judgment nobody can act on.

**Do:** extend the existing early-return in `_weekly_reflection_job` so the
reflection is also skipped when `validate_execution_authorization()` returns a
non-empty list. Keep `reset_weekly_cost()` running before the check in every
case — the weekly accounting must stay continuous, which is why it is already
placed above the existing return. Log the skip with the reasons, matching the
existing log line's style. Import `validate_execution_authorization` from
`strategy.phase_gate` the same way the module's other function-local imports
are done.

## Tests — add to the existing files, do not create new ones

In `tests/test_phase_gate.py`:

1. A test that writes a marker file containing invalid UTF-8 bytes and asserts
   `validate_execution_authorization()` returns a **non-empty** list — i.e. it
   neither raises nor authorizes. Write the bytes with `write_bytes`, not
   `write_text`.
2. A test that the same marker makes `authorizing_change_id()` return `None`
   rather than raise.

Follow the existing tests' idiom for relocating the working directory — read
how `test_the_real_working_tree_is_not_authorized` and its neighbours set up,
and reuse that mechanism exactly. Do not add a fixture to `conftest.py`; you
may not write that file.

In the scheduler's test file (find it; do not create one if it exists):

3. A test that `_weekly_reflection_job` makes no Claude call when
   `execution.enabled` is true but the authorization marker is absent, and that
   `reset_weekly_cost` is still called. Mock the Claude-calling function the
   way the existing tests in that file mock it.

## Constraints

- Match surrounding style exactly: type hints, the existing log-message voice,
  comment density. Where you add a comment, say *why*, not *what*.
- No new dependency, no new helper module, no change to any function signature.
- Do not reformat, reorder or re-wrap lines you are not changing.
- **Do not run pytest** — you cannot, and the lead runs it (`AGENTS.md` §5).
  Do not state or imply that tests pass.
- **Do not commit, stage, branch or push.** Leave the work uncommitted.

## Done means

`git diff` shows only `strategy/phase_gate.py`, `core/scheduler.py`,
`tests/test_phase_gate.py` and the scheduler test file. Your final report
states, for each of the three tests, **which line of production code it pins**
and **what you would delete to make it go red**. If you cannot answer that for
a test, the test is not worth having — say so instead of padding.
