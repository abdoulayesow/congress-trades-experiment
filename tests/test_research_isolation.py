"""The research harness may import the bot. The bot may never import it.

STORY_MAP S13.1 makes this a binding acceptance criterion, and it is not
pedantry: the moment production code imports a research module, the research
module acquires the ability to change trading behaviour, and the whole point
of a read-only instrument evaporates.
"""

import ast
import pathlib

import pytest

REPO = pathlib.Path(__file__).resolve().parent.parent
PRODUCTION_DIRS = ["core", "strategy", "ai", "execution", "data", "monitoring"]


def _imports(path):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name
        elif isinstance(node, ast.ImportFrom) and node.module:
            yield node.module


@pytest.mark.parametrize("pkg", PRODUCTION_DIRS)
def test_production_never_imports_research(pkg):
    offenders = []
    for py in (REPO / pkg).rglob("*.py"):
        for mod in _imports(py):
            if mod == "research" or mod.startswith("research."):
                offenders.append(f"{py.relative_to(REPO)} imports {mod}")
    assert not offenders, (
        "production code imports the research harness:\n  " + "\n  ".join(offenders)
    )


def test_research_does_not_import_the_live_pipeline():
    """Reusing pure strategy functions is the point; importing the orchestrator
    or the execution layer is not — that would make a study capable of placing
    an order."""
    forbidden = {"core.pipeline", "execution.broker", "execution.position_tracker",
                 "main"}
    offenders = []
    for py in (REPO / "research").rglob("*.py"):
        for mod in _imports(py):
            if mod in forbidden:
                offenders.append(f"{py.relative_to(REPO)} imports {mod}")
    assert not offenders, "research imports live-trading modules:\n  " + "\n  ".join(offenders)


def test_research_never_writes_to_the_live_db():
    """Read-only means read-only. Any write API against captrader.db is a bug."""
    offenders = []
    for py in (REPO / "research").rglob("*.py"):
        src = py.read_text()
        for marker in ("set_system_state", "log_system_event", "INSERT INTO",
                       "UPDATE ", "DELETE FROM", "store_filter_results"):
            if marker in src:
                offenders.append(f"{py.relative_to(REPO)} contains {marker!r}")
    assert not offenders, "research writes to the DB:\n  " + "\n  ".join(offenders)
