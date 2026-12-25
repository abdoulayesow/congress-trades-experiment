"""Tests for core.config — Pydantic config validation."""

import pytest
import yaml
from pathlib import Path
from unittest.mock import patch

from core.config import CapTraderConfig, load_config


class TestCapTraderConfig:
    """Test config model validation."""

    def test_defaults_are_valid(self):
        """Default config should pass all validation."""
        config = CapTraderConfig()
        assert config.risk.max_open_positions == 5
        assert config.risk.trailing_stop_pct == 15.0
        assert config.claude.confidence_threshold == 0.6
        assert config.congress.min_amount == 1000
        assert config.technical.volume_ratio_min == 0.7

    def test_rsi_lower_must_be_less_than_upper(self):
        with pytest.raises(ValueError, match="rsi_lower"):
            CapTraderConfig(technical={"rsi_lower": 70, "rsi_upper": 30})

    def test_ma_fast_must_be_less_than_slow(self):
        with pytest.raises(ValueError, match="ma_momentum_fast"):
            CapTraderConfig(technical={"ma_momentum_fast": 50, "ma_momentum_slow": 10})

    def test_drawdown_thresholds_must_be_ordered(self):
        with pytest.raises(ValueError, match="Drawdown thresholds"):
            CapTraderConfig(
                risk={
                    "drawdown_warning_pct": 20.0,
                    "drawdown_critical_pct": 15.0,
                    "drawdown_halt_pct": 10.0,
                }
            )

    def test_invalid_time_format_rejected(self):
        with pytest.raises(ValueError, match="Invalid time"):
            CapTraderConfig(schedule={"scan_times": ["25:00"]})

    def test_risk_per_trade_bounds(self):
        with pytest.raises(ValueError):
            CapTraderConfig(risk={"max_risk_per_trade_pct": 50.0})

    def test_invalid_tif_rejected(self):
        with pytest.raises(ValueError, match="time_in_force"):
            CapTraderConfig(execution={"default_time_in_force": "invalid"})


class TestLoadConfig:
    """Test config file loading."""

    def test_loads_real_config_yaml(self):
        """The actual config.yaml in the repo should load cleanly."""
        config = load_config("config.yaml")
        assert config.risk.max_open_positions == 5
        assert config.schedule.timezone == "US/Eastern"

    def test_missing_config_exits(self):
        with pytest.raises(SystemExit):
            load_config("nonexistent.yaml")

    def test_invalid_yaml_exits(self, tmp_path):
        bad_file = tmp_path / "bad.yaml"
        bad_file.write_text("risk:\n  max_open_positions: -5\n")
        with pytest.raises(SystemExit):
            load_config(str(bad_file))


class TestPromptLoader:
    """Test prompt template loading."""

    def test_validate_prompts_passes_with_real_files(self):
        from core.prompt_loader import validate_prompts

        config = CapTraderConfig()
        # Should not raise or exit
        validate_prompts(config)

    def test_load_prompt_returns_content(self):
        from core.prompt_loader import load_prompt

        content = load_prompt("claude_decision", "v1")
        assert "Claude Decision Prompt v1" in content
        assert "action" in content

    def test_load_prompt_missing_raises(self):
        from core.prompt_loader import load_prompt

        with pytest.raises(FileNotFoundError):
            load_prompt("nonexistent", "v99")
