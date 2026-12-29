"""Contract test: Agent Registry MCP server registration API.

Validates that register_mcp_server.py produces correctly structured
payloads and URLs for the Agent Registry v1 REST API.
Does NOT call the live API.
"""

import json

import pytest

from scripts.register_mcp_server import (
    build_registration_payload,
    build_registration_url,
)


class TestRegistrationPayload:
    """Validate registration payload structure per contracts/agent_registry_api.md."""

    def test_mcp_server_spec_type_is_no_spec(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="A test MCP server",
            mcp_server_url="https://mcp.example.run.app",
        )
        assert "mcpServerSpec" in payload
        assert payload["mcpServerSpec"]["type"] == "NO_SPEC"

    def test_interfaces_present_and_non_empty(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="A test MCP server",
            mcp_server_url="https://mcp.example.run.app",
        )
        assert "interfaces" in payload
        assert len(payload["interfaces"]) == 1

    def test_protocol_binding_defaults_to_jsonrpc(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="A test MCP server",
            mcp_server_url="https://mcp.example.run.app",
        )
        assert payload["interfaces"][0]["protocolBinding"] == "JSONRPC"

    def test_interface_url_matches_provided_url(self):
        url = "https://mcp-sharepoint-xxxxx-xx.a.run.app"
        payload = build_registration_payload(
            display_name="Test MCP",
            description="desc",
            mcp_server_url=url,
        )
        assert payload["interfaces"][0]["url"] == url

    def test_display_name_present(self):
        payload = build_registration_payload(
            display_name="AIPatterns MCP Server",
            description="desc",
            mcp_server_url="https://mcp.example.run.app",
        )
        assert payload["displayName"] == "AIPatterns MCP Server"

    def test_display_name_max_63_chars_raises(self):
        long_name = "A" * 64
        with pytest.raises(ValueError, match="63"):
            build_registration_payload(
                display_name=long_name,
                description="desc",
                mcp_server_url="https://mcp.example.run.app",
            )

    def test_description_present(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="Pattern C external MCP server",
            mcp_server_url="https://mcp.example.run.app",
        )
        assert payload["description"] == "Pattern C external MCP server"

    def test_payload_is_json_serializable(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="desc",
            mcp_server_url="https://mcp.example.run.app",
        )
        serialized = json.dumps(payload)
        assert isinstance(serialized, str)
        roundtrip = json.loads(serialized)
        assert roundtrip == payload

    def test_required_top_level_keys(self):
        payload = build_registration_payload(
            display_name="Test MCP",
            description="desc",
            mcp_server_url="https://mcp.example.run.app",
        )
        for key in ("displayName", "description", "interfaces", "mcpServerSpec"):
            assert key in payload, f"Missing key: {key}"


class TestRegisterMcpServerIdempotency:
    """Validate 409 handling — repeated deploys must not fail."""

    def test_409_returns_empty_dict(self, monkeypatch):
        import httpx

        from scripts.register_mcp_server import register_mcp_server

        mock_response = httpx.Response(409, text="already exists")
        monkeypatch.setattr(
            "scripts.register_mcp_server.get_auth_token", lambda: "fake-token"
        )
        captured = {}

        def _fake_post(*a, **kw):
            captured["params"] = kw.get("params")
            return mock_response

        monkeypatch.setattr("httpx.post", _fake_post)

        result = register_mcp_server(
            project_id="my-project",
            mcp_server_url="https://mcp.example.run.app",
            display_name="Test MCP",
            description="desc",
        )
        assert result == {}
        assert captured["params"] == {"serviceId": "test-mcp"}


class TestRegistrationUrl:
    """Validate URL construction per contracts/agent_registry_api.md."""

    def test_url_contains_agentregistry_host(self):
        url = build_registration_url(project_id="my-project", location="global")
        assert "agentregistry.googleapis.com" in url

    def test_url_uses_v1(self):
        url = build_registration_url(project_id="my-project", location="global")
        assert "/v1/" in url

    def test_url_contains_project_id(self):
        url = build_registration_url(project_id="my-gcp-project", location="global")
        assert "my-gcp-project" in url

    def test_url_contains_location(self):
        url = build_registration_url(
            project_id="my-project", location="australia-southeast1"
        )
        assert "australia-southeast1" in url

    def test_url_ends_with_services(self):
        url = build_registration_url(project_id="my-project", location="global")
        assert url.endswith("/services")

    def test_url_default_location_is_global(self):
        url = build_registration_url(project_id="my-project")
        assert "/locations/global/" in url

    def test_url_format_exact(self):
        url = build_registration_url(project_id="proj-123", location="europe-west2")
        assert url == (
            "https://agentregistry.googleapis.com"
            "/v1/projects/proj-123/locations/europe-west2/services"
        )
