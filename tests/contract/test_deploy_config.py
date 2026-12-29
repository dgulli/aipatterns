"""Contract test: deploy config shape for Agent Identity, scaling, and gateway.

Validates that _build_deploy_config() produces the correct AgentEngineConfig
dict shape accepted by vertexai.Client.agent_engines.create():
- identity_type is always present and equals AGENT_IDENTITY
- service_account is never present
- env_vars (not env_variables) carries AGENT_ENGINE_ID, GOOGLE_CLOUD_LOCATION,
  and OTel variables
- psc_interface_config is conditional on network_attachment
- agent_gateway_config wires ingress/egress gateways when provided

Does NOT call the live Vertex AI API.
"""

from pathlib import Path

from vertexai import types

from scripts.deploy_agent import _build_deploy_config

_AGENT_DIR = Path("/tmp/fake_agent/my_agent")
_DISPLAY_NAME = "Test Agent"
_DESCRIPTION = "A test agent description"
_REQ_FILE = "/tmp/fake_agent/my_agent/requirements.txt"
_MIN = 1
_MAX = 3


def _base_config() -> dict:
    return _build_deploy_config(
        agent_dir=_AGENT_DIR,
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file=_REQ_FILE,
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=_MIN,
        max_instances=_MAX,
    )


def test_identity_type_present():
    config = _base_config()
    assert "identity_type" in config
    assert config["identity_type"] == types.IdentityType.AGENT_IDENTITY


def test_service_account_absent():
    config = _base_config()
    assert "service_account" not in config


def test_required_keys_present():
    config = _base_config()
    assert config["display_name"] == _DISPLAY_NAME
    assert config["description"] == _DESCRIPTION
    assert str(_AGENT_DIR) in config["source_packages"]
    assert config["entrypoint_module"] == f"{_AGENT_DIR.name}.agent"
    assert config["entrypoint_object"] == "root_agent"
    assert config["requirements_file"] == _REQ_FILE
    assert config["agent_framework"] == "google-adk"
    assert config["min_instances"] == _MIN
    assert config["max_instances"] == _MAX
    assert isinstance(config["class_methods"], list)
    assert any(m["name"] == "async_stream_query" for m in config["class_methods"])


def test_src_archetype_bundles_src_and_uses_adk_app():
    config = _build_deploy_config(
        agent_dir=Path("src/archetypes/foundational"),
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file="src/archetypes/foundational/requirements.txt",
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=_MIN,
        max_instances=_MAX,
    )
    assert config["source_packages"] == ["src"]
    assert config["entrypoint_module"] == "src.archetypes.foundational.app"
    assert config["entrypoint_object"] == "app"


def test_psc_config_absent_without_network_attachment():
    config = _base_config()
    assert "psc_interface_config" not in config


def test_psc_config_present_with_network_attachment():
    na = "projects/my-project/regions/australia-southeast1/networkAttachments/my-na"
    config = _build_deploy_config(
        agent_dir=_AGENT_DIR,
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file=_REQ_FILE,
        network_attachment=na,
        dns_domain="agents.internal.",
        dns_target_project="my-host-project",
        dns_target_network="my-vpc",
        min_instances=_MIN,
        max_instances=_MAX,
    )
    assert "psc_interface_config" in config
    assert config["psc_interface_config"]["network_attachment"] == na
    dns_configs = config["psc_interface_config"]["dns_peering_configs"]
    assert len(dns_configs) == 1
    assert dns_configs[0]["domain"] == "agents.internal."
    assert dns_configs[0]["target_project"] == "my-host-project"
    assert dns_configs[0]["target_network"] == "my-vpc"


def test_env_vars_set_when_agent_engine_id_and_model_location_provided():
    config = _build_deploy_config(
        agent_dir=_AGENT_DIR,
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file=_REQ_FILE,
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=_MIN,
        max_instances=_MAX,
        agent_engine_id="1234567890",
        model_location="global",
    )
    assert config["env_vars"] == {
        "GOOGLE_CLOUD_LOCATION": "global",
        "AGENT_ENGINE_ID": "1234567890",
    }


def test_env_vars_absent_when_not_provided():
    config = _base_config()
    assert "env_vars" not in config


def test_resource_limits_and_concurrency_when_provided():
    config = _build_deploy_config(
        agent_dir=_AGENT_DIR,
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file=_REQ_FILE,
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=_MIN,
        max_instances=_MAX,
        cpu="4",
        memory="8Gi",
        container_concurrency=9,
    )
    assert config["resource_limits"] == {"cpu": "4", "memory": "8Gi"}
    assert config["container_concurrency"] == 9


def test_agent_gateway_config_when_provided():
    ingress = "projects/p/locations/australia-southeast2/agentGateways/in-gw"
    egress = "projects/p/locations/australia-southeast2/agentGateways/out-gw"
    config = _build_deploy_config(
        agent_dir=_AGENT_DIR,
        display_name=_DISPLAY_NAME,
        description=_DESCRIPTION,
        req_file=_REQ_FILE,
        network_attachment=None,
        dns_domain=None,
        dns_target_project=None,
        dns_target_network=None,
        min_instances=_MIN,
        max_instances=_MAX,
        ingress_gateway=ingress,
        egress_gateway=egress,
    )
    assert config["agent_gateway_config"] == {
        "client_to_agent_config": {"agent_gateway": ingress},
        "agent_to_anywhere_config": {"agent_gateway": egress},
    }


def test_psc_and_agent_gateway_mutually_exclusive():
    import pytest

    with pytest.raises(ValueError, match="mutually exclusive"):
        _build_deploy_config(
            agent_dir=_AGENT_DIR,
            display_name=_DISPLAY_NAME,
            description=_DESCRIPTION,
            req_file=_REQ_FILE,
            network_attachment="projects/p/regions/us-central1/networkAttachments/na",
            dns_domain=None,
            dns_target_project=None,
            dns_target_network=None,
            min_instances=_MIN,
            max_instances=_MAX,
            egress_gateway="projects/p/locations/us-central1/agentGateways/out-gw",
        )
