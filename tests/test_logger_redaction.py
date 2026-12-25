"""Credentials must never reach a log line.

The Finnhub key landed in logs/captrader.log 923 times because `requests`
embeds the full request URL — query string and all — in the HTTPError message,
and the earnings-fetch handler logged that exception verbatim. The fix is a
handler-level filter rather than a fix at that one call site, so the next
module to log an exception carrying a URL is covered without remembering to.
"""

import logging

import pytest

from monitoring.logger import (
    REDACTED,
    RedactingFormatter,
    redact_secrets,
)


@pytest.fixture
def finnhub_key(monkeypatch):
    key = "fakefinnhubkey000000fakefinnhubkey000001"
    monkeypatch.setenv("FINNHUB_API_KEY", key)
    return key


def test_redacts_the_exact_leak_that_occurred(finnhub_key):
    """The real log line, verbatim, from 2026-08-03."""
    leaked = (
        "Earnings fetch failed for AXP: 429 Client Error: Too Many Requests "
        "for url: https://finnhub.io/api/v1/calendar/earnings"
        f"?from=2026-08-03&to=2026-11-01&symbol=AXP&token={finnhub_key}"
    )
    cleaned = redact_secrets(leaked)
    assert finnhub_key not in cleaned
    assert REDACTED in cleaned
    # The diagnostic value of the line survives.
    assert "429" in cleaned
    assert "AXP" in cleaned


def test_redacts_env_secret_anywhere_not_just_query_params(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-supersecretvalue123")
    assert "sk-ant-supersecretvalue123" not in redact_secrets(
        "call failed with header x-api-key: sk-ant-supersecretvalue123"
    )


def test_redacts_credential_shaped_params_never_seen_in_env(monkeypatch):
    """A key we do not hold in env is still caught by shape."""
    for var in ("FINNHUB_API_KEY", "QUIVER_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    cleaned = redact_secrets("GET https://x.example/v1?api_key=abcdef1234567890&sym=A")
    assert "abcdef1234567890" not in cleaned
    assert "sym=A" in cleaned


def test_redacts_bearer_tokens():
    cleaned = redact_secrets("Authorization: Bearer qvr_live_abcdef1234567890")
    assert "qvr_live_abcdef1234567890" not in cleaned
    assert "Bearer" in cleaned


def test_short_placeholder_is_not_redacted(monkeypatch):
    """`your_key_here`-style placeholders must not scribble over log text."""
    monkeypatch.setenv("FINNHUB_API_KEY", "abc")
    assert redact_secrets("fetching abc shares of ABC") == "fetching abc shares of ABC"


def test_unset_secret_does_not_redact_everything(monkeypatch):
    monkeypatch.delenv("FINNHUB_API_KEY", raising=False)
    text = "Earnings fetch failed for AXP: timeout"
    assert redact_secrets(text) == text


def test_clean_line_passes_through_untouched(finnhub_key):
    text = "Claude recommends BUY ESLT (confidence=0.60, stop=17.0%)"
    assert redact_secrets(text) == text


def _record(logger, msg, args, exc_info=None):
    return logger.makeRecord(
        logger.name, logging.WARNING, __file__, 0, msg, args, exc_info,
    )


def test_formatter_redacts_lazily_formatted_record(finnhub_key):
    """The secret arrives via record.args, not record.msg."""
    logger = logging.getLogger("captrader.test.redaction")
    record = _record(
        logger, "Earnings fetch failed for %s: %s",
        ("AXP", f"url ...&token={finnhub_key}"),
    )
    out = RedactingFormatter("%(message)s").format(record)
    assert finnhub_key not in out
    assert REDACTED in out


def test_formatter_redacts_secrets_inside_tracebacks(finnhub_key):
    """The gap a logging.Filter cannot close: exc_info renders separately."""
    logger = logging.getLogger("captrader.test.redaction")
    try:
        raise RuntimeError(
            f"429 for url: https://finnhub.io/x?token={finnhub_key}"
        )
    except RuntimeError:
        import sys
        record = _record(logger, "fetch blew up", (), sys.exc_info())

    out = RedactingFormatter("%(message)s").format(record)
    assert "Traceback" in out, "expected the traceback to be rendered"
    assert finnhub_key not in out
    assert REDACTED in out


def test_formatter_never_drops_a_record():
    """Redaction failure must not silence an operator-facing warning."""
    logger = logging.getLogger("captrader.test.redaction")

    class Exploding:
        def __str__(self):
            raise RuntimeError("boom")

    out = RedactingFormatter("%(message)s").format(
        _record(logger, "%s", (Exploding(),))
    )
    assert "suppressed" in out


def test_setup_logging_uses_redacting_formatter_on_every_handler(
    tmp_path, monkeypatch,
):
    monkeypatch.chdir(tmp_path)
    logging.getLogger("captrader").handlers.clear()
    from monitoring.logger import setup_logging

    logger = setup_logging("INFO")
    assert logger.handlers, "expected handlers to be configured"
    for handler in logger.handlers:
        assert isinstance(handler.formatter, RedactingFormatter), (
            f"{handler!r} would emit un-redacted output"
        )
    logging.getLogger("captrader").handlers.clear()
