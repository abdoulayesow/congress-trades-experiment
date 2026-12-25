# Final retrospective — CapTrader, April to September 2026

**Filed:** 2026-09-02, on the operator's acceptance of CH-032 `stop`.
**Covers:** the whole arc — Sprint 0 through the close-out. Supersedes nothing;
`PHASE1_RETROSPECTIVE.md` and `PHASE1_EXTENDED_RETROSPECTIVE.md` remain accurate
for their windows.
**Status:** the closing document of the trading program.

---

## Why this document exists

`VISION.md` §3 names the learning payoff as *"the primary and most reliable
return."* By that standard this project succeeded — but a return that is never
written down is not banked. Right now the learning is scattered across a
35-entry change ledger, five study documents, three strategy-review verdicts and
a database. This is the consolidation.

It is written to be useful to someone who was not here, including the operator
in a year. That means recording what was **wrong** at least as carefully as what
worked, because the wrong things are where the transferable content is.

---

## 1. The two verdicts

They should never be collapsed into one, and the temptation to collapse them is
exactly what would have kept this running.

| Goal | Verdict |
|---|---|
| **Supplemental income** (VISION §3) | **Failed, and unreachable within this thesis.** Not "unproven" — measured, five ways, with a detectability bound that makes further measurement pointless. |
| **A learning vehicle in AI-augmented systems** (VISION §3, *"primary and most reliable"*) | **Succeeded, completely.** The system produced four powered null results and accepted them. That is rarer than a profitable strategy. |

The project ends with the thing it called primary delivered in full, and the
thing it called secondary closed off. That is not a disappointing outcome. It is
the outcome an honest measurement apparatus produces when the hypothesis is
false — and building an apparatus honest enough to say so was the harder problem.

---

## 2. What was actually measured

Five independent nulls. The first four are ours; the fifth is not, and that
distinction carries most of the weight.

| # | Study | Finding |
|---|---|---|
| 1 | `SIGNAL_STUDY` | Raw congressional purchases predict nothing. **Powered at 5 days**; excludes >0.64%/signal. |
| 2 | `SELECTOR_STUDY` | The technical layer has no edge. Rank-IC 95% upper bound **below the Sharpe-0.30 bar at every horizon**, 123 clusters, 10.2 years. |
| 3 | `FULL_HISTORY_STUDY` | Their **interaction** is null under every estimator. MDE 0.495% over 123 rebalances. |
| 4 | `FILER_CONCENTRATION_STUDY` | **No politician subset clears zero at any floor.** The "just follow Pelosi" story does not survive measurement. |
| 5 | Baulkaran & Jain, *Economics Letters* 250 (2025) | **NANC and KRUZ show no significant risk-adjusted outperformance.** External, peer-reviewed, real money. |

### Why the fifth one matters more than the other four combined

Nulls 1–4 share one dataset, one collection path, one operator and one set of
instrument defects. A single bug in `data/congress.py` or the bar cache would
propagate through all four. **That makes them four measurements, not four
independent measurements** — and §5 below shows this project found exactly that
class of bug repeatedly.

Null 5 is a live, fee-bearing, professionally managed implementation of the same
thesis, running since February 2023, with better execution than we could achieve
and the *same* disclosure lag. It has no risk-adjusted alpha.

CapTrader differed from NANC only by **selecting a subset** of the same filings
and **timing exits**. Study 2 measured the selection layer as null. So the one
lever that could have separated us from a vehicle with no alpha was itself empty.

### The terminal finding

All five review lenses reached this independently, and no verdict changes it:

> At the effect sizes this strategy would need and the return variance it faces,
> **no test this system can run — raw or conditioned — resolves the question
> within a human lifetime.**

Concretely: VISION §7's 0.25%/signal bar needed **~11,800 non-overlapping
clusters** on the conditioned population — **720–985 years** — or n≈3,405 filing
events on the raw one, ~28 years, against the **121** pre-registered.

**This is the single most valuable thing the project produced.** It converts
"we haven't found an edge yet" — which invites another year of tuning — into
"the question is not answerable at this scale," which is a stopping condition.

---

## 3. The scorecard

Full detail and reproduction in `BENCHMARK_COMPARISON.md`.

| Window | CapTrader | SPY | Difference |
|---|---:|---:|---:|
| Full life, 2026-05-19 → 09-02 (recomputed to 10-17: +10.58% vs +4.02%, see `PROJECT_CONTEXT.md` §3) | +14.16% | +4.54% | +9.62 pp |
| **Post-MRVL, 06-05 → 09-02** (recomputed to 10-17: −9.27 pp) | **−2.71%** | +1.34% to +4.02% | **−4.05 to −6.73 pp** |

Also: maximum drawdown **−5.17%** against SPY's −3.36%, on *lower* volatility
(7.88% vs 12.38%) — worse on every risk-adjusted measure, and the low volatility
is mostly 14 flat days sitting in cash.

**The +14% is one event.** `+$17,340.85` of the `+$13,247.17` realized book is
MRVL — over 100% of all profit ever made — from two legs that opened four
minutes apart and closed four minutes apart on a single earnings catalyst
(**n = 1, not 2**), exited on a **10.28% trailing stop the operator set by
hand** against Claude's 16.0%. Ex-MRVL the book is **−$4,093.68** across three
cycles.

**The system's single profitable event was not produced by the system.** Any
reading of the equity curve that does not start there is wrong.

---

## 4. Lifetime totals

| | |
|---|---:|
| Congressional signals ingested | 2,054 |
| Filter evaluations | 13,070 |
| Claude calls | 160 (67 BUY / 60 SKIP / 33 WATCH) |
| Positions opened | 8 |
| Completed buy→exit cycles | 5 |
| Post-trade reflections | 20 |
| Risk rejections | 39 |
| Change hypotheses filed | 35 |
| Strategy reviews convened | 4 (CH-024, CH-031, CH-032, plus T-trigger work) |
| Tests | 586 + 1 xfail |

**The funnel's shape is the story.** 2,054 signals produced 160 Claude calls and
5 completed cycles. The system was starved of decisions from the beginning, and
that starvation — not the strategy — is what made live P&L permanently
uninformative. Five cycles against `RISK_RESEARCH` §3.5's floor of 30 means the
trading record was never going to settle anything, which is why the verdict
rests on the signal-level studies instead.

---

## 5. The most important lesson: nearly every result was an instrument artifact first

If this project transfers one thing to the next one, it is this. Over five
months, **the measuring apparatus was wrong more often than the hypothesis was
interesting** — and every single time, it was found by deliberate checking, never
by the number looking wrong.

| What looked like a finding | What it actually was | Found by |
|---|---|---|
| "The pipeline produces zero candidates" | Alpaca defaulted to the **SIP feed**, denied on the paper tier. Every ticker failed at market data. | CH-001 |
| "The bot is trading fresh disclosures" | The freshness clock read `disclosure_date`, not `transaction_date`. **July's 42/44 BUYs came from one filer at a median 122 days stale.** | CH-024 |
| "The volume filter is rejecting weak candidates" | It measured **elapsed session time**, not volume. On 2026-08-20, two tickers passed only because an in-progress bar had not materialized on IEX yet. **That day's single Claude call was manufactured by feed latency.** | CH-030 |
| "Claude's confidence threshold is tuned at 0.60" | **Structurally inert.** All 67 BUYs sat at 0.60/0.62; all 33 SKIPs at 0.65–0.70. At ≤0.62 it admits 100%; at ≥0.63 it rejects 100%. It never discriminated anything. | Enforcement audit |
| "`execution.enabled` is a governed state" — asserted in *three binding documents* | A bare YAML boolean. `grep -n "execution" strategy/phase_gate.py` returned **nothing**. The `--live` path had four gates; this had zero. | Enforcement audit → CH-033 |
| "CH-030's counterfactual is computable" — a method the panel adopted **twice** | `filter_results.value` is **TEXT** holding `f"ratio={...:.2f}x"`. Nobody checked the column type. | Enforcement audit |
| "The filters are deterministic" | **78% of re-evaluated signals changed a filter verdict on time-of-day alone.** | CH-031 item 8 |
| "The funnel collapsed — a dial needs widening" | One filer's batch expired. Candidates 315 → 18. **Nothing was wrong.** | Funnel investigation |
| "The audit trail records events" | One standing advisory had written **92 rows — 19.2% of every `system_event`.** An earlier 65-row instance had already caused a reviewer to misread the CH-022 evidence pack. | CH-034 |
| "The test suite is isolated" | `pytest` was writing **~1,200 lines into the live log**, including `TRADING HALTED: Drawdown 20.0% exceeded` and a partial-fill notice. **None of it happened.** | Test-isolation fix |
| "The must-not-delete artifacts are backed up" — asserted in the binding verdict | The 161 MB bar cache had **no off-tree copy at all**, and 123 MB of DB backups sat **inside the tree they protected**. | CH-035 |
| "The must-not-delete artifacts are backed up" — asserted again, in **CH-035's own verification**, and true the day it was written | It stopped being true the next day. The two insider studies wrote **~1.03 GB** the archive could not see, because `ARTIFACTS` named one directory and one *file*. The recorded mitigation was a comment telling a human to re-run the script. **Six weeks.** | CH-039 |
| "The program is closed" — accepted by the operator, enforced in code, true of every order | It was not true of every *judgment*. The gate sat one step too late in the pipeline, so the closed program kept making **53 Claude calls, returning 17 `BUY` verdicts** that the next step discarded, plus 6 weekly reflections on a funnel that could not lead anywhere. | CH-040 |

Thirteen instrument defects. **Several were assertions in binding documents that
the code did not honour** — the most dangerous category, because a false claim in
a governing document is trusted by every downstream reader and propagates into
verdicts.

### The rule this yields

> **Before believing a measurement, verify the instrument produced it — by
> reading the column type, the enum, the file, the feed. A number that agrees
> with your expectation is exactly as suspect as one that does not.**

The corollary the project learned the hard way: **a claim in a binding document
is not evidence.** Condition 6 said the caches were backed up. VISION §7 said
`execution.enabled` was governed. Both were false for months, and both were
found only when someone tried to *use* the claim rather than cite it.

**Added 2026-10-17, and it sharpens the corollary rather than repeating it:**
CH-039 is the same defect as CH-035 *in CH-035's own remedy*. The archival was
run, verified by SHA-256, and correct — and its 15 files still verify today.
What failed was the part addressed to a human: *"re-run it after any study that
extends the cache."* **A verification that has to be re-performed by someone
remembering to perform it is not a control, it is a note.** The only durable
form is one that fails loudly on a schedule nobody has to remember, which is
what `--check` on the daily backup unit now is. The same test applies to every
other condition-shaped promise in this repo: *what runs it, and what goes red?*

### And one defect in the review instrument itself

Not in the table above, because it is not a measurement defect: it is the only
one found in the *process* rather than in the code. It is also the one most
likely to transfer.

CH-038 went before two independent five-lens panels. The first raised **53
blocking conditions**. The revision discharged them — that is the second
panel's own finding, not the author's claim: the Architect and Reviewer each
found every one of their prior conditions closed, the Developer verified all
ten against source. **The second panel then raised 59 new ones, and five of its
six convergent findings were introduced by the revision itself.** The effort
ruling moved 13–16 days to 19–22 in the same pass.

The 5/5 convergent finding is the clearest instance: a config validator written
to answer the Architect's own AUTHORIZE condition would have aborted the
service at startup, violating CH-032 conditions 3 and 4 — the conditions that
keep the last open position tracked. **The remedy for one binding condition
broke another.**

> **A review process that generates defects at the rate it closes them is not
> converging, and the finding count across rounds is a verdict on the
> instrument, not a backlog to work through.**

This is the same shape as the agy-fence work in the same week, where six
security rounds on one file were a design verdict — *the hook should never have
been granting anything* — rather than six batches of bugs. In both cases the
answer arrived four rounds after the evidence did, because each round's
findings were read as instances. The control adopted for it is a **pre-committed
stopping rule** filed before the next attempt rather than after
(`docs/CHANGE_HYPOTHESIS.md`, CH-038 §21), on the
`docs/M1_PREDECLARATION.md` pattern.

#### The rule fired, eleven days later — 2026-10-17

Recorded here because a pre-registration that is never allowed to bite is
decoration, and this is the only one in the project's history that **cost
something when it triggered.**

The third revision was written. Before any panel saw it, **one** independent
Reviewer lens read it against the source and returned **eight blocking
findings in about nine minutes — five of them created by that revision.** The
two that decided it:

- the design **silently dropped the Tinker Lockout** — trend configuration sits
  outside `strategy_config_json()` and `check_tinker_lockout` has exactly one
  caller, inside the cycle the standalone job never enters — and the revision's
  own §23.5 presented this as a **benefit**;
- the orphan-stop detector would have **cancelled the program's own protective
  stop**, because it classifies by absence from our DB and the design writes no
  row — in the same document that claimed the design "needs no exemption in any
  detector, and never did".

The Trend Program was dropped, CH-038 and CH-038b closed `superseded`, VISION
Amendment A2 marked not implemented. **No S14 code was ever written.** Full
record and the closure's own falsification conditions:
`docs/CHANGE_HYPOTHESIS.md` §24.

Three things this adds to the lesson above, beyond confirming it:

1. **The count was never the signal.** §21's bar was written in conditions and
   panels. What actually fired it was one lens finding that a safety control
   had been removed and *praised*. A review that reads the removal of a control
   as a feature has stopped being a review, and no condition count detects
   that.
2. **It was the cheapest round of the three.** One lens, nine minutes, against
   five lenses twice. `docs/REVIEW_ECONOMICS.md` rule 1 — kill work earlier —
   and rule 3 — size the panel to blast radius — were both written the same
   week, and this is the first evidence they pay.
3. **The author could not see it.** Every one of the five revision-introduced
   findings is in text the lead wrote and had re-read. Two were arithmetic the
   lead had stated as "a falsifiable claim" one paragraph earlier and got
   wrong. The independent read was not a formality; it was the whole control.

---

## 6. What the governance apparatus caught

The change-hypothesis process is the part of this project that worked, and it is
the part worth reusing. Concretely, it caught:

- **A convening text that stated its own verdict.** CH-032's invocation asserted
  three merits findings as premises — one of which *was the question before the
  panel*. Re-issued neutrally. `STRATEGY_REVIEW.md` §4 now bans the pattern.
- **A verdict resolved toward the outcome its author wanted.** The **directional
  rule** — a pre-registration may be resolved early only toward the conservative
  branch, never toward re-entry — makes early stops self-authenticating and
  early re-entries impossible to smuggle. Two lenses made their votes conditional
  on it being recorded.
- **A binding test nobody could pass.** VISION §7's re-entry bar required a point
  estimate `SIGNAL_STUDY` had already excluded, tested the wrong population, and
  understated its own SE ~2× — biasing it toward **false re-entry**. Struck, and
  deliberately not replaced with another number.
- **Two of my own intermediate results, withdrawn before they propagated.** A
  "+1.508%, clears the floor" reading (unstable SE, truncated sample) and a "the
  sign has inverted" reading (one 33%-weight cluster). Both preserved in the
  record rather than deleted.
- **A pre-registration its own author refused to abandon** even while voting for
  the outcome that ended it — the dissent in CH-032, bounded and self-terminating
  rather than overruled.

The pattern: **the process repeatedly caught the orchestrator, including on the
side of the argument the orchestrator preferred.** That is the property that
makes it worth keeping.

---

## 7. What I would do differently

1. **Run the signal study before building the bot.** `SIGNAL_STUDY`,
   `SELECTOR_STUDY` and `FULL_HISTORY_STUDY` needed **no running service, no
   broker connection and no capital** — filings and prices are public,
   permanent, and reconstructible from a cold start. Every one of them could have
   been run in week one. Four months of engineering answered a question that a
   week of measurement would have closed. **This is the single largest
   correctable error.**
2. **Compute the benchmark from day one.** VISION nominated "not worse than SPY"
   as a Phase 2 metric and it was never evaluated, because `S10.2` was deferred
   to Phase 3. Five months of "is it working?" ran without the number that
   answers it. It took twenty minutes to compute.
3. **Instrument the instrument.** No alert fires on a degraded or empty ingest;
   `data/congress.py` fails silently. Given §5, the checks on the measuring
   apparatus deserved more care than the checks on the strategy.
4. **Treat a documented claim as a hypothesis.** Grepping for the enforcement
   behind three binding assertions took minutes and found all three false or
   uncomputable.
5. **Size the evidence bar before choosing the thesis.** The detectability
   bound — 720–985 years — was computable from published effect sizes and return
   variance *before any code was written*. Knowing the required n up front would
   have ruled out the thesis at the design stage.

---

## 8. What survives

Per CH-032 condition 6 — must not be deleted:

- `captrader.db` and its backups — the sole record of the experiment
- `research/` and its bar caches — the reproducibility artifact
- `research/data/archive/congress_bulk.csv.gz` — 115,207 rows, 2015–2026,
  regenerable **only** with a live Quiver key
- `tests/test_research_isolation.py` — the one test that stops `research/`
  becoming production, and which **must outlive the code it protects against**
- `prompts/*.md` — the only way to interpret `claude_logs.prompt_version`
- the document set

All are now verified off-tree on a second physical disk with a SHA-256 manifest
(CH-035). **No API key is revoked until that verification is re-run.**

And the part with value beyond this repository: a governed change process, a
deterministic risk engine properly separated from the model, full decision
traceability, a research harness that runs powered studies, and — most unusually
— **a documented record of five negative results that were accepted rather than
argued with.**

---

## 9. Closing

The system was built to answer whether a specific filter stack plus Claude's
judgment could extract residual signal from congressional disclosures. It
answered: **no, and the question cannot be resolved at this scale.**

It answered honestly, against the operator's own interest, with the evidence
preserved and the reasoning auditable by someone who was not here. Most retail
algorithmic-trading projects never produce a single falsifiable measurement.
This one produced five and then stopped, which is the harder half.

**The trading was the occasion. The apparatus was the product.**
