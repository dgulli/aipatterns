"""Unit tests for scripts/label_agent.py."""

from unittest.mock import MagicMock, patch

import pytest


def _import_label_agent():
    """Import label_agent from scripts/."""
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "label_agent",
        Path(__file__).parents[2] / "scripts" / "label_agent.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestLabelAgent:
    def test_successful_patch_returns_agent_id(self):
        """patch_labels returns the agent ID on HTTP 200."""
        label_agent = _import_label_agent()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.raise_for_status = MagicMock()
        mock_response.json.return_value = {
            "name": "projects/p/locations/r/reasoningEngines/42"
        }

        with patch("httpx.patch", return_value=mock_response) as mock_patch:
            with patch("google.auth.default", return_value=(MagicMock(), "my-project")):
                with patch("google.auth.transport.requests.Request"):
                    result = label_agent.patch_labels(
                        agent_id="42",
                        project="my-project",
                        region="australia-southeast1",
                        labels={"team": "ai-platform", "environment": "dev"},
                    )

        assert result == "42"
        mock_patch.assert_called_once()

    def test_httpx_error_raises_runtime_error(self):
        """HTTP error from httpx raises RuntimeError."""
        import httpx

        label_agent = _import_label_agent()

        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404", request=MagicMock(), response=MagicMock()
        )

        with patch("httpx.patch", return_value=mock_response):
            with patch("google.auth.default", return_value=(MagicMock(), "my-project")):
                with patch("google.auth.transport.requests.Request"):
                    with pytest.raises(RuntimeError, match="Failed to patch"):
                        label_agent.patch_labels(
                            agent_id="42",
                            project="my-project",
                            region="australia-southeast1",
                            labels={"team": "ai-platform"},
                        )

    def test_missing_required_arg_raises_system_exit(self):
        """CLI invoked without --agent-id raises SystemExit."""
        label_agent = _import_label_agent()

        with pytest.raises(SystemExit):
            label_agent.main(["--project", "my-project", "--region", "us-central1"])
