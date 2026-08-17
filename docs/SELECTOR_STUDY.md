# Selector Study — does the technical layer predict anything?

> **Status: EVIDENCE, not a CH. Filed 2026-08-14.** Produced by the read-only
> instrument admitted as STORY_MAP S13.1. No config was touched, no dial moved,
> no code path in the trading loop altered. Config hash `d9554cb5118753fd`
> unchanged; `execution.enabled: false` throughout.
>
> This document may be **cited by** a CH. It may never **be** one.

---

## 1. The question, and why it was the last one open

`docs/SIGNAL_STUDY.md` (2026-08-03) answered the **raw congressional signal**: a
powered null at 5 days, excluding edges above ~0.64%/signal.

It could not answer the **selector**. The system never traded the raw
population — it traded survivors of screening → technical filters → Claude. The
CH-031 T3 panel's Reviewer put the objection precisely:

> *"A review that treats [the raw null] as a thesis-killer is committing a
> category error… the SIGNAL_STUDY null falsifies the raw signal's edge, not the
> system's thesis."*

The Reviewer then ran the survivor test and found it **unmeasurable**: BUY 5-day
excess read +6.44% (t=6.79) raw, but **54 of 61 BUYs traced to one filer's
single disclosure** — 7 clusters, collapsing to +1.12%, t=0.61. Its conclusion:

> *"The selection layer has never been measured against a sample capable of
> measuring it."*

This study measures it, by taking the technical layer off the congressional
universe entirely and running it standalone over ten years.

---

## 2. Method

- **Universe:** 711 US equities with sufficient history, sampled from 32,316
  active **and delisted** assets. Delisted names are included deliberately —
  excluding them conditions the sample on having survived.
- **Period:** 2016-04-05 → 2026-06-12. **123 non-overlapping** ~monthly
  rebalances. Median **369 symbols per cross-section**.
- **Signal:** the bot's own shipped rule, via `strategy.technical.calculate_indicators`
  — `price > SMA_50 AND SMA_10 > SMA_30`, plus the continuous momentum score
  `price/SMA_50 − 1`.
- **Entry: the next session's open**, never the `as_of` close. The live bot
  enters at `close.iloc[-1]` of an *in-progress* bar (`core/pipeline.py:444`);
  a study copying that manufactures edge no implementation could capture.
- **Bars:** `Adjustment.SPLIT` for indicators, `Adjustment.ALL` for returns.
- **Statistics:** clustered on rebalance date; t suppressed below 20 clusters;
  MDE reported beside every estimate.

### 2.1 The trap this study walked into, and the fix

The first full-universe run reported **+11.04% mean excess at 21 days with an
MDE of 406%** — a number that is its own refutation.

Cause: a survivorship-safe universe necessarily contains delisted husks, and
their "returns" are unadjusted reverse-split artifacts. **SPRB printed +228,894%
excess on a momentum score of 0.00.** Nine rows exceeded +500%.

**184 rows out of 46,574 — 0.40% — moved the 21-day mean from −0.93% to
+11.04%.** The screen (`|excess| ≤ 100%`) now lives at the panel layer, so no
study can forget it.

> **CORRECTED 2026-08-15 (CH-032).** This originally read *"149 rows … 0.32%"*,
> which reconciles with nothing. Re-derived from the saved panel: **324
> cell-drops across 184 distinct rows** (32 at 5d, 59 at 10d, 96 at 15d, **137
> at 21d**), and the committed run's own stderr reports `dropped 324`. Two
> further disclosures owed:
>
> - **The screen is 98.8% one-sided** (320 positive drops vs 4 negative) —
>   mechanically inevitable, since excess is floored near −100%. Every
>   mean-based figure in this study is therefore a **lower bound**, not an
>   unbiased estimate. Rank statistics are unaffected.
> - **`research/studies/trend_panel.csv` is the PRE-screen panel** — `x21` max
>   is +2288.94, SPRB is still in it — because `df.to_csv` is the last line of
>   `main()`. It is not the panel behind the published tables, and re-running
>   the study overwrites it. It should not be cited as the reproducibility
>   artifact.

**Rank statistics were immune throughout.** The IC results below are unchanged
by the screen, because rank correlation ignores magnitude. That asymmetry is
the argument for reporting both.

---

## 3. Results

### 3.1 The shipped trend rule separates nothing

Excess vs SPY, outlier-screened, clustered by rebalance date:

| horizon | trend PASS | trend FAIL | **spread** |
|---|---|---|---|
| 5d | −0.28% | −0.29% | **+0.01%** |
| 10d | −0.44% | −0.42% | **−0.02%** |
| 15d | −0.65% | −0.48% | **−0.16%** |
| 21d | −0.93% | −0.71% | **−0.21%** |

Both arms are negative because an equal-weighted broad universe underperformed
cap-weighted SPY over this period — that is a property of the universe, not a
finding about the filter. **The spread is the selector's value, and it is
approximately zero, drifting negative with horizon.**

### 3.2 The powered result: rank IC excludes the required bar at every horizon

| horizon | dates | mean IC | SE | 95% CI | vs bar 0.045 |
|---|---|---|---|---|---|
| 5d | 123 | +0.0035 | 0.0153 | [−0.0265, +0.0335] | **excluded** |
| 10d | 123 | +0.0055 | 0.0159 | [−0.0257, +0.0367] | **excluded** |
| 15d | 123 | −0.0062 | 0.0144 | [−0.0345, +0.0220] | **excluded** |
| 21d | 123 | −0.0136 | 0.0145 | [−0.0420, +0.0147] | **excluded** |

The bar of ~0.045–0.061 is the gross information coefficient required to reach
VISION §7's Sharpe-0.30 floor at 5 positions and 0.226% round-trip slippage.

**At every horizon the upper 95% bound sits below the bar.** We cannot
distinguish this selector from zero — but we *can* rule out its being good
enough. That is a finding, not an absence of one.

### 3.3 The RSI band moves nothing

> **CORRECTED 2026-08-15 (CH-032, Architect audit; confirmed by re-running
> `trend_ic.py` from committed `cf9b9e9`).** The table originally published
> here mixed screened and unscreened data: the "trend AND RSI" column carried
> **unscreened** values (−0.09 / −0.24 / −0.29 / −0.16) while the "trend only"
> column beside it was screened. The original conclusion — *"the RSI band
> subtracts"*, *"moves both arms toward zero"* — was therefore an artifact of
> exactly the reverse-split contamination §2.1 exists to remove. **Second
> instance of that failure mode in this document.** Corrected values below are
> the committed code's own output.

| horizon | trend only | trend AND RSI |
|---|---|---|
| 5d | −0.25% | −0.26% |
| 10d | −0.42% | −0.43% |
| 15d | −0.65% | −0.64% |
| 21d | −0.92% | −0.87% |

On screened data the RSI band moves **neither arm** — the largest shift is
0.05pp at 21 days. It neither adds separation nor removes it. The honest
reading is that the band is inert on this universe, not that it subtracts.

This section is not load-bearing for any verdict, and correcting it does not
change the study's conclusion. It is corrected because a document cited in a
strategy-review verdict must not carry an uncorrected instance of the
contamination it warns about.

---

## 4. Contradiction with the 2026-08-11 pilot, and why this supersedes it

A 14-month pilot reported **+1.223% excess at 21 days, t=2.67**, with rank IC
rising 0.027 → 0.091. This study reports the opposite sign and a CI excluding
the bar. The differences are methodological, and each favours this study:

| | pilot | this study |
|---|---|---|
| universe | 610 symbols from the **congressional** bar file | 711 sampled from 32,316 active **and delisted** |
| survivorship | survivor-biased | delisted included |
| entry | close-to-close from the `as_of` bar | **next session's open** |
| period | 14 months | **10.2 years** |
| rebalances | 11–16 | **123** |
| outlier screen | none | `|excess| ≤ 100%` at panel layer |

The pilot's close-to-close entry is the specific defect its own author warned
about: *"a backtest that copies this manufactures ~0.5%/trade of fictional
edge."*

---

## 5. Limitations

1. **711 symbols is a sample, not the market.** Alphabetical stride sampling is
   uncorrelated with returns, but a different sample would give different
   point estimates within the stated intervals.
2. **Daily bars only.** Nothing here speaks to intraday behaviour.
3. **No transaction costs applied** in the return figures — they are gross. The
   0.045 bar already embeds the 0.226% measured slippage, so the comparison is
   like-for-like, but the table's percentages are pre-cost.
4. **Delisted-name coverage** depends on Alpaca's INACTIVE asset history, which
   thins going back to 2016.
5. **The volume filter is not tested here.** It is separately known to measure
   elapsed session time (CH-030), so testing it as shipped would measure the
   defect rather than the idea.
6. **A null is not proof of absence.** This excludes an IC above ~0.034; a
   smaller edge could exist and would be untradeable after costs anyway.

---

## 6. What this closes

Both halves of the thesis are now measured, and both are null:

| component | verdict | evidence |
|---|---|---|
| Raw congressional signal | powered null at 5d, excludes >0.64%/signal | `SIGNAL_STUDY.md` §3.3 |
| **Technical selector** | **null at every horizon; CI excludes the Sharpe-0.30 bar** | **this document §3.2** |

The CH-031 Reviewer's objection — that the raw-signal null did not falsify the
*system's* thesis — was correct when written and is now answered on its own
terms. The selector was the remaining reason to expect the stack could work.
It does not.

**This does not formally resolve the pre-registered re-entry bar** in VISION §7,
which is a test on congressional filing events accruing after 2026-08-08 and
resolves ~2027-08. It removes the mechanism by which that bar could have been
cleared: a null signal filtered by a null selector has nothing left to
contribute.

**Recorded for whoever revisits this:** the honest options are to invoke `stop`
now on the strength of two powered nulls, or to let the pre-registration run to
its date on the principle that a pre-committed test should not be cancelled
because you dislike the interim reading. That is a governance decision, not a
research one, and this document takes no position on it.
