"""Politician table seeding from external sources.

Structural placeholder. Real seeding implementations land in follow-up
CHs once a viable data source is identified.
"""

import logging

logger = logging.getLogger("captrader")


def seed_politicians(source: str) -> int:
    """Seed the politicians table from the named source. Returns count seeded."""
    logger.info("seed_politicians called with source=%s (stub — no-op)", source)
    return 0
