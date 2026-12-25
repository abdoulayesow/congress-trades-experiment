"""Versioned prompt template loader.

Validates prompt files exist on startup.
Loads prompt templates for Claude calls.
"""

import sys
from pathlib import Path

from rich.console import Console

PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# Maps prompt name to the config attribute holding its version
REQUIRED_PROMPTS = {
    "claude_decision": "decision_prompt_version",
    "claude_weekly_reflection": "reflection_prompt_version",
}


def validate_prompts(config) -> None:
    """Check all configured prompt versions exist on disk. Exit if not."""
    console = Console(stderr=True)
    missing: list[str] = []

    for prompt_name, config_key in REQUIRED_PROMPTS.items():
        version = getattr(config.claude, config_key)
        path = PROMPTS_DIR / f"{prompt_name}.{version}.md"
        if not path.exists():
            missing.append(str(path))

    if missing:
        console.print("[red]ERROR:[/red] Missing prompt template files:")
        for m in missing:
            console.print(f"  [red]✗[/red] {m}")
        console.print(
            "\nCheck config.yaml prompt versions and ensure matching files exist in prompts/"
        )
        sys.exit(1)


def load_prompt(name: str, version: str) -> str:
    """Load a prompt template file by name and version.

    Args:
        name: Prompt name (e.g. 'claude_decision')
        version: Version string (e.g. 'v1')

    Returns:
        The template content as a string.

    Raises:
        FileNotFoundError: If the prompt file doesn't exist.
    """
    path = PROMPTS_DIR / f"{name}.{version}.md"
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")
