# Pre-registration — does `replace_order_by_id` renew a trailing stop?

**Written** 2026-10-27, **before** any call is made. Registered in advance so
the answer cannot be shaped after the fact, which is the
`docs/M1_PREDECLARATION.md` pattern and the reason CH-050's earlier rounds
kept designing against broker behaviour nobody had tested
(`[[feedback_ask_the_broker_before_designing]]`).

This is a **measurement, not a change**. It authorises no code, no CH and no
renewal primitive. Its only output is four facts and what they imply.

---

## 1. Why it is worth running

Alpaca expires a GTC order at about day 90. Nothing force-closes positions
under the CH-032 closure, so every position held past 90 days walks into an
unprotected window on a timer. CH-050 §2 records thirteen lenses rejecting
three designs that renewed by **cancel-then-place**, for three reasons that
are properties of that sequence and not of renewal:

| Failure mode | Cause |
|---|---|
| A SELL exceeding uncovered long shares | two resting stops, or a stop sized from a stale row |
| The sell rejected for insufficient quantity | the live stop reserves the shares (`qty_available=0`) |
| An unprotected window between cancel and place | the cancel has to settle to terminal first |

`TradingClient.replace_order_by_id` exists in the installed SDK (alpaca-py
0.43.4) and this repository has never used it. `ReplaceOrderRequest` carries
`qty, time_in_force, limit_price, stop_price, trail, client_order_id`. A
replace submits nothing new against reserved shares and leaves no cancel
window, so **if it extends the order's lifetime it removes all three failure
modes at once.**

It carries **no expiry field**, so whether it extends `expires_at` cannot be
read from the request shape. That is the unknown, and it is the whole
experiment.

## 2. What is required before it runs

**A second Alpaca paper account.** The operator creates it and adds its key
and secret to `.env` under distinct names. The live paper account holding the
open NVDA position is never touched, and the experiment never runs against it.
There is no code path in this repository that reads the second key, and none
is added by this document: the experiment is a standalone script under
`research/`, run by hand, reading its own credentials.

If the second account does not exist, **the experiment does not run.** The
fallback is the shipped 10-day notice, which needs nothing from Alpaca.

## 3. The procedure, fixed in advance

1. In the second paper account, buy 1 share of a liquid, low-priced symbol at
   market. Record `filled_qty` and `filled_avg_price`.
2. Place a trailing stop SELL for that 1 share at `trail_percent=15`, GTC.
   Record its `id`, `submitted_at`, `expires_at`, `stop_price`, `hwm`,
   `status`, and the position's `qty_available`.
3. Wait for at least one session so the broker has set a high-water mark above
   the entry, and re-read the order. Record `hwm` and `stop_price` again.
4. Call `replace_order_by_id(order_id, ReplaceOrderRequest(time_in_force=GTC))`
   — **time_in_force only**, nothing else — and record what comes back: the
   new order id if any, `status`, and whether the call raises.
5. Re-read the replacement (or the same id) and record `expires_at`, `hwm`,
   `stop_price`, `trail_percent`, `qty`, and the position's `qty_available`.
6. Re-read the original order id and record its `status`.

Nothing is cancelled. Nothing is closed. The 1 share and its stop are left in
place in the second account.

## 4. The four facts, and what each outcome implies — decided now

| # | Question | If yes | If no |
|---|---|---|---|
| 1 | Is the call **accepted** on a resting trailing stop with `time_in_force` alone? | continue | the experiment ends here; the 10-day notice is the answer and no renewal primitive is possible without a cancel |
| 2 | Is `expires_at` **extended** (a new ~90-day horizon from the replace)? | renewal is mechanically possible | renewal cannot be done this way; ends here |
| 3 | Is `hwm` **preserved** (unchanged, or at least not reset to the current price)? | renewal gives up **nothing** — CH-050 §4.4's give-back question disappears entirely | renewal costs the same level gap as a fresh stop; the decision reverts to the operator with 10 days' notice, and is probably not worth building |
| 4 | Does `qty_available` stay 0 throughout, with **no** second resting order appearing in `get_orders()`? | the three failure modes of §1 are absent | the replace is a cancel-then-place in disguise and inherits every finding of CH-050 §2 |

**All four must be yes** for a renewal primitive to be worth proposing. Any
single no closes the question for this quarter, and the shipped notice stands.

## 5. What a clean result does and does not authorise

Four yeses authorise **writing a CH**, nothing more. That CH would need, per
CH-050 §9:

- **5 lenses** — it mutates orders;
- `docs/RISK_RESEARCH.md:97` cited **with** the reading recorded in CH-050
  §5.3 (that line sits in a list of *loosenings* not on the table and does not
  forbid renewing a stop at the same `trailing_stop_pct`);
- a **VISION §5 amendment** — §5 models submit-and-forget and order lifetime
  is a new concept in the architecture;
- the two conditions that killed the Trend Program: every order-mutating path
  reads the same authorization marker (`validate_execution_authorization`) and
  passes through the same risk engine;
- CH-050 §8 finding 1 closed first — `retry_missing_stops` sizes a replacement
  from `trades.quantity` rather than broker truth.

And it would still be weighed against the fact that there is **one** open
paper position, the next expiry is **2027-01-22**, and the alternative is the
operator taking one action once with ten days' notice. A clean measurement
makes that a decision on evidence instead of on a prior; it does not make it a
yes.

## 6. What this does not do

- No code in `execution/`, `strategy/`, `core/` or `data/` is added or changed.
- `execution.enabled` stays false. No marker, no `programs:` key, no new flag.
- The live paper account is not touched. The open NVDA position is not
  force-closed and its stop is not cancelled, replaced or re-placed.
- No dial moves, so no `RISK_RESEARCH` envelope citation is owed by this
  document.
- The congressional program stays closed. Nothing here reopens it.
