"""Tests for scripts.deploy_agent."""

from pathlib import Path
from unittest.mock import patch

import pytest
from vertexai import types

from scripts.deploy_agent import _build_deploy_config, export_requirements


class TestExportRequirements:
    """Tests for export_requirements."""

    def test_creates_requirements_file_on_success(self, tmp_path: Path):
        fake_output = "google-cloud-aiplatform==1.0\nfastapi==0.1\n"
        mock_result = type(
            "Result",
            (),
            {
                "returncode": 0,
                "stdout": fake_output,
                "stderr": "",
            },
        )()

        with patch(
            "scripts.deploy_agent.subprocess.run",
            return_value=mock_result,
        ):
            req_file = export_requirements(tmp_path)

        assert req_file.exists()
        content = req_file.read_text()
        assert "google-cloud-aiplatform" in content
        assert "fastapi" in content

    def test_raises_system_exit_on_failure(self, tmp_path: Path):
        mock_result = type(
            "Result",
            (),
            {
                "returncode": 1,
                "stdout": "",
                "stderr": "uv not found",
            },
        )()

        with (
            patch(
                "scripts.deploy_agent.subprocess.run",
                return_value=mock_result,
            ),
            pytest.raises(SystemExit, match="uv export failed"),
        ):
            export_requirements(tmp_path)


class TestBuildDeployConfig:
    """Tests for _build_deploy_config."""

    def test_identity_type_is_agent_identity(self, tmp_path: Path):
        agent_dir = tmp_path / "my_agent"
        config = _build_deploy_config(
            agent_dir=agent_dir,
            display_name="Test",
            description="desc",
            req_file=str(tmp_path / "requirements.txt"),
            network_attachment=None,
            dns_domain=None,
            dns_target_project=None,
            dns_target_network=None,
            min_instances=1,
            max_instances=3,
        )
        assert config["identity_type"] == types.IdentityType.AGENT_IDENTITY
        assert "service_account" not in config

    def test_enable_telemetry_adds_env_vars(self, tmp_path: Path):
        agent_dir = tmp_path / "my_agent"
        config = _build_deploy_config(
            agent_dir=agent_dir,
            display_name="Test",
            description="desc",
            req_file=str(tmp_path / "requirements.txt"),
            network_attachment=None,
            dns_domain=None,
            dns_target_project=None,
            dns_target_network=None,
            min_instances=1,
            max_instances=3,
            enable_telemetry=True,
        )
        env_vars = config.get("env_vars", {})
        assert env_vars.get("GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY") == "true"
        expected_semconv = "gen_ai_latest_experimental"
        assert env_vars.get("OTEL_SEMCONV_STABILITY_OPT_IN") == expected_semconv
        assert (
            env_vars.get("OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT")
            == "EVENT_ONLY"
        )

    def test_disable_telemetry_no_env_vars(self, tmp_path: Path):
        agent_dir = tmp_path / "my_agent"
        config = _build_deploy_config(
            agent_dir=agent_dir,
            display_name="Test",
            description="desc",
            req_file=str(tmp_path / "requirements.txt"),
            network_attachment=None,
            dns_domain=None,
            dns_target_project=None,
            dns_target_network=None,
            min_instances=1,
            max_instances=3,
            enable_telemetry=False,
        )
        env_vars = config.get("env_vars", {})
        assert "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY" not in env_vars
        assert "OTEL_SEMCONV_STABILITY_OPT_IN" not in env_vars
        assert "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT" not in env_vars
