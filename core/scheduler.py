"""APScheduler configuration — runs the pipeline on a schedule.

Only runs on market days (weekdays, excluding US market holidays).
Each run fully completes before the next can start (max_instances=1).
"""

import logging
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from core.config import CapTraderConfig

logger = logging.getLogger("captrader")


# NYSE holidays — hardcoded for 2026-2027.
# Update annually. Source: NYSE holiday schedule.
_NYSE_HOLIDAYS: set[date] = {
    # 2026
    date(2026, 1, 1),    # New Year's Day
    date(2026, 1, 19),   # MLK Day
    date(2026, 2, 16),   # Presidents' Day
    date(2026, 4, 3),    # Good Friday
    date(2026, 5, 25),   # Memorial Day
    date(2026, 6, 19),   # Juneteenth
    date(2026, 7, 3),    # Independence Day (observed)
    date(2026, 9, 7),    # Labor Day
    date(2026, 11, 26),  # Thanksgiving
    date(2026, 12, 25),  # Christmas
    # 2027
    date(2027, 1, 1),    # New Year's Day
    date(2027, 1, 18),   # MLK Day
    date(2027, 2, 15),   # Presidents' Day
    date(2027, 3, 26),   # Good Friday
    date(2027, 5, 31),   # Memorial Day
    date(2027, 6, 18),   # Juneteenth (observed)
    date(2027, 7, 5),    # Independence Day (observed)
    date(2027, 9, 6),    # Labor Day
    date(2027, 11, 25),  # Thanksgiving
    date(2027, 12, 24),  # Christmas (observed)
}


def is_market_day(check_date: date | None = None) -> bool:
    """Return True if the given date is a market trading day.

    Market days are weekdays (Mon-Fri) that are not NYSE holidays.
    """
    if check_date is None:
        check_date = date.today()

    # Weekend check (Mon=0, Sun=6)
    if check_date.weekday() >= 5:
        return False

    # Holiday check
    if check_date in _NYSE_HOLIDAYS:
        return False

    return True


def _pipeline_job(config: CapTraderConfig, paper: bool) -> None:
    """Job function called by the scheduler. Wraps the pipeline cycle."""
    if not is_market_day():
        logger.info("Not a market day — skipping pipeline cycle")
        return

    from core.pipeline import run_pipeline_cycle
    run_pipeline_cycle(config, paper)


def _weekly_reflection_job(config: CapTraderConfig) -> None:
    """Job function for the weekly meta-reflection (Layer 3, S10.1).

    Runs Sunday evening. Resets the weekly cost counter, then
    generates the reflection via Claude call.
    """
    from ai.weekly_reflection import generate_weekly_reflection, reset_weekly_cost

    # CH-040. Layer 3 is "direction of attention, not a prompt-change command"
    # (VISION §5a). A closed program has no next decision for that attention to
    # direct, so the call buys nothing — and it ran six times between the
    # 2026-09-02 closure and 2026-10-11, reporting funnel attrition on a funnel
    # that cannot lead anywhere. The cost counter is still reset, so the weekly
    # accounting stays continuous.
    #
    # Layer 2 (post-trade reflection) is NOT gated and must never be: NVDA's
    # eventual close has to produce its reflection, which is CH-032 condition 3.
    logger.info("Weekly reflection job started")
    reset_weekly_cost()

    if not config.execution.enabled:
        logger.info(
            "Weekly reflection SKIPPED — execution.enabled=false. "
            "No Claude call made; Layer 2 post-trade reflections are unaffected."
        )
        return

    # CH-041. The flag alone is not the entry condition: the pipeline gates
    # entries on the flag AND on a recorded governance authorization. Checking
    # only the flag here meant `enabled: true` with no marker blocked entries
    # correctly while still paying for a weekly judgment on a program whose
    # entries were unauthorized — the spend CH-040 existed to stop.
    from strategy.phase_gate import validate_execution_authorization

    unauthorized = validate_execution_authorization()
    if unauthorized:
        logger.info(
            "Weekly reflection SKIPPED — entries are not authorized: %s. "
            "No Claude call made; Layer 2 post-trade reflections are unaffected.",
            "; ".join(unauthorized),
        )
        return

    try:
        reflection = generate_weekly_reflection(config.claude)
        if reflection:
            logger.info("Weekly reflection complete: %d patterns detected",
                        len(reflection.patterns_detected))
        else:
            logger.warning("Weekly reflection produced no output")
    except Exception as e:
        logger.error("Weekly reflection job failed: %s", e)


def create_scheduler(config: CapTraderConfig, paper: bool = True) -> BackgroundScheduler:
    """Create and configure the APScheduler with pipeline jobs.

    Adds one cron job per scan_time in config.schedule.scan_times.
    Uses BackgroundScheduler so main.py can also run other tasks.
    max_instances=1 ensures runs don't overlap.
    """
    scheduler = BackgroundScheduler(timezone=config.schedule.timezone)

    for scan_time in config.schedule.scan_times:
        hour, minute = scan_time.split(":")
        trigger = CronTrigger(
            hour=int(hour),
            minute=int(minute),
            timezone=config.schedule.timezone,
        )
        scheduler.add_job(
            _pipeline_job,
            trigger=trigger,
            args=[config, paper],
            id=f"pipeline_{scan_time}",
            name=f"Pipeline scan at {scan_time}",
            max_instances=1,
            coalesce=True,
        )
        logger.info("Scheduled pipeline scan at %s %s", scan_time, config.schedule.timezone)

    # S10.1: Weekly meta-reflection — Sunday at 18:00 ET
    weekly_trigger = CronTrigger(
        day_of_week="sun",
        hour=18,
        minute=0,
        timezone=config.schedule.timezone,
    )
    scheduler.add_job(
        _weekly_reflection_job,
        trigger=weekly_trigger,
        args=[config],
        id="weekly_reflection",
        name="Weekly meta-reflection (Layer 3)",
        max_instances=1,
        coalesce=True,
    )
    logger.info("Scheduled weekly reflection: Sunday 18:00 %s", config.schedule.timezone)

    return scheduler
