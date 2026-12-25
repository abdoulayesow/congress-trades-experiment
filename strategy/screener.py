"""Congress signal screening: size/recency filters, convergence, politician tracking.

Implements S2.2 (filter by size/recency), S2.3 (convergence detection),
and S2.4 (politician historical performance tracking).
"""

import logging
import re
from collections import defaultdict
from datetime import date, datetime, timedelta

from core.config import CongressConfig
from core.models import CongressSignal, PoliticianRecord
from data.database import get_db

logger = logging.getLogger("captrader")


def parse_amount_range(amount_range: str | None) -> int:
    """Extract the lower bound dollar amount from a Quiver amount_range string.

    Quiver returns ranges like "$1,001 - $15,000" or "$15,001 - $50,000".
    Returns the lower bound as an integer. Returns 0 if unparseable.
    """
    if not amount_range:
        return 0
    # Find the first dollar amount in the string
    match = re.search(r"\$?([\d,]+)", amount_range)
    if not match:
        return 0
    try:
        return int(match.group(1).replace(",", ""))
    except ValueError:
        return 0


def signal_ages(
    signal: CongressSignal,
    today: date,
) -> tuple[int | None, int | None]:
    """Age of a signal on both clocks, in days: (disclosure, transaction).

    Two different questions wear the same word "age". `disclosure_date` is
    when Congress published it — how long the information has been public.
    `transaction_date` is when the purchase actually happened — how old the
    conviction is. A 116-day-old purchase disclosed yesterday is one day
    fresh on the first clock and four months stale on the second.

    Returns None for either clock that is missing or unparseable, so callers
    can decide their own fail direction rather than inheriting one.
    """
    def _age(value: str | None) -> int | None:
        if not value:
            return None
        try:
            return (today - datetime.strptime(value, "%Y-%m-%d").date()).days
        except ValueError:
            return None

    return _age(signal.disclosure_date), _age(signal.transaction_date)


def filter_signals(
    signals: list[CongressSignal],
    config: CongressConfig,
    today: date | None = None,
) -> list[CongressSignal]:
    """Apply transaction type, size, and recency filters (S2.2).

    Returns only signals that pass all filters. Logs reason for each rejection.
    """
    if today is None:
        today = date.today()

    passed = []
    for signal in signals:
        # Filter 1: Transaction type
        if signal.transaction_type not in config.transaction_types:
            logger.info(
                "Signal %s by %s rejected: transaction_type=%s not in %s",
                signal.ticker,
                signal.politician_name,
                signal.transaction_type,
                config.transaction_types,
            )
            continue

        # Filter 2: Minimum amount
        amount = parse_amount_range(signal.amount_range)
        if amount < config.min_amount:
            logger.info(
                "Signal %s by %s rejected: amount=%d < min=%d",
                signal.ticker,
                signal.politician_name,
                amount,
                config.min_amount,
            )
            continue

        # Filter 3: Disclosure recency.
        #
        # The gate is unchanged in V1 — it still measures disclosure_date, and
        # the admitted set is identical. What changes is that both clocks are
        # now named in the log. "disclosed 3 days ago" was true and profoundly
        # misleading for a purchase made 116 days earlier; CH-024 found the
        # July batch had a median transaction age of 122 days while every
        # signal scored as fresh.
        #
        # Gating on transaction age is a separate, hash-changing CH, and per
        # docs/SIGNAL_STUDY.md §3.4 it is a correctness fix rather than an
        # edge play: lag does not predict forward returns (r=+0.027).
        disclosure_age, transaction_age = signal_ages(signal, today)

        if disclosure_age is None and transaction_age is None:
            # Fail closed. This branch previously admitted the signal, which
            # is fail-OPEN in the one place Critical Rule 5 is most literal:
            # a signal whose age we cannot establish is a signal we cannot
            # say is fresh. Measured impact at time of writing: 0 rows.
            logger.warning(
                "Signal %s by %s rejected: no parseable date "
                "(disclosure=%s, transaction=%s)",
                signal.ticker,
                signal.politician_name,
                signal.disclosure_date,
                signal.transaction_date,
            )
            continue

        if disclosure_age is not None and disclosure_age > config.max_disclosure_age_days:
            logger.info(
                "Signal %s by %s rejected: stale, disclosed %d days ago "
                "(max=%d; transaction %s days ago)",
                signal.ticker,
                signal.politician_name,
                disclosure_age,
                config.max_disclosure_age_days,
                transaction_age if transaction_age is not None else "unknown",
            )
            continue

        logger.debug(
            "Signal %s by %s admitted: disclosed %s days ago, transaction %s days ago",
            signal.ticker,
            signal.politician_name,
            disclosure_age if disclosure_age is not None else "unknown",
            transaction_age if transaction_age is not None else "unknown",
        )
        passed.append(signal)

    logger.info(
        "Congress filter: %d/%d signals passed (type, size, recency)",
        len(passed),
        len(signals),
    )
    return passed


def label_convergence(
    signals: list[CongressSignal],
    threshold: int,
) -> list[CongressSignal]:
    """Populate convergence_count on each signal and log elevated cases (S2.3).

    Pure labeling pass: every signal is returned with its convergence_count
    updated. No filtering occurs here — use apply_convergence_gate() to drop
    signals that fall below the threshold (CH-008).
    """
    ticker_politicians: dict[str, set[str]] = defaultdict(set)
    for signal in signals:
        ticker_politicians[signal.ticker].add(signal.politician_name)

    for signal in signals:
        count = len(ticker_politicians[signal.ticker])
        signal.convergence_count = count
        if count >= threshold:
            logger.info(
                "Convergence detected: %s bought by %d politicians (%s)",
                signal.ticker,
                count,
                ", ".join(sorted(ticker_politicians[signal.ticker])),
            )

    return signals


def apply_convergence_gate(
    signals: list[CongressSignal],
    *,
    min_count: int,
) -> list[CongressSignal]:
    """Drop signals whose convergence_count is below min_count (CH-008).

    Cohen/Malloy/Pomorski's cluster-insider work and Wei 2025's STOCK Act
    findings both locate the residual congressional-trade edge in multi-
    politician convergence windows; isolated N=1 trades carry weaker signal.
    Callers must call label_convergence first to populate convergence_count.
    """
    passed = [s for s in signals if s.convergence_count >= min_count]
    if len(passed) < len(signals):
        logger.info(
            "Convergence gate: %d/%d signals passed (min_count=%d)",
            len(passed), len(signals), min_count,
        )
    return passed


def label_politician_records(
    signals: list[CongressSignal],
) -> list[CongressSignal]:
    """Populate politician_record on each signal (CH-022 — H2 gate label step).

    Mirrors the label_convergence/apply_convergence_gate pattern: this pass is
    pure labeling and ensures a single DB lookup per (politician_name) per cycle
    even when the same politician appears on multiple signals. The downstream
    apply_politician_quality_gate operates on the labeled record without
    re-querying. Step 3 (technical) reads the same record off the signal.
    """
    cache: dict[str, PoliticianRecord] = {}
    for signal in signals:
        record = cache.get(signal.politician_name)
        if record is None:
            record = get_politician_record(signal.politician_name)
            cache[signal.politician_name] = record
        signal.politician_record = record
    return signals


def apply_politician_quality_gate(
    signals: list[CongressSignal],
    *,
    min_win_rate: float,
    min_sample_purchases: int,
) -> list[CongressSignal]:
    """Drop signals from politicians whose track record falls below threshold (CH-022).

    Neutral-prior path: if the politician has fewer than min_sample_purchases
    tracked trades, the signal passes unconditionally. This avoids choking on
    new entrants whose win_rate=0.0 only because we haven't observed them yet.

    Callers must call label_politician_records first to populate politician_record.
    """
    passed: list[CongressSignal] = []
    for signal in signals:
        record = signal.politician_record
        if record is None or record.total_trades_tracked < min_sample_purchases:
            passed.append(signal)
            continue
        if record.win_rate >= min_win_rate:
            passed.append(signal)
        else:
            logger.info(
                "Politician-quality reject: %s win_rate=%.2f < %.2f (samples=%d)",
                signal.politician_name, record.win_rate, min_win_rate,
                record.total_trades_tracked,
            )
    if len(passed) < len(signals):
        logger.info(
            "Politician-quality gate: %d/%d signals passed (min_win_rate=%.2f, min_sample=%d)",
            len(passed), len(signals), min_win_rate, min_sample_purchases,
        )
    return passed


def collapse_per_ticker(signals: list[CongressSignal]) -> list[CongressSignal]:
    """Collapse multiple convergent signals on the same ticker into one (CH-015).

    The convergence gate labels every signal in a cluster but does not pick a
    canonical row. Without this collapse, downstream Claude evaluation and
    risk-sizing both fire once per signal — sizing 2× position on a single
    thesis when N politicians have recent disclosures on the same ticker.

    Tiebreaker (deterministic, no config knob):
      1. Highest amount bucket (parse_amount_range — Quiver Schedule-A
         buckets are monotonic and non-overlapping, so the lower bound
         orders the buckets faithfully).
      2. Most recent disclosure_date as fallback.

    The surviving signal keeps its convergence_count, so the v1 prompt
    line "{convergence_count} politician(s) buying this stock recently"
    still conveys the multi-politician confirmation to Claude.
    """
    by_ticker: dict[str, list[CongressSignal]] = defaultdict(list)
    for signal in signals:
        by_ticker[signal.ticker].append(signal)

    collapsed: list[CongressSignal] = []
    for ticker, group in by_ticker.items():
        if len(group) == 1:
            collapsed.append(group[0])
            continue
        canonical = max(
            group,
            key=lambda s: (
                parse_amount_range(s.amount_range),
                s.disclosure_date or "",
            ),
        )
        dropped = [s.politician_name for s in group if s is not canonical]
        logger.info(
            "CH-015 collapse %s: kept %s (amount=%s, disc=%s); dropped %s",
            ticker,
            canonical.politician_name,
            canonical.amount_range,
            canonical.disclosure_date,
            ", ".join(dropped),
        )
        collapsed.append(canonical)

    return collapsed


def get_politician_record(name: str) -> PoliticianRecord:
    """Look up a politician's win/loss record from the politicians table (S2.4).

    If politician doesn't exist yet, inserts a new row with zero stats
    and returns it (neutral weight).
    """
    with get_db() as conn:
        row = conn.execute(
            "SELECT name, party, state, total_trades_tracked, profitable_trades, "
            "win_rate, seeded_from FROM politicians WHERE name = ?",
            (name,),
        ).fetchone()

        if row:
            return PoliticianRecord(
                name=row["name"],
                party=row["party"],
                state=row["state"],
                total_trades_tracked=row["total_trades_tracked"],
                profitable_trades=row["profitable_trades"],
                win_rate=row["win_rate"],
                seeded_from=row["seeded_from"],
            )

        # New politician — insert with zero stats
        conn.execute(
            "INSERT INTO politicians (name) VALUES (?)",
            (name,),
        )
        logger.info("New politician tracked: %s", name)
        return PoliticianRecord(name=name)


def update_politician_record(name: str, profitable: bool) -> None:
    """Update politician record after a trade closes (called from Sprint 3).

    Increments total_trades_tracked, and profitable_trades if profitable.
    Recalculates win_rate. Politician must already exist (via get_politician_record).
    """
    # Guarantee the row exists (reuse the single "ensure exists" path)
    record = get_politician_record(name)

    total = record.total_trades_tracked + 1
    profitable_count = record.profitable_trades + (1 if profitable else 0)
    win_rate = profitable_count / total

    with get_db() as conn:
        conn.execute(
            """UPDATE politicians
               SET total_trades_tracked = ?, profitable_trades = ?, win_rate = ?,
                   updated_at = datetime('now')
               WHERE name = ?""",
            (total, profitable_count, win_rate, name),
        )
    logger.info(
        "Updated politician %s: %d/%d trades profitable (%.0f%%)",
        name,
        profitable_count,
        total,
        win_rate * 100,
    )
