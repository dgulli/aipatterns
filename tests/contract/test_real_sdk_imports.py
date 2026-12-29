"""Contract tests against the real installed SDKs (no sys.modules mocks).

Prevents regressions where conftest mocks hide broken imports, removed SDK
attributes, wrong keyword-only parameters, or invalid deploy config schemas.
"""

from __future__ import annotations

import inspect
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import agentplatform
from agentplatform import types as ap_types
from vertexai.agent_engines import AdkApp

from scripts.deploy_agent import _build_deploy_config
from scripts.run_evaluation import create_agent_query_fn

REPO_ROOT = Path(__file__).parents[2]


def test_all_src_and_script_modules_import_cleanly_in_fresh_python():
    """Every core src/ and scripts/ module imports with real installed packages."""
    modules = [
        "src.integrations.common",
        "src.integrations.models",
        "src.integrations.auth",
        "src.integrations.generic_ui.app",
        "src.integrations.headless.handler",
        "src.workflows.core.session",
        "src.workflows.core.tools",
        "src.workflows.graph.agent",
        "src.workflows.sequential.agent",
        "src.workflows.parallel.agent",
        "src.workflows.loop.agent",
        "src.workflows.multi_agent.agent",
        "src.archetypes.foundational.app",
        "src.archetypes.conversational.app",
        "src.archetypes.drafting.app",
        "src.archetypes.research.app",
        "src.archetypes.verification.app",
        "src.evaluation.platform_eval",
        "src.evaluation.runner",
        "src.finops.context_cache",
        "src.agent_registration.register",
        "scripts.deploy_agent",
        "scripts.run_evaluation",
        "scripts.register_agent",
        "scripts.register_mcp_server",
        "scripts.register_binding",
        "scripts.label_agent",
    ]
    code = (
        "import importlib\n"
        "import vertexai\n"
        "from google.auth.credentials import AnonymousCredentials\n"
        "vertexai.init(project='test-project', location='us-central1', "
        "credentials=AnonymousCredentials())\n"
        f"for m in {modules!r}:\n"
        "    importlib.import_module(m)\n"
        "print('ALL_IMPORTS_OK')\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, (
        f"Clean SDK import failed:\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
    assert "ALL_IMPORTS_OK" in result.stdout


def test_real_agentplatform_and_adkapp_signatures():
    """Verify the real SDK methods match how our code calls them."""
    client = agentplatform.Client(project="test-project", location="us-central1")
    get_sig = inspect.signature(client.runtimes.get)
    assert "name" in get_sig.parameters
    assert get_sig.parameters["name"].kind == inspect.Parameter.KEYWORD_ONLY

    get_session_sig = inspect.signature(AdkApp.get_session)
    assert "user_id" in get_session_sig.parameters
    assert "session_id" in get_session_sig.parameters

    stream_sig = inspect.signature(AdkApp.stream_query)
    assert "user_id" in stream_sig.parameters
    assert "session_id" in stream_sig.parameters
    assert "message" in stream_sig.parameters


def test_deploy_config_validates_against_real_agent_runtime_config():
    """PSC, Gateway, and identity-only configs validate against AgentRuntimeConfig."""
    from scripts.deploy_agent import _build_identity_only_config

    psc_config = _build_deploy_config(
        agent_dir=Path("src/archetypes/foundational"),
        display_name="Contract Validation PSC Agent",
        description="Validates real SDK schema with PSC",
        req_file="src/archetypes/foundational/requirements.txt",
        network_attachment="projects/p/regions/us-central1/networkAttachments/na-1",
        dns_domain="agents.internal.",
        dns_target_project="host-proj",
        dns_target_network="main-vpc",
        min_instances=1,
        max_instances=3,
        agent_engine_id="123456",
        enable_telemetry=True,
        cpu="2",
        memory="4Gi",
        container_concurrency=8,
        model_location="global",
        labels={"team": "platform", "environment": "dev"},
    )
    validated_psc = ap_types.AgentRuntimeConfig.model_validate(psc_config)
    assert validated_psc.display_name == "Contract Validation PSC Agent"
    assert validated_psc.identity_type == ap_types.IdentityType.AGENT_IDENTITY
    assert validated_psc.container_concurrency == 8
    assert validated_psc.env_vars["GOOGLE_CLOUD_LOCATION"] == "global"
    assert validated_psc.labels == {"team": "platform", "environment": "dev"}

    gw_config = _build_deploy_config(
        agent_dir=Path("src/archetypes/foundational"),
        display_name="Contract Validation Gateway Agent",
        description="Validates real SDK schema with Agent Gateway",
        req_file="src/archetypes/foundational/requirements.txt",
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=1,
        max_instances=3,
        enable_telemetry=True,
        model_location="global",
        ingress_gateway="projects/p/locations/us-central1/agentGateways/in-gw",
        egress_gateway="projects/p/locations/us-central1/agentGateways/out-gw",
    )
    validated_gw = ap_types.AgentRuntimeConfig.model_validate(gw_config)
    assert validated_gw.agent_gateway_config is not None

    id_only_config = _build_identity_only_config(
        display_name="Identity Bootstrap Agent",
        labels={"team": "platform"},
    )
    validated_id_only = ap_types.AgentRuntimeConfig.model_validate(id_only_config)
    assert validated_id_only.identity_type == ap_types.IdentityType.AGENT_IDENTITY
    assert validated_id_only.source_packages is None
    assert validated_id_only.labels == {"team": "platform"}


def test_run_evaluation_query_fn_uses_keyword_name_and_parses_dict_events():
    """create_agent_query_fn calls runtimes.get(name=...) and parses dict events."""
    mock_client = MagicMock()
    mock_runtime = MagicMock()
    mock_runtime.create_session.return_value = {"id": "sess-eval-1"}
    mock_runtime.stream_query.return_value = iter(
        [
            {"content": {"parts": [{"text": "Answer: "}]}},
            {"content": {"parts": [{"text": "42"}]}},
        ]
    )
    mock_client.runtimes.get.return_value = mock_runtime

    with patch("agentplatform.Client", return_value=mock_client):
        query_fn = create_agent_query_fn("my-proj", "us-central1", "987654")
        result = query_fn("What is the answer?")

    mock_client.runtimes.get.assert_called_once_with(
        name="projects/my-proj/locations/us-central1/reasoningEngines/987654"
    )
    mock_runtime.create_session.assert_called_once_with(user_id="eval-runner")
    mock_runtime.stream_query.assert_called_once_with(
        user_id="eval-runner",
        session_id="sess-eval-1",
        message="What is the answer?",
    )
    assert result == "Answer: 42"
