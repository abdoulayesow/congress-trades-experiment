---
name: story-check
description: Validates a story ID against STORY_MAP.md. Reads acceptance criteria, confirms MVP status, checks sprint order, and reports whether prerequisites are met. Use with a story ID like "/story-check S3.2".
allowed-tools: Read, Grep, Glob, Bash(git log:*), Bash(git status:*)
---

# Story Check Skill

## Overview

Validates a user story before implementation begins. Reads `docs/project/STORY_MAP.md`, confirms the story exists, checks its MVP status, verifies sprint ordering, and outputs the acceptance criteria as a checklist.

## When to Use

- Before starting any new story implementation
- When the operator asks "what's next?" or "can I start S3.2?"
- To verify a story is complete (pass each acceptance criterion)

## Instructions

### Step 1: Parse the Story ID

The user provides a story ID (e.g., `S3.2`, `S1.1`, `S5.6`). Extract the section number and story number.

### Step 2: Read STORY_MAP.md

Read `docs/project/STORY_MAP.md` and find the story by its ID.

If the story ID does not exist, report: "Story [ID] not found in STORY_MAP.md. Available stories are in sections S1 through S12."

### Step 3: Check MVP Status

Report the story's status:
- **MVP** — eligible to build
- **Post-MVP** — not in scope for current phase, do not build
- **Cut** — explicitly removed from scope, do not build

If Post-MVP or Cut, stop here with a clear refusal.

### Step 4: Check Sprint Order

Map the story to its sprint:

| Sprint | Stories |
|--------|---------|
| 0 — Foundation | S1.1–S1.4 |
| 1 — Data Pipeline | S2.1–S2.4, S3.1–S3.7 |
| 2 — AI + Risk | S4.1–S4.4, S5.1–S5.6 |
| 3 — Execution + Monitoring | S6.1–S6.5, S7.1–S7.3, S8.1–S8.3 |
| 4 — Risk Events + Phase Controls | S9.1–S9.3, S10.1, S11.1–S11.2, S12.1–S12.2 |

Check if earlier sprints are complete by looking for evidence in the codebase (files exist, tests pass). If earlier sprints appear incomplete, warn the operator.

### Step 5: Output the Acceptance Criteria

Quote the story's acceptance criteria verbatim as a checklist:

```
## Story [ID]: [Title]
Sprint: [N]
Status: MVP

### Acceptance Criteria
- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Criterion 3
...

### Module Placement
Based on the architecture, this story likely touches:
- [module/file.py] — [reason]

### Ready to implement: YES / NO
[If NO, state what's blocking: prerequisite sprint incomplete, story is Post-MVP, etc.]
```

### Step 6: Verify Completion (if asked)

If the operator asks to verify a story is done, walk each criterion and check the codebase for evidence:
- Read the relevant files
- Run tests if they exist
- Report PASS/FAIL per criterion
