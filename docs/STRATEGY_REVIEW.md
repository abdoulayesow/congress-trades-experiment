# Strategy-Review CH Framework

> **Status: ACTIVE. Pre-drafted 2026-07-03 (CH-022 observation Day 5); first fired
> 2026-08-01.** Three reviews have been convened under it: **CH-024** (T5,
> 2026-08-01), **CH-031** (T3, 2026-08-08) and **CH-032** (T5, 2026-08-15). The
> document is not itself a CH and changes nothing about the running system by
> itself, but its §4 forbidden moves and §5 process are binding on every review run
> under it.
>
> It was written while nobody was upset about a dry spell, precisely so it could
> not be softened later by a frustrated operator looking for permission to tinker.
> That no review has ever been convened on an *edge* trigger is itself a finding:
> the three that fired were operator discretion (×2) and a CH verdict's diagnosis,
> because T6 was unreachable as drafted and T8 did not exist. Both are addressed in
> §2 per CH-031 items 5 and 6.
>
> This is a governance/process document, not one of the four binding
> source-of-truth documents (VISION, PERSONAS, STORY_MAP, RISK_RESEARCH). If it
> conflicts with them, they win.

---

## 1. Purpose

The CH process (D1, `docs/CHANGE_HYPOTHESIS.md`) governs *parametric* changes: one
dial, one falsifiable hypothesis, one observation window. It has no vocabulary for
the question that sits above the dials: **is the thesis itself — congressional
disclosures as primary signal, validated by technical filters and Claude judgment,
executed as swing trades — capable of producing enough flow, at positive
expectancy, to be worth running?**

A strategy review answers that question. It is deliberately heavier than a CH and
deliberately rarer: it is triggered by evidence that dial-tuning has been exhausted
or that the thesis is losing, not by impatience.

The existing pre-commit clauses route here:

- **CH-022 "anti-F2" pre-commit** (`docs/CHANGE_HYPOTHESIS.md`, CH-022): if
  falsification (a) fires — fewer than 10 Claude calls in 30 trading days — "the
  next action MUST be a strategy-review CH (revisit thesis: is
  congressional-trading-as-primary-signal viable at our cadence?), NOT a CH-023
  that further loosens a parameter." The same clause supplies the
  two-consecutive-structural-CH-failures condition (trigger T2 below).
  *Naming note:* per PERSONAS.md, the temptation this clause blocks — loosening a
  dial during a dry spell — is an **F1 Tinkerer's Trap / F3 Volume Trap** event;
  the clause's "anti-F2" label predates the F1/F2 attribution correction recorded
  in CH-023.
- **CH-023 anti-F1 pre-commit**: if D2's implementation shape proves wrong (its
  genuine-failure falsification conditions — see trigger T4's scope note), the
  next action is a strategy-review escalation, not a CH-024 loosening the trigger
  threshold.
- **Phase 1-extended retrospective §6 kill-switch**: if CH-018 resolved rejected
  while the funnel still showed 0 Claude calls, the operator and Architect convene
  to author a strategy-review CH rather than continuing observation.

## 2. Mandatory triggers

A strategy review MUST be convened (not "may be considered") when any of the
following fires. The operator pre-commits to these; discovering a trigger and not
convening is a process violation on par with a silence-window breach.

| # | Trigger | Source |
|---|---------|--------|
| T1 | CH-022 verdict resolves falsification (a): <10 Claude calls in 30 trading days (window opened 2026-06-29 09:35 ET; verdict ~2026-08-07) | CH-022 pre-commit clause |
| T2 | Two consecutive structural CHs (funnel-shape changes, not dial nudges) fail with no new BUYs between them | CH-022 pre-commit clause |
| T3 | Any CH verdict whose diagnosis is "upstream choke unmoved by downstream tuning" — the dial moved, the funnel didn't | CH-018 precedent (volume filter widened, 0 Claude calls followed) |
| T4 | CH-023 genuine-failure falsification — conditions (a) or (d); condition (b) is the bar-met success case and does NOT trigger. **Scope carve-out:** T4 convenes a *scoped D2-implementation review* (was advisory-plus-bless the right shape?), not a full thesis review — §3's thesis questions don't apply, but §4's forbidden moves and §5's process do | CH-023 anti-F1 clause |
| T5 | Operator discretion, invoked explicitly in writing | This framework |
| T6 | **Edge failure**, on either arm, whichever arrives first: **(a) measured —** a powered, event-clustered signal-level test of the population the funnel *admits* returns a null at the horizon the strategy actually trades; **(b) realized —** ≥30 completed trade cycles (the CLT sample floor cited in `RISK_RESEARCH.md` §3.5) with negative aggregate expectancy, or win rate persistently below the envelope's assumed floor. "The thesis expressed itself and it loses" routes here, never to another dial. **See the T6 scope note below — arm (a) does not fire on the raw disclosure population** | Trading Expert panel, 2026-07-03; arm (a) added per CH-031 item 5 |
| T7 | **Kill event:** the 20% portfolio-drawdown auto-halt (`risk.drawdown_halt_pct`) fires. A portfolio-level halt convenes a thesis review before any restart-and-resume | Trading Expert panel, 2026-07-03 |
| T8 | **Premise invalidation:** an analysis, internal or external, that invalidates a premise the thesis rests on. Fires when a filed EVIDENCE document (i) bears on a premise named in `VISION.md` §1 or §7 or in the stated rationale of a shipped CH, **and** (ii) either excludes the effect size that premise requires — stating its own MDE or CI — or demonstrates a defect in the instrument that produced a conclusion already relied upon. **See the T8 scope note below** | CH-031 item 6, filling the gap named in `SIGNAL_STUDY.md` §5.3 |

Boundaries on the triggers:

- A strategy review MUST NOT be convened merely because the bot is quiet inside an
  active observation window. Silence during observation is data being collected,
  not a malfunction.
- T1's "10 Claude calls" (a *failure* threshold over CH-022's 30-day window) and
  the Phase 1-extended retrospective §6 "≥10 Claude calls" (a Phase 2 *readiness*
  gate over a different window) share a number but partition different questions.
  They are complementary, not the same test.
- **A trigger added after the evidence that would have fired it is not applied
  retroactively.** Newly-written triggers govern future evidence. A concluded
  review keeps the trigger it was convened under (CH-032 remains a T5), and no
  review may be reopened on the grounds that a better-fitting trigger now exists.

### T6 scope note — which population arm (a) tests

Arm (a) fires on the **admitted** population: signals that clear the screener and
the technical filters, reconstructed deterministically over the full disclosure
archive. It deliberately does **not** fire on the raw disclosure population, which
is what `SIGNAL_STUDY.md` §5.2's draft replacement proposed. The distinction is
load-bearing: the system has never claimed an edge in raw disclosures — its thesis
is the *conjunction* of disclosure and technical setup — so a raw-population null
falsifies a claim nobody made. Arm (a) as written is the narrower test, and the
only one whose null contradicts the thesis rather than a strawman of it.

Three conditions on arm (a), all required:

1. **Powered, and it must say so.** The test states its minimum detectable effect
   or the confidence interval on its estimate. A result that merely fails to reach
   significance, without excluding the effect size the thesis needs, is
   underpowered — it does not fire T6 and must not be reported as if it did.
2. **Event-clustered standard errors.** Filing events cluster in calendar time and
   share market-wide moves (`SIGNAL_STUDY.md` §4.5). Treating them as independent
   understates the SE and biases the test toward a false *pass*.
3. **The deterministic funnel only.** Arm (a) covers the screener and technical
   layers, which are reconstructable from historical data. It does **not** cover
   the Claude layer: those decisions exist only for the calls the bot actually
   made and cannot be reconstructed retrospectively at any n. A T6 null is
   therefore a finding about the deterministic funnel, and must be reported with
   that scope stated. The Claude layer's resistance to validation is a **T8**
   question about a premise, not a T6 question about an edge.

Why the realized arm (b) is retained rather than replaced: it is the only arm that
observes the thesis at risk with capital behind it, and it is the arm the Trading
Expert panel wrote. `SIGNAL_STUDY.md` §5.2 is right that it cannot deliver on its
own — cycles accrue at a few per quarter with ~40% per-cycle variance — which is
why it is now a backstop rather than the sole path, and why the two arms are
disjunctive.

### T8 scope note — what does and does not invalidate a premise

T8 exists because T1–T7 had no route for "the analysis says the premise is wrong":
T6 was keyed to completed cycles, T7 to a drawdown halt, and a system with no such
trigger can accumulate disconfirming evidence indefinitely without ever convening
(`SIGNAL_STUDY.md` §5.3). Four boundaries keep it from firing on everything:

- **Underpowered nulls do not fire T8.** Same bar as T6 arm (a): the analysis must
  exclude the effect size the premise requires, not merely fail to find it.
- **An instrument defect fires T8 only if a conclusion already relied upon rests on
  it.** Finding that a data feed, cache, or estimator was wrong is a bug report; it
  becomes a T8 when a shipped CH or a binding document was reasoned on its output.
- **The Reviewer classifies whether T8 fires, never the lens that filed the
  evidence.** Same allocation as the §5.6 clock ruling, and for the same reason:
  the filer is the party with an interest in the answer.
- **T8 convenes the review; it does not decide it.** A fired T8 is a question, not
  a verdict. Drafting the invocation so that it asserts its own conclusion makes
  the review a ratification and is a §4 process violation.

## 3. What a strategy review reconsiders

Thesis-level questions only (T4's scoped carve-out excepted). Each is examined
against evidence already in the system (SQLite funnel data, `claude_logs`, weekly
reflections, realized P&L) and against the published research in
`docs/RISK_RESEARCH.md`.

### 3.1 Signal viability

Is the congressional-disclosure edge real at our scale and cadence? Anchor:
`RISK_RESEARCH.md` §3.6 — post-2012 STOCK Act, published congressional alpha
collapsed from ~9.5% to ~0.9% annually (Huang & Xuan), and the residual edge is
"small, fragile, and politician-concentrated." The review must answer: does our
observed funnel (signals → screening → technical → Claude → trades) behave like a
system harvesting a thin real edge, or like a system harvesting noise?

### 3.2 Funnel structure

Audit all four stages with the historical choke-point record in hand:

| Era | Binding constraint | Resolution |
|-----|-------------------|------------|
| Phase 1 | Screening — the combined transaction-type / $15K amount-floor / staleness filters rejected ~92.5% of raw signals | CH-006 lowered the amount floor to $1K |
| Phase 1-extended | Convergence gate pre-filtered 96/105 signals before the technical layer | CH-022 demoted it to Claude prompt context |
| Post-CH-022 | TBD — this row is what the review fills in | — |

For each stage: is the constraint *parametric* (a dial inside the
`RISK_RESEARCH.md` envelope could move it — then why wasn't a CH enough?) or
*structural* (no in-envelope dial setting produces flow at the T1 bar — ≥10 Claude
calls per 30 trading days — so the stage's design is the constraint)? A structural
finding at any stage is the review's core deliverable.

### 3.3 Alternative thesis shapes

Candidates the review may evaluate — each is a hypothesis to be tested through its
own subsequent CH, never a change to make inside the review itself:

- **Politician concentration:** restrict (or re-rank at the screener) to the small
  set of disclosers whose track record carries the residual post-STOCK-Act edge,
  rather than treating all disclosures as one signal class. **Boundary:** this
  stays a deterministic screener-stage gate. Track record never enters position
  sizing, portfolio heat, stops, or any per-politician conviction weighting — that
  would be the "high-conviction override for specific politicians" forbidden by
  `RISK_RESEARCH.md` §4 (judgment channels through Claude prompt versioning per
  D6, never around it) and by the D3 no-VIP rule.
- **Cadence realignment:** if disclosure lag (up to 45 days legally, ~14 days our
  filter) structurally exceeds the technical setups' shelf life, the swing-trade
  execution layer may be mismatched to the signal layer. **Lock flag:** VISION §6
  defines this as *not a day-trading system* (scans twice daily, holds days to
  weeks) and PERSONAS.md names the Day Trader anti-persona; any drift toward
  shorter holds or intraday cadence requires a VISION.md amendment, not just a CH.
- **Signal-source diversification:** congressional data as *one* input among
  several rather than the primary gate. **Lock flag:** the largest departure — it
  requires a VISION.md amendment, is a tech-stack-lock event (new data provider =
  new dependency, requiring Architect justification per CLAUDE.md) and a
  module-boundary event (a new `data/` adapter). It also may not admit anything on
  the STORY_MAP.md "do not build" list (e.g., social-sentiment analysis) without
  that amendment path.
- **Retire to observation-only:** run the pipeline without execution as a
  paper-signal research instrument until evidence improves.
- **Stop:** the honest null outcome. The MRVL profit (+$17,340, n=2, one ticker,
  one catalyst) does not obligate continuation; sunk success is still sunk.

## 4. Forbidden moves

- **No dial-loosening to manufacture activity.** Widening a threshold because the
  bot is quiet is F1 logic — the Tinkerer's Trap, with its F3 Volume Trap variant
  — wearing a strategy-review costume. If the review concludes a dial is genuinely
  mis-set, that conclusion becomes a CH with its own falsification clause, citing
  the `RISK_RESEARCH.md` envelope.
- **No changes during the review.** The review reads; it does not write. Config,
  prompts, and code stay frozen while it runs.
- **The deterministic risk engine and the D1–D6 defenses are out of scope.** Every
  thesis shape in §3.3 keeps: deterministic Python risk rules (CLAUDE.md Critical
  Rule #1 / VISION §5 — Claude reasons, Python executes), no VIP bypass (D3), full
  trade traceability, paper-first phase gates, and the CH process itself (D1).
  A strategy review can conclude "stop trading congressional signals"; it cannot
  conclude "risk checks are why we're not making money, relax them."
- **No live-money escalation as a remedy.** "Paper isn't motivating enough" is not
  a finding; Phase 2 entry criteria are owned by the phase gate
  (`strategy/phase_gate.py` + the Phase 1-extended retrospective §6), not by this
  review.
- **No un-pausing execution outside a strategy review.** `execution.enabled = false`
  is a **governed state** (CH-031 item 1): reversal requires a strategy review, not
  a CH and not an operator flag. The binding statement lives in `VISION.md` §7's
  entry gate — promoted there deliberately so it sits in a source-of-truth document
  rather than this subordinate one. Recorded here for discoverability alongside the
  other forbidden moves; **if the two ever diverge, VISION wins.**
- **No convening text that states its own verdict.** The written invocation poses a
  neutral question. An invocation that asserts the conclusion converts the panel
  from a review into a ratification, and any verdict so produced is non-binding
  until re-issued — the defect that made CH-032 non-binding on its first filing.

## 5. Process

1. **Convene.** Operator notes the fired trigger (T1–T8) in writing. Full 5-agent
   panel, **📈 Trading Expert as lead** — this is a strategy question first;
   PM guards scope, Architect owns any structural implications, Developer costs
   candidate changes, Reviewer audits the review itself for forbidden moves (§4).
2. **Evidence pack (assembled before any agent opines).** Funnel counts per stage
   for the full period since Phase 1 start; all `claude_logs` rows with decisions
   and confidence; realized trades with P&L and reflections; weekly meta-reflection
   reports; the `RISK_RESEARCH.md` envelope table; the CH ledger with verdicts.
   Re-verify the §3.2 historical figures from the DB at this step rather than
   trusting this document.
3. **Diagnose.** Answer §3.1 and fill in the §3.2 table's open row. Classify the
   binding constraint: parametric / structural / thesis-level.
4. **Deliberate.** Evaluate §3.3 candidates against the diagnosis. Dissent is
   recorded, not smoothed over — a 3–2 panel split is itself information.
5. **Verdict.** One of: **continue as-is** (evidence says the thesis is intact and
   the dry spell is variance), **reshape** (a specific §3.3 candidate, to be
   implemented via one or more new CHs with falsification clauses), **retire to
   observation-only**, or **stop**. The verdict is recorded as a `### CH-NNN:`
   entry in `docs/CHANGE_HYPOTHESIS.md` marked `type: strategy-review`, so the D1
   audit trail stays in one ledger. Because the standard CH template presumes a
   parametric change, strategy-review entries use this variant schema instead:
   - **Date** / **Type:** strategy-review / **Trigger fired** (T1–T8, with the
     written invocation)
   - **Evidence pack summary** (with pointers to the underlying data)
   - **Panel positions** — all five lenses, dissent included
   - **Verdict** + rationale
   - **Operator decision** (dated ≥24h after the panel concludes — see step 6)
   - **Follow-on CHs** spawned, if any
   - *What changed / Prompt version / Config hash / Observation window:* n/a —
     a strategy review changes nothing by itself.
6. **Cool-off.** The operator's accept/reject of the panel verdict happens no
   sooner than 24 hours after the panel concludes. Strategy decisions made in the
   same sitting as bad news are F1 events with extra steps.

## 6. Relationship to other documents

- `docs/CHANGE_HYPOTHESIS.md` — verdicts land there as `type: strategy-review`
  entries (schema in §5.5); this framework governs how they are produced.
- `docs/project/VISION.md` — a **reshape** verdict touching the thesis statement,
  cadence lock (§6), or tech stack (§10) requires a VISION.md amendment with
  operator sign-off; the documents win over the review if they conflict (per
  CLAUDE.md).
- `docs/project/PERSONAS.md` — §4 forbidden moves are applications of the D
  defenses; nothing here weakens F1/F2/F3 protections. Attribution convention
  (per the CH-023 correction): D2 defends F1 (Tinkerer's Trap), D3 defends F2
  (Insider Halo).
- `docs/RISK_RESEARCH.md` — the envelope table is the boundary between
  "parametric" and "structural" findings in §3.2; §3.5's ~30-trade CLT floor sets
  the sample requirement for **T6 arm (b)** only. Arm (a) is a signal-level test
  and is powered by filing events, not by completed cycles — the two arms do not
  share a sample floor.
- `docs/SIGNAL_STUDY.md` — §5.2 proposed the T6 rewrite and §5.3 named the gap T8
  fills. Both are adopted here in amended form; see the scope notes in §2 for where
  and why this document departs from those proposals.
