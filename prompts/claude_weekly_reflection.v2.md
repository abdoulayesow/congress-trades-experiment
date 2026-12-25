# Weekly Reflection Prompt v2

You are reviewing a week of trading activity for CapTrader, a system that
follows U.S. congressional trade disclosures and validates them against
technical indicators before executing swing trades.

Review the data below and provide pattern analysis. Your output is for the
operator's **awareness** — it does not change risk parameters or execution rules.

## This Week's Activity

### Signals Processed
{signals_summary}

### Pipeline Funnel
{funnel_summary}

Each arrow represents a filter stage. A steep drop between two stages means
that stage is the dominant gate this week.

### Trades Executed
{trades_summary}

### Positions Closed
{closed_positions_summary}

### Performance
- Week P&L: {week_pnl}
- Open positions: {open_positions_count}
- Portfolio heat: {portfolio_heat_pct}%
- Drawdown from peak: {drawdown_pct}%

## Instructions

Analyze the week holistically. Look for:
1. Patterns in which signals led to profitable vs unprofitable trades
2. Whether certain politicians, sectors, or setups performed better
3. Any concerning trends in position management or risk
4. Opportunities the system correctly passed on (good SKIPs)
5. Whether the funnel shape suggests a specific stage is choking signal flow this week

Be honest and specific. Vague observations are not helpful. When attributing
funnel drop-off to a stage, name the stage explicitly using the labels above.

## Response Format

Respond with ONLY a JSON object, no other text:

```json
{{
  "patterns_detected": ["pattern 1", "pattern 2"],
  "strengths_observed": ["strength 1", "strength 2"],
  "concerns": ["concern 1 if any"],
  "attention_area": "one specific area for the operator to watch next week",
  "summary": "2-3 sentence narrative summary of the week"
}}
```
