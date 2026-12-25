"""CH-051 — "paper" must mean paper.

Critical Rule 4: live trading needs BOTH ALPACA_PAPER=false in .env AND the
--live flag. Before CH-051 only `--live` alone was refused. ALPACA_PAPER=false
alone passed no gate: `paper` became False, every broker call went to the live
endpoint, and the log said "Paper trading mode (default)". The service unit
runs main.py without --live, so a single .env edit produced that state.

These tests watch behaviour — what main() calls, with what mode, and which
endpoint the probe hits — not the source text.
"""

import logging
import sys

import pytest

from core import config as cfg

_PAPER_HOST = "https://paper-api.alpaca.markets"
_LIVE_HOST = "https://api.alpaca.markets"


class _Reached(BaseException):
    """Stops main() at a chosen call. BaseException so no handler swallows it."""

    def __init__(self, **observed):
        super().__init__(observed)
        self.observed = observed


def _forbidden(name: str):
    def _call(*args, **kwargs):
        raise _Reached(forbidden=name)
    return _call


def _set_alpaca_paper(monkeypatch, value: str | None) -> None:
    if value is None:
        monkeypatch.delenv("ALPACA_PAPER", raising=False)
    else:
        monkeypatch.setenv("ALPACA_PAPER", value)


@pytest.fixture
def run_main(monkeypatch):
    """Run main.main() with the given argv and ALPACA_PAPER, .env not read."""
    import main

    monkeypatch.setattr(main, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setattr(
        main, "setup_logging", lambda *a, **k: logging.getLogger("ch051_test")
    )

    def _run(argv: list[str], alpaca_paper: str | None) -> None:
        monkeypatch.setattr(sys, "argv", ["main.py", *argv])
        _set_alpaca_paper(monkeypatch, alpaca_paper)
        main.main()

    return _run


# ---------------------------------------------------------------------------
# The resolver
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "alpaca_paper, live_flag, expected_paper",
    [
        (None, False, True),
        ("true", False, True),
        ("false", True, False),
        ("FALSE", True, False),
    ],
)
def test_agreeing_opt_ins_resolve(monkeypatch, alpaca_paper, live_flag, expected_paper):
    _set_alpaca_paper(monkeypatch, alpaca_paper)
    assert cfg.resolve_paper_mode(live_flag) is expected_paper


@pytest.mark.parametrize(
    "alpaca_paper, live_flag",
    [
        ("false", False),   # the CH-051 defect: env alone used to reach live
        ("False", False),
        (None, True),       # the pre-existing refusal, now in the same place
        ("true", True),
    ],
)
def test_one_opt_in_alone_is_refused(monkeypatch, alpaca_paper, live_flag):
    _set_alpaca_paper(monkeypatch, alpaca_paper)
    with pytest.raises(cfg.TradingModeConflict):
        cfg.resolve_paper_mode(live_flag)


# ---------------------------------------------------------------------------
# main(): the refusal happens before anything else runs
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argv, alpaca_paper, says",
    [
        ([], "false", "--live was not given"),
        (["--live"], None, "--live requires ALPACA_PAPER=false"),
    ],
)
def test_conflict_exits_before_logging_db_or_any_api_call(
    run_main, monkeypatch, capsys, argv, alpaca_paper, says
):
    import main
    import requests

    monkeypatch.setattr(main, "setup_logging", _forbidden("setup_logging"))
    monkeypatch.setattr(main, "load_config", _forbidden("load_config"))
    monkeypatch.setattr(main, "init_db", _forbidden("init_db"))
    monkeypatch.setattr(main, "validate_environment", _forbidden("validate_environment"))
    monkeypatch.setattr(requests, "get", _forbidden("requests.get"))

    with pytest.raises(SystemExit) as exc:
        run_main(argv, alpaca_paper)

    assert exc.value.code == 1
    assert says in capsys.readouterr().err


# ---------------------------------------------------------------------------
# main(): the resolved mode is the one every later step receives
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "argv, alpaca_paper, expected_paper",
    [
        ([], None, True),
        ([], "true", True),
        (["--live"], "false", False),
    ],
)
def test_validate_environment_receives_the_resolved_mode(
    run_main, monkeypatch, argv, alpaca_paper, expected_paper
):
    import main

    def _record(**kwargs):
        raise _Reached(**kwargs)

    monkeypatch.setattr(main, "validate_environment", _record)
    with pytest.raises(_Reached) as reached:
        run_main(argv, alpaca_paper)

    assert reached.value.observed["paper"] is expected_paper


def test_paper_startup_builds_a_paper_client_and_says_paper(
    run_main, monkeypatch, caplog
):
    """Follow the default startup to the first broker client it builds."""
    import main
    from execution import broker

    def _record_client(**kwargs):
        raise _Reached(paper=kwargs["paper"])

    broker.reset_client()
    monkeypatch.setattr(main, "validate_environment", lambda **k: None)
    monkeypatch.setattr(broker, "TradingClient", _record_client)

    try:
        with caplog.at_level(logging.INFO, logger="ch051_test"):
            with pytest.raises(_Reached) as reached:
                run_main([], None)
    finally:
        broker.reset_client()

    assert reached.value.observed["paper"] is True
    assert "Paper trading mode" in caplog.text
    assert "LIVE TRADING MODE" not in caplog.text


def test_live_startup_enters_the_live_gates_and_never_says_paper(
    run_main, monkeypatch, caplog
):
    """Both opt-ins → the live prerequisites run; the paper line never prints."""
    import main
    from execution import broker
    from strategy import phase_gate

    prerequisite_checks: list[object] = []

    def _block(config):
        prerequisite_checks.append(config)
        return ["blocked by test"]

    monkeypatch.setattr(main, "validate_environment", lambda **k: None)
    monkeypatch.setattr(broker, "TradingClient", _forbidden("TradingClient"))
    monkeypatch.setattr(phase_gate, "validate_live_prerequisites", _block)

    with caplog.at_level(logging.INFO, logger="ch051_test"):
        with pytest.raises(SystemExit) as exc:
            run_main(["--live"], "false")

    # The exit must be the live gate's, not any earlier one.
    assert len(prerequisite_checks) == 1
    assert exc.value.code == 1
    assert "Paper trading mode" not in caplog.text


# ---------------------------------------------------------------------------
# The startup probe hits the endpoint of the resolved mode
# ---------------------------------------------------------------------------

class _Resp:
    status_code = 200
    text = ""


@pytest.fixture
def probed_urls(monkeypatch):
    import requests

    urls: list[str] = []

    def _get(url, **kwargs):
        urls.append(url)
        return _Resp()

    monkeypatch.setattr(requests, "get", _get)
    return urls


def _alpaca_urls(urls: list[str]) -> list[str]:
    return [u for u in urls if "alpaca.markets" in u]


@pytest.mark.parametrize(
    "paper, alpaca_paper, host",
    [
        (True, "false", _PAPER_HOST),
        (False, "true", _LIVE_HOST),
    ],
)
def test_probe_follows_the_mode_it_is_given_not_the_env(
    monkeypatch, probed_urls, paper, alpaca_paper, host
):
    _set_alpaca_paper(monkeypatch, alpaca_paper)
    cfg.check_api_connectivity_tagged(paper=paper)
    assert [u.startswith(host) for u in _alpaca_urls(probed_urls)] == [True]


def test_validate_environment_probes_and_reports_the_given_mode(
    monkeypatch, probed_urls, capsys
):
    for key in (*cfg.REQUIRED_ENV_VARS, *cfg.GATED_ENV_VARS):
        monkeypatch.setenv(key, f"test-{key.lower()}")
    _set_alpaca_paper(monkeypatch, "false")

    cfg.validate_environment(test_connectivity=True, entries_enabled=False, paper=True)

    assert [u.startswith(_PAPER_HOST) for u in _alpaca_urls(probed_urls)] == [True]
    assert "Trading mode: PAPER" in capsys.readouterr().err
