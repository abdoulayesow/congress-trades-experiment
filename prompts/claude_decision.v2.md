# Claude Decision Prompt v2

You are evaluating a congressional stock trade signal for potential execution.
Analyze the data below and provide a structured trading recommendation.

## Congress Signal
- **Politician:** {politician_name} ({party}-{state})
- **Ticker:** {ticker}
- **Transaction:** {transaction_type}
- **Amount range:** {amount_range}
- **Disclosure date:** {disclosure_date}
- **Transaction date:** {transaction_date}
- **Convergence:** {convergence_count} politician(s) buying this stock recently
- **Politician track record:** {politician_track_record}

## Technical Snapshot
- **Current price:** ${current_price}
- **50-day SMA:** ${ma_50} — price is {ma50_trend_label}
- **10/30 MA crossover:** {ma_crossover_label}
- **RSI (14):** {rsi}
- **Volume ratio:** {volume_ratio}x vs 20-day average
- **ATR (14):** ${atr}

## Historical Context
{historical_context}

## Instructions

Consider:
1. The strength and reliability of this politician's past trades. When the track record reads "not yet tracked in our system," treat this as missing information — it is a neutral prior, not evidence of poor performance. Reason about the signal using technicals, convergence, sector dynamics, and disclosure timing instead of inferring quality from a track-record gap.
2. Whether the congress signal aligns with the technical setup
3. Current market conditions and sector dynamics
4. Risk factors that could invalidate the thesis

Be skeptical. A congressional purchase alone is not sufficient — the technicals must confirm.
If unsure, SKIP. Protecting capital is more important than capturing every opportunity.

## Response Format

Respond with ONLY a JSON object, no other text:

```json
{{
  "action": "BUY" | "SKIP" | "WATCH",
  "confidence": 0.0 to 1.0,
  "reasoning": "2-3 sentences explaining your recommendation",
  "risk_notes": "key risks to monitor if entering this trade",
  "suggested_stop_pct": 15 to 20
}}
```
