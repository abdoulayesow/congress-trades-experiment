"""Rotating file logger for CapTrader."""

import logging
import os
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

REDACTED = "***REDACTED***"

# Env vars whose *values* must never reach a log line, wherever they appear.
SECRET_ENV_VARS = (
    "FINNHUB_API_KEY",
    "QUIVER_API_KEY",
    "ANTHROPIC_API_KEY",
    "ALPACA_API_KEY",
    "ALPACA_SECRET_KEY",
    "TELEGRAM_BOT_API_TOKEN",
    "DASHBOARD_PUSH_SECRET",
)

# Backstop for secrets we don't hold in env: credential-shaped query params.
# `requests` puts the full URL in HTTPError messages, which is how the Finnhub
# key ended up in the log 923 times.
_QUERY_SECRET_RE = re.compile(
    r"(?i)\b(token|api_?key|secret|password|access_token)=([^&\s\"'>]+)"
)
_BEARER_RE = re.compile(r"(?i)\b(Bearer|Basic)\s+([A-Za-z0-9._\-+/=]{8,})")

# Shorter than this and it is a placeholder, not a credential; redacting it
# would scribble over unrelated log text.
_MIN_SECRET_LEN = 8


def redact_secrets(text: str) -> str:
    """Strip credentials from a log line.

    Belt and braces: exact env-var values first (catches keys in headers and
    request bodies), then credential-shaped patterns (catches keys we never
    loaded, and keys added later without touching this file).
    """
    if not text:
        return text

    for var in SECRET_ENV_VARS:
        value = os.environ.get(var)
        if value and len(value) >= _MIN_SECRET_LEN:
            text = text.replace(value, REDACTED)

    text = _QUERY_SECRET_RE.sub(rf"\1={REDACTED}", text)
    text = _BEARER_RE.sub(rf"\1 {REDACTED}", text)
    return text


class RedactingFormatter(logging.Formatter):
    """Formatter that strips credentials from the fully-rendered log line.

    Deliberately a formatter and not a filter. A filter only sees
    `record.getMessage()`, but a record logged with `exc_info=True` renders its
    traceback later, straight from `record.exc_info` — and an HTTPError
    traceback carries the same request URL that leaked in the first place.
    The formatter is the one place that sees message *and* traceback.
    """

    def format(self, record: logging.LogRecord) -> str:
        try:
            return redact_secrets(super().format(record))
        except Exception:
            # A log line the operator needs must never vanish because
            # redaction hit an edge case. Emit something safe instead.
            return f"{record.levelname}: <log line suppressed: formatting error>"


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return the captrader logger.

    Args:
        level: Log level string (DEBUG, INFO, WARNING, ERROR).

    Returns:
        Configured logger instance.
    """
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    logger = logging.getLogger("captrader")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Avoid duplicate handlers on re-init
    if logger.handlers:
        return logger

    # Rotating file handler: 10MB per file, keep 5 backups
    fh = RotatingFileHandler(
        log_dir / "captrader.log",
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    fh.setFormatter(
        RedactingFormatter("%(asctime)s | %(levelname)-8s | %(name)s | %(message)s")
    )
    logger.addHandler(fh)

    # Console handler — only warnings and above (rich handles pretty output)
    ch = logging.StreamHandler()
    ch.setLevel(logging.WARNING)
    ch.setFormatter(RedactingFormatter("%(levelname)s: %(message)s"))
    logger.addHandler(ch)

    return logger
