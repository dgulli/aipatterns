"""Contract tests for scripts/register_binding.py.

Validates the Agent Registry v1 Binding API call shape:
- POST /v1/projects/{project}/locations/{location}/bindings?bindingId=...
- source.identifier, target.identifier, and authProviderBinding.authProvider
No live GCP credentials required.
"""

from unittest.mock import MagicMock, patch

import pytest

from scripts.register_binding import create_binding

PROJECT_ID = "test-project"
LOCATION = "australia-southeast1"
AGENT_URN = (
    "urn:agent:projects-123:projects:123:locations:australia-southeast1"
    ":reasoningEngines:456"
)
MCP_SERVER_URN = "urn:mcp:googleapis.com:test-project:aipatterns-mcp-server"
AUTH_PROVIDER = (
    f"projects/{PROJECT_ID}/locations/{LOCATION}/authProviders/sharepoint-auth"
)
DISPLAY_NAME = "Foundational Agent → Pattern C MCP Server"


@pytest.fixture()
def mock_post():
    response = MagicMock()
    response.status_code = 201
    response.json.return_value = {
        "name": (
            f"projects/{PROJECT_ID}/locations/{LOCATION}/bindings/foundational-to-mcp"
        ),
        "source": {"identifier": AGENT_URN},
        "target": {"identifier": MCP_SERVER_URN},
        "authProviderBinding": {"authProvider": AUTH_PROVIDER},
    }
    with patch("scripts.register_binding.httpx.post", return_value=response) as m:
        yield m


@pytest.fixture()
def mock_token():
    with patch(
        "scripts.register_binding.get_auth_token", return_value="fake-token"
    ) as m:
        yield m


def test_register_binding_posts_to_correct_url_and_v1_schema(mock_post, mock_token):
    create_binding(
        PROJECT_ID,
        LOCATION,
        AGENT_URN,
        MCP_SERVER_URN,
        DISPLAY_NAME,
        auth_provider=AUTH_PROVIDER,
        binding_id="foundational-to-mcp",
        scopes=["https://graph.microsoft.com/Sites.Read.All"],
    )

    mock_post.assert_called_once()
    args, kwargs = mock_post.call_args
    assert args[0] == (
        "https://agentregistry.googleapis.com"
        f"/v1/projects/{PROJECT_ID}/locations/{LOCATION}/bindings"
    )
    assert kwargs["params"] == {"bindingId": "foundational-to-mcp"}
    payload = kwargs["json"]
    assert payload["source"] == {"identifier": AGENT_URN}
    assert payload["target"] == {"identifier": MCP_SERVER_URN}
    assert payload["authProviderBinding"] == {
        "authProvider": AUTH_PROVIDER,
        "scopes": ["https://graph.microsoft.com/Sites.Read.All"],
    }
    assert payload["displayName"] == DISPLAY_NAME
    assert kwargs["headers"]["Authorization"] == "Bearer fake-token"
    assert kwargs["headers"]["Content-Type"] == "application/json"
    assert kwargs["headers"]["X-Goog-User-Project"] == PROJECT_ID


def test_register_binding_derives_binding_id_when_omitted(mock_post, mock_token):
    create_binding(
        PROJECT_ID,
        LOCATION,
        AGENT_URN,
        MCP_SERVER_URN,
        DISPLAY_NAME,
        auth_provider=AUTH_PROVIDER,
    )
    _, kwargs = mock_post.call_args
    assert kwargs["params"] == {"bindingId": "foundational-agent-pattern-c-mcp-server"}


def test_register_binding_handles_409_conflict_gracefully(mock_token):
    conflict_response = MagicMock()
    conflict_response.status_code = 409
    with patch("scripts.register_binding.httpx.post", return_value=conflict_response):
        result = create_binding(
            PROJECT_ID,
            LOCATION,
            AGENT_URN,
            MCP_SERVER_URN,
            DISPLAY_NAME,
            auth_provider=AUTH_PROVIDER,
        )
    assert result == {}


def test_register_binding_raises_on_non_2xx(mock_token):
    error_response = MagicMock()
    error_response.status_code = 403
    error_response.text = "Permission denied"
    with patch("scripts.register_binding.httpx.post", return_value=error_response):
        with pytest.raises(SystemExit):
            create_binding(
                PROJECT_ID,
                LOCATION,
                AGENT_URN,
                MCP_SERVER_URN,
                DISPLAY_NAME,
                auth_provider=AUTH_PROVIDER,
            )
