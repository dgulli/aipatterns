"""Tests for scripts.deploy_agent."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from agentplatform import types

from scripts.deploy_agent import (
    _build_deploy_config,
    _build_identity_only_config,
    _parse_labels,
    create_identity_only_runtime,
    deploy_agent,
    export_requirements,
)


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

    def test_rejects_mutually_exclusive_psc_and_agent_gateway(self, tmp_path: Path):
        agent_dir = tmp_path / "my_agent"
        with pytest.raises(ValueError, match="mutually exclusive"):
            _build_deploy_config(
                agent_dir=agent_dir,
                display_name="Test",
                description="desc",
                req_file=str(tmp_path / "requirements.txt"),
                network_attachment="projects/p/regions/us-central1/networkAttachments/na",
                dns_domain=None,
                dns_target_project=None,
                dns_target_network=None,
                min_instances=1,
                max_instances=3,
                ingress_gateway="projects/p/locations/us-central1/agentGateways/in-gw",
            )

    def test_labels_included_when_provided(self, tmp_path: Path):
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
            labels={"team": "platform", "environment": "dev"},
        )
        assert config["labels"] == {"team": "platform", "environment": "dev"}


class TestParseLabels:
    def test_parses_valid_labels(self):
        assert _parse_labels(["team=platform", "cost-center=cc-001"]) == {
            "team": "platform",
            "cost-center": "cc-001",
        }

    def test_rejects_missing_equals(self):
        with pytest.raises(ValueError, match="key=value"):
            _parse_labels(["invalid-label"])

    def test_rejects_empty_key_or_value(self):
        with pytest.raises(ValueError, match="non-empty"):
            _parse_labels(["team="])


class TestIdentityOnlyAndUpdateFlow:
    def test_identity_only_config_has_no_source_packages(self):
        cfg = _build_identity_only_config(
            display_name="Bootstrap Agent",
            labels={"team": "platform"},
        )
        assert cfg["display_name"] == "Bootstrap Agent"
        assert cfg["identity_type"] == types.IdentityType.AGENT_IDENTITY
        assert cfg["labels"] == {"team": "platform"}
        assert "source_packages" not in cfg
        assert "entrypoint_module" not in cfg

    def test_create_identity_only_runtime_returns_name_and_spiffe(self):
        mock_client = MagicMock()
        mock_runtime = MagicMock()
        mock_runtime.api_resource.name = (
            "projects/123/locations/us-central1/reasoningEngines/999"
        )
        mock_runtime.api_resource.spec.effective_identity = (
            "principal://agents.global.org-1.system.id.goog/resources/aiplatform/"
            "projects/123/locations/us-central1/reasoningEngines/999"
        )
        mock_client.runtimes.create.return_value = mock_runtime

        with patch("agentplatform.Client", return_value=mock_client):
            name, spiffe = create_identity_only_runtime(
                project_id="my-proj",
                region="us-central1",
                display_name="Bootstrap Agent",
                labels={"team": "platform"},
            )

        assert name == "projects/123/locations/us-central1/reasoningEngines/999"
        assert spiffe.startswith("principal://agents.global.org-1.system.id.goog/")
        mock_client.runtimes.create.assert_called_once()
        cfg = mock_client.runtimes.create.call_args.kwargs["config"]
        assert cfg["identity_type"] == types.IdentityType.AGENT_IDENTITY
        assert "source_packages" not in cfg

    def test_deploy_agent_updates_existing_runtime_in_place(self, tmp_path: Path):
        agent_dir = tmp_path / "my_agent"
        agent_dir.mkdir()
        req_file = agent_dir / "requirements.txt"
        req_file.write_text("google-adk==2.17.1\n")

        mock_client = MagicMock()
        mock_runtime = MagicMock()
        mock_runtime.api_resource.name = (
            "projects/my-proj/locations/us-central1/reasoningEngines/999"
        )
        mock_client.runtimes.update.return_value = mock_runtime

        with (
            patch("agentplatform.Client", return_value=mock_client),
            patch("scripts.deploy_agent.export_requirements", return_value=req_file),
        ):
            result = deploy_agent(
                agent_dir=str(agent_dir),
                project_id="my-proj",
                region="us-central1",
                display_name="Foundational Agent",
                update_resource_name="999",
            )

        assert result == "projects/my-proj/locations/us-central1/reasoningEngines/999"
        mock_client.runtimes.create.assert_not_called()
        mock_client.runtimes.update.assert_called_once()
        kwargs = mock_client.runtimes.update.call_args.kwargs
        assert (
            kwargs["name"]
            == "projects/my-proj/locations/us-central1/reasoningEngines/999"
        )
        assert kwargs["config"]["identity_type"] == types.IdentityType.AGENT_IDENTITY
