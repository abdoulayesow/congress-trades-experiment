"""Shared Pydantic models for CapTrader.

These models define the data contracts between modules.
All cross-module data passes through Pydantic models.
"""

from enum import Enum

from pydantic import BaseModel, Field


class TradeAction(str, Enum):
    BUY = "BUY"
    SKIP = "SKIP"
    WATCH = "WATCH"


class CongressSignal(BaseModel):
    """A single congressional trade disclosure from the Quiver API."""

    ticker: str
    politician_name: str
    party: str | None = None
    state: str | None = None
    transaction_type: str
    amount_range: str | None = None
    transaction_date: str | None = None
    disclosure_date: str | None = None
    convergence_count: int = Field(default=1, ge=1)
    politician_record: "PoliticianRecord | None" = None
    source: str = "quiver"
    raw_data: str | None = None
    signal_id: int | None = None


class FilterResult(BaseModel):
    """Result of a single technical/screening filter check."""

    signal_id: int
    filter_name: str
    passed: bool
    value: str | None = None
    threshold: str | None = None


class TechnicalSnapshot(BaseModel):
    """All technical indicator values for a signal candidate."""

    ticker: str
    current_price: float
    sma_50: float | None = None
    sma_10: float | None = None
    sma_30: float | None = None
    rsi_14: float | None = None
    volume_current: float | None = None
    volume_avg_20: float | None = None
    volume_ratio: float | None = None
    atr_14: float | None = None


class PoliticianRecord(BaseModel):
    """A politician's tracked performance record."""

    name: str
    party: str | None = None
    state: str | None = None
    total_trades_tracked: int = 0
    profitable_trades: int = 0
    win_rate: float = 0.0
    # NULL on rows learned organically; set to a source name when bulk-seeded.
    seeded_from: str | None = None


class SignalFilterSummary(BaseModel):
    """Complete filter results for one signal, ready for Claude prompt."""

    signal: CongressSignal
    technical: TechnicalSnapshot | None = None
    filters: list[FilterResult]
    all_passed: bool
    politician: PoliticianRecord | None = None


class ClaudeDecision(BaseModel):
    """Claude's structured trading recommendation."""

    action: TradeAction
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    risk_notes: str
    suggested_stop_pct: float = Field(ge=5.0, le=30.0)


class ClaudeEvaluation(BaseModel):
    """A Claude decision paired with the claude_logs row that recorded it.

    Exists so the decision→trade link survives into `trades.claude_log_id`.
    Before this, `evaluate_signal` returned a bare ClaudeDecision and the log
    id was discarded at the call site, leaving every trade row unlinked and
    every post-trade reflection reading "No Claude reasoning recorded"
    (Critical Rule 3 — traceability).
    """

    decision: ClaudeDecision
    claude_log_id: int | None = None


class PastTradeContext(BaseModel):
    """A past trade result included in Claude's prompt for reflection."""

    ticker: str
    politician_name: str
    action: str
    confidence: float
    entry_price: float | None = None
    close_price: float | None = None
    realized_pnl: float | None = None
    reasoning: str = ""
    opened_at: str | None = None
    closed_at: str | None = None


class EarningsOutcome(str, Enum):
    """Why the earnings filter reached its verdict.

    check_earnings_proximity used to return (None, None) for three unrelated
    situations: the fetch failed, the provider answered "nothing scheduled",
    and the stored date was already in the past. All three fail closed, which
    is correct — but collapsing them made the cost of the policy unmeasurable.
    Over the 30 days to 2026-08-04, 339 of 1,643 technical evaluations (20.6%)
    were rejected as "unavailable", and nobody could say how many of those
    were the safest possible candidate: a name with no upcoming print at all.

    Splitting the outcomes changes no behaviour. It makes the question
    answerable.
    """

    WITHIN = "within"                    # known date inside the window
    OUTSIDE = "outside"                  # known date, beyond the window
    NONE_SCHEDULED = "none_scheduled"    # provider answered: nothing ahead
    UNKNOWN = "unknown"                  # fetch failed, unparseable, or stale


class RiskRejection(str, Enum):
    """Reason a trade was rejected by the risk engine."""

    SIZE_REJECTED = "size_rejected"
    POSITIONS_FULL = "positions_full"
    HEAT_REJECTED = "heat_rejected"
    WEEKLY_LIMIT = "weekly_limit"
    DRAWDOWN_HALT = "drawdown_halt"

    # Adding to a ticker already held would breach the per-position cap.
    # max_position_size_pct used to be enforced per trade row, so one thesis
    # split across two rows evaded it: MRVL's legs were $12,337 each (both
    # under the 20% cap) for a combined 24.7% of the account.
    TICKER_CONCENTRATION = "ticker_concentration"


class RiskVerdict(BaseModel):
    """Result of the risk engine evaluation. No skip/override fields."""

    approved: bool
    shares: int = 0
    stop_price: float = 0.0
    position_value: float = 0.0
    risk_amount: float = 0.0
    rejection_reason: RiskRejection | None = None
    rejection_detail: str = ""


# ---------------------------------------------------------------------------
# Sprint 3: Execution, monitoring, reflection Layer 2
# ---------------------------------------------------------------------------


class TradeStatus(str, Enum):
    """Lifecycle status of a trade record."""

    PENDING = "pending"
    FILLED = "filled"
    STOP_PLACED = "stop_placed"
    CLOSED = "closed"
    FAILED = "failed"
    CANCELLED = "cancelled"

    # Submitted, outcome unknown — the fill poll timed out while the order was
    # still live at the broker. Distinct from FAILED, which asserts a certainty
    # the code does not possess. Writing FAILED here is what produced the IBP
    # incident: the order filled after the poll window, the DB said it had not,
    # and the position sat with no stop for 18 days (Critical Rule 5).
    UNCONFIRMED = "unconfirmed"


# Which statuses mean a position is, or might be, open — defined once so every
# query declares which question it is asking instead of inlining its own tuple.
# The distinction matters: heat and position counts must use CONFIRMED_OPEN
# (only what we know we hold), while capacity limits must use POSSIBLY_OPEN,
# because an order whose outcome is unknown may well be live and must consume
# capacity rather than let a timeout become a way around the cap.
CONFIRMED_OPEN_STATUSES: tuple[TradeStatus, ...] = (
    TradeStatus.FILLED,
    TradeStatus.STOP_PLACED,
)
POSSIBLY_OPEN_STATUSES: tuple[TradeStatus, ...] = (
    *CONFIRMED_OPEN_STATUSES,
    TradeStatus.UNCONFIRMED,
)


class OrderResult(BaseModel):
    """Result of an Alpaca order submission."""

    success: bool
    order_id: str | None = None
    fill_price: float | None = None
    filled_qty: int | None = None
    error: str | None = None
    # True when the fill poll expired with the order still live. Callers must
    # treat this as "unknown", never as "failed" — string-matching the error
    # message to detect it was the previous, fragile alternative.
    timed_out: bool = False


class TradeRecord(BaseModel):
    """Full trade record matching the trades table."""

    trade_id: int | None = None
    signal_id: int
    claude_log_id: int | None = None
    ticker: str
    side: str = "buy"
    quantity: int
    entry_price: float
    fill_price: float | None = None
    trailing_stop_pct: float
    stop_price: float
    status: TradeStatus = TradeStatus.PENDING
    alpaca_order_id: str | None = None
    alpaca_stop_order_id: str | None = None
    prompt_version: str | None = None
    opened_at: str | None = None
    closed_at: str | None = None
    close_price: float | None = None
    realized_pnl: float | None = None


class PositionSnapshot(BaseModel):
    """Current position state from Alpaca API."""

    ticker: str
    qty: int
    market_value: float
    entry_price: float
    current_price: float
    unrealized_pnl: float


class CycleResult(BaseModel):
    """Summary of one pipeline cycle run."""

    cycle_id: str
    started_at: str
    ended_at: str | None = None
    signals_processed: int = 0
    trades_executed: int = 0
    errors: list[str] = Field(default_factory=list)
    status: str = "running"


# ---------------------------------------------------------------------------
# Sprint 4: Drawdown, lockout, rejection logging, weekly reflection
# ---------------------------------------------------------------------------


class DrawdownLevel(str, Enum):
    """Portfolio drawdown severity level."""

    OK = "ok"
    WARNING = "warning"
    CRITICAL = "critical"
    HALT = "halt"


class DrawdownStatus(BaseModel):
    """Current drawdown state for the portfolio."""

    level: DrawdownLevel
    equity: float
    high_water_mark: float
    drawdown_pct: float
    is_halted: bool


class TinkerLockoutResult(BaseModel):
    """Result of checking the tinker lockout."""

    is_locked: bool
    reason: str = ""
    override_active: bool = False
    using_clean_config: bool = False


class RiskRejectionLog(BaseModel):
    """Structured log entry for a risk engine rejection."""

    signal_id: int | None = None
    ticker: str
    rejection_reason: RiskRejection
    current_value: str
    limit_value: str
    details: str = ""


class WeeklyReflection(BaseModel):
    """Reflection Layer 3 output — weekly meta-reflection from Claude."""

    patterns_detected: list[str] = Field(default_factory=list)
    strengths_observed: list[str] = Field(default_factory=list)
    concerns: list[str] = Field(default_factory=list)
    attention_area: str = ""
    summary: str = ""
    cost_usd: float = 0.0
    week_ending: str = ""


class DailySummary(BaseModel):
    """Data for the daily console summary."""

    portfolio_value: float
    daily_pnl: float
    open_positions: list[PositionSnapshot]
    signals_processed: int
    trades_executed: int
    signals_rejected: list[str]
    risk_engine_status: str
    drawdown_status: DrawdownStatus | None = None
    rejection_counts: dict[str, int] = Field(default_factory=dict)
    lockout_active: bool = False
    silence_days_remaining: int | None = None


class PostTradeReflection(BaseModel):
    """Reflection Layer 2 output for a closed trade."""

    trade_id: int
    ticker: str
    thesis: str
    price_action_summary: str
    pnl: float
    time_held_days: int
    post_mortem: str
