# Congress trades experiment

Working title in the code and documents: CapTrader.

An experiment from April to September 2026: can one person, using Claude and
public congressional trade disclosures, trade stocks at a profit?

**It found no demonstrated edge, and the trading programme was closed on
2026-09-02.** The binding verdict (CH-032 in
[`CHANGE_HYPOTHESIS`](docs/CHANGE_HYPOTHESIS.md)) reads "neither falsified nor
intact": the parts that could be measured showed nothing, and the full strategy
could not be tested in any practical time. The
[retrospective](docs/FINAL_RETROSPECTIVE.md) puts it more bluntly and calls the
income goal failed.

On 2026-10-17, with one position still open, the paper account stood at +10.58%
against SPY +4.02%. More than all of the realised profit came from one trade,
closed on a stop the operator set by hand. After that trade the account trailed
SPY by 9.27 points ([`PROJECT_CONTEXT`](docs/PROJECT_CONTEXT.md) §3). This copy
does not record how the last position ended.

**Who wrote this.** One person ran the project with Claude Code. Most of the code
and documents were written by Claude under his direction; for part of the
project a second coding agent wrote code from Claude's specs
([`AGENTS.md`](AGENTS.md)). The "panel" that
reviewed the strategy is five Claude agents with different briefs
(`.claude/agents/`), not five people, and "I" in the retrospective is the model.
The operator made the decisions and signed the closure.

After the closure, two further studies and a proposed trend-following programme
were examined and dropped on 2026-10-17. The records run to 2026-10-28.

> Paper money only. No real money was ever deployed. Nothing here is financial advice.

## What it did

```
congressional disclosures  ->  technical filters  ->  Claude judgment  ->  paper trades
(Quiver)                       (Alpaca bars,          (Anthropic API)      with trailing
                                pandas-ta)                                  stops (Alpaca)
```

Claude never places a trade. Its BUY or SKIP is one gate, and its suggested stop
is an input. Deterministic Python code checks the risk limits, sizes the position
and places the order. Python 3.12 or 3.13, SQLite,
APScheduler and Pydantic.

## What was measured

| # | Study | Finding, within the study's own limits |
|---|---|---|
| 1 | [`SIGNAL_STUDY`](docs/SIGNAL_STUDY.md) | No edge above 0.64% per signal at 5 days, on 121 purchase filings over 14 months. |
| 2 | [`SELECTOR_STUDY`](docs/SELECTOR_STUDY.md) | The trend and RSI filters add no measurable edge. The other filters were not tested. |
| 3 | [`FULL_HISTORY_STUDY`](docs/FULL_HISTORY_STUDY.md) | The two combined are indistinguishable from zero over 123 rebalances. That is not proof of zero. |
| 4 | [`FILER_CONCENTRATION_STUDY`](docs/FILER_CONCENTRATION_STUDY.md) | Following the politicians with the best past record shows no edge. The test was weak and does not show that the filer is irrelevant. |
| 5 | [`EXTERNAL_CORROBORATION`](docs/EXTERNAL_CORROBORATION.md) | A peer-reviewed 2025 paper found no risk-adjusted outperformance in the two ETFs that follow these disclosures. |

The first four share one dataset and one set of bugs, so the project counts them
as one line of evidence, not four. The fifth is independent.
[`docs/FINAL_RETROSPECTIVE.md`](docs/FINAL_RETROSPECTIVE.md) is the summary.

## How decisions were made

- **Later tests were declared before they ran.** The five studies above were
  not. From the closing review on, pass and fail conditions were written first: [`M1_PREDECLARATION`](docs/M1_PREDECLARATION.md),
  [`INSIDER_PREDECLARATION`](docs/INSIDER_PREDECLARATION.md).
- **Changes went through a ledger.** One change, one hypothesis that could
  fail, one observation window: [`CHANGE_HYPOTHESIS`](docs/CHANGE_HYPOTHESIS.md).
- **The rules for stopping were written while things were calm.**
  [`STRATEGY_REVIEW`](docs/STRATEGY_REVIEW.md) and [`CLAUDE.md`](CLAUDE.md) list
  the moves that are forbidden when results disappoint, such as tuning a filter
  or re-running a null on cleaner data. The third review returned
  `stop` on 2026-08-15, four agents to one, and the operator accepted it on
  2026-09-02.
- **The operator's own habits were treated as a risk.**
  [`PERSONAS`](docs/project/PERSONAS.md) names the failure modes and the friction
  built against each.
- **Documents are checked against the code.** `scripts/check_doc_claims.py` fails
  the build when a live document cites a `file:line` that does not exist. For
  closed-era documents it only warns. It does not check numbers, and it needs a
  full clone, not a shallow one or a ZIP.

## What went wrong

The retrospective records the mistakes as carefully as the results. Two examples:
a document said the price caches were backed up when they were not, and nobody
checked for months; and the retrospective counts thirteen defects in the measuring
instrument itself, several of them statements in binding documents that were
never tested.

## Run the tests

```bash
./setup.sh                 # creates venv/, needs Python 3.12 or 3.13 (tested on 3.13)
venv/bin/python -m pytest  # 1,098 passed, 1 expected failure (December 2026)
```

Dependencies are given as version ranges, except `pandas-ta`, which is pinned
to the version the tests ran with. A later release of another package may
break a test.

Running the bot itself needs API keys for Alpaca, Anthropic and Quiver, and
optionally Finnhub; see
[`OPERATIONS.md`](OPERATIONS.md) and `.env.example`.

## About this public copy

This is a cleaned copy of a private repository, published with new history.

- `research/data/archive/` is not included. It held bulk data from a paid
  provider, so re-running the studies needs your own subscription.
- `captrader.db` and the price caches are not included, so the figures in the
  documents cannot be recomputed from this copy alone.
- Session notes were removed. A username, an email address, web addresses, broker
  order IDs, a brand name in the dashboard styles and the name of an earlier
  project were replaced with placeholders. One claim in
  [`PERSONAS`](docs/project/PERSONAS.md) (S4) was withdrawn, and a few stale
  figures were corrected.
- Names such as `feedback_...` and `phase1_status.md`, and paths under
  `~/.claude/`, refer to the operator's private agent notes, which are not
  included. `CLAUDE.md`, `AGENTS.md` and `OPERATIONS.md` describe the service as
  it stood on 2026-10-28.
- Pull request numbers and commit hashes in the documents refer to the private
  history and do not resolve here.
- **Commit dates are not the real history.** `scripts/build_docs_index.py`
  labels a document closed-era when its commit date is before the closure. So
  the first commit holds the 16 documents whose last private edit was before
  2026-09-02, under one date, 2026-08-17. Their real last edits run from April to
  August. Three of them were changed for this copy: `PERSONAS` (S4 withdrawn),
  `DASHBOARD_DESIGN` and `multi-agent-architecture-graft` (placeholders).
- The name CapTrader is a working title. It stays in the code and the
  documents because they cite each other by file and line. This project has no
  link to any company or product called CapTrader.
- The dashboard's logo and icon files were removed. The dashboard code is
  published as it was and should not be deployed as is; see
  [`SECURITY.md`](SECURITY.md).

## Where to go next

- [`OPERATIONS.md`](OPERATIONS.md): install, run and check the service.
- [`docs/README.md`](docs/README.md): index of every document, each marked live,
  closed-era or superseded.
- [`CLAUDE.md`](CLAUDE.md): the rules every change follows, for people and for
  coding agents.

MIT licence for the code and documentation. See [`LICENSE`](LICENSE). The name is not under MIT. See [`NOTICE`](NOTICE).

Nothing here is investment advice. No market or disclosure data is included.
