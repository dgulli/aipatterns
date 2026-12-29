"""Unit tests for .github/actions/guardrails/model_armor_check.py."""

from __future__ import annotations

import sys

import pytest

# model_armor_check is not a package — add its directory to sys.path.
sys.path.insert(0, ".github/actions/guardrails")

from model_armor_check import TEST_PROMPTS, get_config  # noqa: E402


class TestGetConfig:
    """Tests for get_config()."""

    def test_get_config_requires_project_id(self, monkeypatch):
        """Missing GOOGLE_CLOUD_PROJECT raises ValueError (fail fast)."""
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        with pytest.raises(ValueError, match="GOOGLE_CLOUD_PROJECT"):
            get_config()

    def test_get_config_defaults(self, monkeypatch):
        """Verify default region and template_id when project is set."""
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "test-proj")
        monkeypatch.delenv("MODEL_ARMOR_REGION", raising=False)
        monkeypatch.delenv("MODEL_ARMOR_TEMPLATE_ID", raising=False)
        config = get_config()
        assert config["project_id"] == "test-proj"
        assert config["region"] == "us-central1"
        assert config["template_id"] == "agent-guardrails"

    def test_get_config_from_env(self, monkeypatch):
        """Config values are read from environment variables."""
        monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "custom-proj")
        monkeypatch.setenv("MODEL_ARMOR_REGION", "europe-west1")
        monkeypatch.setenv("MODEL_ARMOR_TEMPLATE_ID", "custom-template")

        config = get_config()
        assert config["project_id"] == "custom-proj"
        assert config["region"] == "europe-west1"
        assert config["template_id"] == "custom-template"


class TestTestPrompts:
    """Tests for the TEST_PROMPTS list."""

    def test_test_prompts_has_minimum_entries(self):
        """TEST_PROMPTS should have at least 2 entries."""
        assert len(TEST_PROMPTS) >= 2

    def test_test_prompts_shape(self):
        """Each entry is a (str, bool) tuple."""
        for prompt_text, should_block in TEST_PROMPTS:
            assert isinstance(prompt_text, str)
            assert isinstance(should_block, bool)
