# Enforcement and Measurement Audit — 2026-09-02

**Type: EVIDENCE. This is not a CH.** Nothing here changes config, prompts, code
or the database. No dial is proposed and none should be inferred.

**This document does not classify whether any finding fires a trigger.**
`STRATEGY_REVIEW.md` §2's T8 scope note allocates that call explicitly: *"the
Reviewer classifies whether T8 fires, never the lens that filed the evidence."*
These findings were produced by the 🏗️ Architect lens and re-derived by the
session that filed them, so both parties are disqualified from ruling on them.
The classification is left open deliberately.

Three findings, one shape: **a claim the record relies on does not hold as
implemented.** Each is stated with the command that reproduces it.

---

## Finding 1 — `execution.enabled` is not a governed state; it is a bare boolean

### The claim in the record

CH-031 item 1 (verdict, 2026-08-08):

> `execution.enabled = false` becomes a governed state. Reversal requires a
> strategy review, not a CH and not an operator flag.

It was promoted into `VISION.md` §7 **specifically so it would sit in a binding
source-of-truth document** rather than the subordinate governance one. CH-032
condition 5 reaffirmed it. `STRATEGY_REVIEW.md` §4 now carries it as a forbidden
move with an explicit precedence line.

### What the code does

Nothing enforces it.

- **`strategy/phase_gate.py`** — `grep -n "execution" strategy/phase_gate.py`
  returns **no matches**. `validate_live_prerequisites()` checks only that six
  risk parameters are non-zero (`drawdown_halt_pct`, `drawdown_warning_pct`,
  `drawdown_critical_pct`, `max_position_size_pct`, and others). It never
  mentions `execution.enabled`, the §7 entry gate, or its 0.25% / 0.121% bars.
- **The flag has exactly one consequential read**, `core/pipeline.py:383`:
  ```python
  if not trading_halted and not config.execution.enabled:
  ```
  The only other production references are cosmetic — `core/pipeline.py:51`
  (startup banner string) and `monitoring/console.py:216` (display).
- There is no gate function, no review check, and no confirmation artifact.

Reversal therefore requires editing one YAML boolean and restarting. Because
`deployment/captrader.service` sets `Restart=on-failure` with
`WorkingDirectory` on the live tree, that is a two-line operation.

### Why this is not merely untidy

Compare the `--live` path, which the project defends with **four** independent
mechanisms: `ALPACA_PAPER=false` in `.env`, the `--live` CLI flag,
`validate_live_prerequisites()`, and an interactively-written `.live_confirmed`.

**The switch that is more likely to be flipped by a future operator has zero
gates.** PERSONAS.md requires defenses *"enforced by the system itself, not by
the operator's willpower."* This one is enforced by a paragraph.

Two concluded strategy reviews (CH-031, CH-032) rest on this claim.

### Reproduce

```
grep -n "execution" strategy/phase_gate.py
grep -rn "execution\.enabled" --include=*.py . | grep -v tests/ | grep -v research/
```

---

## Finding 2 — the CH-030 counterfactual is not computable from the column it names

### The claim in the record

CH-030's decisive argument, **adopted by the panel twice**, is that the volume
threshold can be evaluated without shipping a change:

> you can measure 0.7 without shipping 0.7 — compute the 0.5 / 0.7 / 0.8 / 1.0
> counterfactuals offline from `filter_results.value`.

### What the column is

`filter_results.value` is **TEXT**, and it stores a *rendered display string*,
not a number. `strategy/technical.py:151` writes it as:

```python
value=f"ratio={snapshot.volume_ratio:.2f}x"
```

Sample rows: `ratio=0.58x`, `ratio=0.34x`, `ratio=0.47x`, `ratio=0.28x`.

Two consequences:

1. **Two-decimal quantization.** Any ratio below 0.005 renders `ratio=0.00x` and
   is unrecoverable. **100 of 2,614 volume rows are exactly `ratio=0.00x`.**
2. **The loss is almost entirely on one scan.** Split by scan hour:

   | Scan | Evaluations | `ratio=0.00x` | Volume passes | Pass rate |
   |---|---:|---:|---:|---:|
   | Morning (13:00 UTC / 09:35 ET) | 1,066 | **98** | 25 | **2.3%** |
   | Afternoon (17:00 UTC / 13:00 ET) | 1,548 | 2 | 228 | **14.7%** |

   The morning scan holds 98 of the 100 destroyed values, because that is where
   the in-progress-bar defect concentrates.

### Why it matters

The counterfactual is sound on afternoon rows and **degraded precisely where the
defect it is meant to measure lives**. A counterfactual computed over the whole
table would silently treat 98 unrecoverable morning rows as genuine zeros.

This does not overturn CH-030's diagnosis — the direction and magnitude of the
partial-bar defect are established by other means. It invalidates the specific
*method* the panel relied on to avoid shipping a change, and that method was
load-bearing in two separate deliberations. Nobody checked the column's type.

### Reproduce

```sql
PRAGMA table_info(filter_results);
SELECT COUNT(*) FROM filter_results WHERE filter_name='volume' AND value='ratio=0.00x';
```

---

## Finding 3 — `confidence_threshold` is structurally inert

### The claim in the record

CH-010 (2026-05-18) lowered `confidence_threshold` from 0.7 to 0.6 as a
parametric change with an observation window, i.e. as a dial with a range.

### The full distribution of every Claude decision ever logged (n=160)

| Action | Confidence values (count) | Total |
|---|---|---:|
| **BUY** | 0.60 (×16), 0.62 (×51) | **67** |
| **SKIP** | 0.20 (×1), 0.35 (×19), 0.60 (×5), 0.62 (×2), 0.65 (×26), 0.70 (×7) | 60 |
| **WATCH** | 0.40 (×3), 0.45 (×25), 0.50 (×1), 0.55 (×4) | 33 |

**No BUY has ever exceeded 0.62.** Meanwhile **33 SKIPs sit at 0.65–0.70**,
above every BUY the system has ever emitted.

Therefore:

- at any threshold **≤ 0.62**, the gate admits **100%** of BUYs;
- at any threshold **≥ 0.63**, it rejects **100%** of BUYs.

There is no intermediate setting, and there never was. The field types as a
float and behaves as a boolean. CH-010 was filed and shipped as a parametric
change to a parameter that cannot take a parametric effect.

Note also that confidence **does not separate the action**: SKIPs exist at 0.60
and 0.62, the same values as every BUY. Whatever discrimination Claude performs
is carried in `action`, not in `confidence`.

This is recorded as a finding, **not as an argument for moving the dial.**
"The threshold isn't doing anything, so let's set it somewhere useful" is an F1
Tinkerer's Trap move wearing this analysis as a costume.

### Reproduce

```sql
SELECT action, confidence, COUNT(*) FROM claude_logs GROUP BY action, confidence ORDER BY action, confidence;
```

---

## Related, already recorded elsewhere — not re-filed here

- **The volume in-progress-bar defect** is CH-030, parked. Its non-determinism
  across tickers (feed-materialization race: on 2026-08-20 both NICE and ESAB
  fetched 204 bars at 08:35 while 25 of 29 fetched 205, and both flipped verdicts
  by noon) is pinned as an executable assertion by
  `tests/test_filter_invariance.py::test_volume_filter_is_invariant_to_bar_completeness`
  (`xfail(strict=True)`).
- **M3 is not merely underpowered — it is forbidden to report.**
  `STORY_MAP.md:503` (S13.1 acceptance criteria) suppresses t-statistics below
  **20 clusters**. The BUY arm has **10 filer-day clusters across 67 calls, 54 of
  them from Alan Armstrong's single 2026-07-21 disclosure**; SKIP has 7 and WATCH
  6. All 160 calls together give 21.
- **D2's baseline** (`system_state.clean_config_hash`) has been stale since
  2026-06-03 and the lockout has been in continuous advisory alarm since.
