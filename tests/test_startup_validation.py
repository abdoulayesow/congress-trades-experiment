"""Startup environment/connectivity validation (CH-049).

The service's remaining job is keeping NVDA's server-side trailing stop
reconciled (CH-032 conditions 3 and 4). The unit is `Restart=on-failure`, so
anything that aborts startup is a crash loop. Before CH-049 a cancelled Quiver
subscription did exactly that: a 401 from an API that `execution.enabled:
false` never calls would `sys.exit(1)`.

These tests pin which failures may stop startup and which may not. There were
no tests on this path at all before CH-049, which is why the trap was invisible.
"""

import pytest

from core import config as cfg

_ALL_KEYS = (
    "ALPACA_API_KEY",
    "ALPACA_SECRET_KEY",
    "ANTHROPIC_API_KEY",
    "QUIVER_API_KEY",
    "FINNHUB_API_KEY",
)


@pytest.fixture
def env(monkeypatch):
    """Every key present and plausible; tests remove what they are about."""
    for key in _ALL_KEYS:
        monkeypatch.setenv(key, f"test-{key.lower()}-value")
    monkeypatch.setenv("ALPACA_PAPER", "true")
    return monkeypatch


class _Resp:
    def __init__(self, status_code: int, text: str = ""):
        self.status_code = status_code
        self.text = text


def _responder(statuses: dict[str, int]):
    """Map a URL fragment to a status code; default 200."""
    def _get(url, **kwargs):
        for fragment, status in statuses.items():
            if fragment in url:
                return _Resp(status)
        return _Resp(200)
    return _get


# ---------------------------------------------------------------------------
# Missing keys
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("missing", ["ALPACA_API_KEY", "ALPACA_SECRET_KEY"])
def test_missing_broker_key_aborts_startup(env, missing):
    """The broker is the one dependency still doing work. Fatal, deliberately."""
    env.delenv(missing)
    with pytest.raises(SystemExit) as exc:
        cfg.validate_environment(test_connectivity=False, paper=True)
    assert exc.value.code == 1


@pytest.mark.parametrize("missing", ["ANTHROPIC_API_KEY", "QUIVER_API_KEY"])
def test_missing_gated_key_does_not_abort_startup(env, missing):
    """CH-049: these sit behind the closed gate. Missing must warn, not exit."""
    env.delenv(missing)
    cfg.validate_environment(test_connectivity=False, paper=True)


def test_placeholder_gated_key_does_not_abort_startup(env):
    """An unfilled `.env` template value is treated as absent, not fatal."""
    env.setenv("QUIVER_API_KEY", "your_quiver_key_here")
    cfg.validate_environment(test_connectivity=False, paper=True)


def test_placeholder_broker_key_still_aborts_startup(env):
    env.setenv("ALPACA_API_KEY", "your_alpaca_key_here")
    with pytest.raises(SystemExit):
        cfg.validate_environment(test_connectivity=False, paper=True)


# ---------------------------------------------------------------------------
# Connectivity failures
# ---------------------------------------------------------------------------

def test_cancelled_quiver_subscription_does_not_abort_startup(env, monkeypatch):
    """The exact CH-049 scenario: subscription cancelled, key now 401."""
    monkeypatch.setattr(
        "requests.get", _responder({"quiverquant.com": 401})
    )
    cfg.validate_environment(test_connectivity=True, paper=True)


def test_revoked_anthropic_key_does_not_abort_startup(env, monkeypatch):
    monkeypatch.setattr(
        "requests.get", _responder({"api.anthropic.com": 401})
    )
    cfg.validate_environment(test_connectivity=True, paper=True)


def test_all_gated_apis_down_together_does_not_abort_startup(env, monkeypatch):
    monkeypatch.setattr("requests.get", _responder({
        "quiverquant.com": 401,
        "api.anthropic.com": 401,
        "finnhub.io": 401,
    }))
    cfg.validate_environment(test_connectivity=True, paper=True)


def test_broken_broker_key_aborts_startup(env, monkeypatch):
    """A dead Alpaca key must still fail loudly — it holds the open stop."""
    monkeypatch.setattr(
        "requests.get", _responder({"paper-api.alpaca.markets": 401})
    )
    with pytest.raises(SystemExit) as exc:
        cfg.validate_environment(test_connectivity=True, paper=True)
    assert exc.value.code == 1


def test_broker_unreachable_aborts_startup(env, monkeypatch):
    import requests

    def _get(url, **kwargs):
        if "alpaca.markets" in url:
            raise requests.RequestException("connection refused")
        return _Resp(200)

    monkeypatch.setattr("requests.get", _get)
    with pytest.raises(SystemExit):
        cfg.validate_environment(test_connectivity=True, paper=True)


# ---------------------------------------------------------------------------
# The classification is data, not a string prefix
# ---------------------------------------------------------------------------

def test_errors_are_tagged_with_their_service(env, monkeypatch):
    monkeypatch.setattr("requests.get", _responder({
        "quiverquant.com": 401,
        "paper-api.alpaca.markets": 500,
    }))
    tagged = cfg.check_api_connectivity_tagged()
    services = {service for service, _msg in tagged}
    assert services == {"Quiver", "Alpaca"}
    assert all(isinstance(msg, str) and msg for _s, msg in tagged)


def test_only_the_broker_is_startup_fatal():
    assert cfg.STARTUP_FATAL_APIS == frozenset({"Alpaca"})


def test_gated_keys_are_not_required():
    assert set(cfg.REQUIRED_ENV_VARS) == {"ALPACA_API_KEY", "ALPACA_SECRET_KEY"}
    assert set(cfg.GATED_ENV_VARS) == {"ANTHROPIC_API_KEY", "QUIVER_API_KEY"}
    assert not set(cfg.REQUIRED_ENV_VARS) & set(cfg.GATED_ENV_VARS)


# ---------------------------------------------------------------------------
# `make doctor` must still report what startup now tolerates
# ---------------------------------------------------------------------------

def test_doctor_still_sees_the_quiver_failure(env, monkeypatch):
    """Startup tolerating it must not make it invisible to the diagnostic."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    plain = cfg.check_api_connectivity()
    assert len(plain) == 1
    assert "Quiver" in plain[0]
    assert all(isinstance(e, str) for e in plain)


# ---------------------------------------------------------------------------
# Fail safe, not fail open (Critical Rule 5)
# ---------------------------------------------------------------------------

def test_no_quiver_key_yields_no_signals_rather_than_raising(env):
    """With no key the fetcher returns `[]`, so screening finds no candidates."""
    from data.congress import fetch_congress_signals

    env.delenv("QUIVER_API_KEY")
    assert fetch_congress_signals() == []


# ---------------------------------------------------------------------------
# CH-049 review round. Everything below pins a behaviour that an adversarial
# neutering walked straight through in the first version: the tolerated-failure
# notice, the single ERROR header, the gate-state conditioning, the durable
# record, and the fail-safe claim itself.
# ---------------------------------------------------------------------------

@pytest.fixture
def recorded_events(monkeypatch):
    """Capture `system_events` writes without touching the real database."""
    calls: list[tuple[str, str | None]] = []
    import data.database

    monkeypatch.setattr(
        data.database, "log_system_event",
        lambda event_type, details=None: calls.append((event_type, details)),
    )
    return calls


def test_tolerated_failure_is_named_in_the_operator_notice(env, monkeypatch, capsys):
    """Deleting the notice entirely used to leave the whole suite green."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    out = capsys.readouterr().err
    assert "Non-fatal" in out
    assert "Quiver" in out


def test_tolerated_failure_reaches_the_log_file(env, monkeypatch, caplog):
    """stderr is not a record. This must land in logs/captrader.log."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    with caplog.at_level("WARNING", logger="captrader"):
        cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    assert any("Quiver" in r.getMessage() for r in caplog.records)


def test_tolerated_failure_is_recorded_in_system_events(
    env, monkeypatch, recorded_events
):
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    assert [e for e, _d in recorded_events] == ["startup_dependency_tolerated"]


def test_missing_gated_key_is_also_recorded(env, recorded_events):
    env.delenv("QUIVER_API_KEY")
    cfg.validate_environment(test_connectivity=False, entries_enabled=False, paper=True)
    assert ("startup_dependency_tolerated", None) not in recorded_events
    assert any("QUIVER_API_KEY" in (d or "") for _e, d in recorded_events)


# --- the tolerance must not assert a gate state it did not check -----------

def test_notice_does_not_claim_the_gate_when_caller_did_not_say(
    env, monkeypatch, capsys
):
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, paper=True)  # entries_enabled omitted
    out = capsys.readouterr().err
    assert "entries are disabled" not in out
    assert "not required at" in out


def test_entries_enabled_escalates_instead_of_reassuring(
    env, monkeypatch, capsys, caplog, recorded_events
):
    """A dead gated dependency with entries ON is a real problem, not a note."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    with caplog.at_level("ERROR", logger="captrader"):
        cfg.validate_environment(test_connectivity=True, entries_enabled=True, paper=True)
    out = capsys.readouterr().err
    assert "DEGRADED" in out
    assert "Non-fatal" not in out
    assert any(r.levelname == "ERROR" for r in caplog.records)
    assert [e for e, _d in recorded_events] == ["startup_dependency_degraded"]


def test_entries_enabled_still_does_not_abort_startup(env, monkeypatch):
    """Escalating must not re-arm the start-limit failure CH-049 removed."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, entries_enabled=True, paper=True)


# --- presentation: exactly one ERROR header, and only for fatal ------------

def test_error_header_printed_once_by_the_doctor_wrapper(env, monkeypatch, capsys):
    """It used to print inside the tagged fn too, so the log read
    'ERROR ... Non-fatal' and doctor printed the header twice."""
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.check_api_connectivity()
    assert capsys.readouterr().err.count("API connectivity issues") == 1


def test_startup_prints_no_error_header_for_a_tolerated_failure(
    env, monkeypatch, capsys
):
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    assert "API connectivity issues" not in capsys.readouterr().err


# --- the composite production scenario: key deleted AND probes run ---------

def test_deleted_gated_key_with_probes_running_does_not_abort(env, monkeypatch):
    """The literal scenario after the operator edits `.env`."""
    env.delenv("QUIVER_API_KEY")
    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)


# --- the tag is a symbol, and nothing can join the tolerated set silently --

def test_fatal_set_is_built_from_the_service_enum():
    assert cfg.STARTUP_FATAL_APIS == frozenset({cfg.ApiService.ALPACA})
    assert cfg.STARTUP_FATAL_APIS <= set(cfg.ApiService)


def test_every_emitted_tag_is_a_known_service(env, monkeypatch):
    """A new probe must be classified explicitly, not default to non-fatal."""
    monkeypatch.setattr("requests.get", _responder({
        "paper-api.alpaca.markets": 500,
        "api.anthropic.com": 401,
        "quiverquant.com": 401,
        "finnhub.io": 401,
    }))
    tagged = cfg.check_api_connectivity_tagged()
    assert len(tagged) == 4
    assert all(isinstance(e.service, cfg.ApiService) for e in tagged)


def test_unconfigured_predicate_ignores_surrounding_whitespace(env):
    """The two call sites disagreed about this; now there is one predicate."""
    env.setenv("QUIVER_API_KEY", "  your_quiver_key  ")
    assert cfg.is_unconfigured("QUIVER_API_KEY")
    env.setenv("QUIVER_API_KEY", "   ")
    assert cfg.is_unconfigured("QUIVER_API_KEY")
    env.setenv("QUIVER_API_KEY", " real-looking-value ")
    assert not cfg.is_unconfigured("QUIVER_API_KEY")


# --- `make doctor` must still NAME what startup tolerates ------------------

def test_doctor_reports_a_missing_gated_key(env, monkeypatch, capsys):
    """Removing these from REQUIRED made doctor stop mentioning them at all."""
    import doctor

    env.delenv("QUIVER_API_KEY")
    monkeypatch.setattr("requests.get", _responder({}))
    doctor.main()
    assert "QUIVER_API_KEY" in capsys.readouterr().out


def test_doctor_classifies_gated_as_warn_and_broker_as_fail(env, monkeypatch, capsys):
    """Doctor must classify the same way startup does, from the same constant.

    Asserted on the printed classification rather than on `doctor.main()`'s
    exit code: doctor runs other checks whose outcome depends on the
    environment, and it returns 0/1 rather than a count, so an unrelated
    failure elsewhere would mask this. The classification is the thing CH-049
    changed.
    """
    import doctor

    monkeypatch.setattr("requests.get", _responder({"quiverquant.com": 401}))
    doctor.main()
    out = capsys.readouterr().out
    quiver_line = next(ln for ln in out.splitlines() if "Quiver API key" in ln)
    assert "WARN" in quiver_line and "FAIL" not in quiver_line
    assert "tolerated at startup" in quiver_line

    monkeypatch.setattr("requests.get", _responder({"paper-api.alpaca.markets": 401}))
    doctor.main()
    out = capsys.readouterr().out
    alpaca_line = next(ln for ln in out.splitlines() if "Alpaca API returned" in ln)
    assert "FAIL" in alpaca_line and "tolerated" not in alpaca_line


# --- fail safe, not fail open (Critical Rule 5) ----------------------------

def test_no_quiver_key_short_circuits_without_calling_the_api(env, monkeypatch):
    """`[]` is returned on a missing key AND on a request error, so without
    stubbing this test could not tell a short-circuit from a live 30s call."""
    from data import congress

    called: list[str] = []
    monkeypatch.setattr(
        "requests.get",
        lambda url, **kw: called.append(url) or _Resp(200, "[]"),
    )
    env.delenv("QUIVER_API_KEY")
    assert congress.fetch_congress_signals() == []
    assert called == []


# ---------------------------------------------------------------------------
# No credential may reach a durable sink (flagged on PR #53 by the background
# security review, and introduced by CH-049's own durability fix).
# ---------------------------------------------------------------------------

_FAKE_TOKEN = "d1abcdef23456789abcdef0123456789"


def test_probe_exception_url_does_not_leak_the_key_to_the_console(
    env, monkeypatch, capsys
):
    """`requests` puts the full URL in its exception text, query string and all.

    This is how this project logged the Finnhub token 923 times
    (`monitoring/logger.py`). The logging formatter redacts; `console.print`
    has no filter in front of it.
    """
    import requests

    env.setenv("FINNHUB_API_KEY", _FAKE_TOKEN)

    def _get(url, **kwargs):
        if "finnhub.io" in url:
            raise requests.RequestException(
                "HTTPSConnectionPool: Max retries exceeded with url: "
                f"/api/v1/calendar/earnings?symbol=AAPL&token={_FAKE_TOKEN}"
            )
        return _Resp(200)

    monkeypatch.setattr("requests.get", _get)
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    assert _FAKE_TOKEN not in capsys.readouterr().err


def test_probe_exception_url_does_not_leak_the_key_to_system_events(
    env, monkeypatch, recorded_events
):
    """`log_system_event` is a direct INSERT — the log formatter never sees it."""
    import requests

    env.setenv("FINNHUB_API_KEY", _FAKE_TOKEN)

    def _get(url, **kwargs):
        if "finnhub.io" in url:
            raise requests.RequestException(f"url: ...?token={_FAKE_TOKEN}")
        return _Resp(200)

    monkeypatch.setattr("requests.get", _get)
    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)
    assert recorded_events
    assert all(_FAKE_TOKEN not in (d or "") for _e, d in recorded_events)


def test_log_system_event_redacts_at_the_sink(tmp_path, monkeypatch):
    """Redacted in the shared function, so the next caller is covered too."""
    from data import database

    stored: list[tuple] = []

    class _Conn:
        def execute(self, _sql, params):
            stored.append(params)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    monkeypatch.setattr(database, "get_db", lambda: _Conn())
    database.log_system_event("test_event", f"leaked token={_FAKE_TOKEN}")
    assert stored
    assert _FAKE_TOKEN not in stored[0][1]
    assert "REDACTED" in stored[0][1]
