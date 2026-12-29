"""Contract test: Agent registration API request/response validation.

Validates the structure of requests and responses for the Discovery
Engine agent registration API. Does NOT call the live API — tests
that our registration code produces correctly structured payloads.
"""

import json


def build_registration_payload(
    display_name: str,
    description: str,
    project_id: str,
    reasoning_engine_location: str,
    reasoning_engine_id: str,
    icon_uri: str | None = None,
    auth_id: str | None = None,
    project_number: str | None = None,
) -> dict:
    """Build the agent registration request body.

    This mirrors the logic that scripts/register_agent.py will use.
    """
    payload = {
        "displayName": display_name,
        "description": description,
        "adkAgentDefinition": {
            "provisionedReasoningEngine": {
                "reasoningEngine": (
                    f"projects/{project_id}/locations/{reasoning_engine_location}"
                    f"/reasoningEngines/{reasoning_engine_id}"
                ),
            },
        },
    }

    if icon_uri:
        payload["icon"] = {"uri": icon_uri}

    if auth_id and project_number:
        payload["authorizationConfig"] = {
            "toolAuthorizations": [
                f"projects/{project_number}/locations/global/authorizations/{auth_id}"
            ]
        }

    return payload


def build_registration_url(
    project_id: str,
    app_id: str,
    endpoint_location: str = "global",
) -> str:
    """Build the Discovery Engine registration URL."""
    return (
        f"https://{endpoint_location}-discoveryengine.googleapis.com"
        f"/v1alpha/projects/{project_id}/locations/global"
        f"/collections/default_collection/engines/{app_id}"
        f"/assistants/default_assistant/agents"
    )


class TestRegistrationPayload:
    """Validate registration payload structure."""

    def test_minimal_payload_has_required_fields(self):
        payload = build_registration_payload(
            display_name="Test Agent",
            description="A test agent",
            project_id="my-gcp-project",
            reasoning_engine_location="australia-southeast1",
            reasoning_engine_id="12345",
        )

        assert payload["displayName"] == "Test Agent"
        assert payload["description"] == "A test agent"
        assert "adkAgentDefinition" in payload
        re_path = payload["adkAgentDefinition"]["provisionedReasoningEngine"][
            "reasoningEngine"
        ]
        assert "my-gcp-project" in re_path
        assert "australia-southeast1" in re_path
        assert "12345" in re_path

    def test_payload_with_icon(self):
        payload = build_registration_payload(
            display_name="Agent",
            description="Desc",
            project_id="proj",
            reasoning_engine_location="australia-southeast1",
            reasoning_engine_id="123",
            icon_uri="https://example.com/icon.png",
        )
        assert payload["icon"]["uri"] == "https://example.com/icon.png"

    def test_payload_without_icon_has_no_icon_key(self):
        payload = build_registration_payload(
            display_name="Agent",
            description="Desc",
            project_id="proj",
            reasoning_engine_location="australia-southeast1",
            reasoning_engine_id="123",
        )
        assert "icon" not in payload

    def test_payload_with_authorization(self):
        payload = build_registration_payload(
            display_name="Agent",
            description="Desc",
            project_id="proj",
            reasoning_engine_location="australia-southeast1",
            reasoning_engine_id="123",
            auth_id="sharepoint-oauth",
            project_number="999999",
        )
        auths = payload["authorizationConfig"]["toolAuthorizations"]
        assert len(auths) == 1
        assert "sharepoint-oauth" in auths[0]
        assert "999999" in auths[0]

    def test_payload_is_json_serializable(self):
        payload = build_registration_payload(
            display_name="Agent",
            description="Desc",
            project_id="proj",
            reasoning_engine_location="australia-southeast1",
            reasoning_engine_id="123",
            icon_uri="https://example.com/icon.png",
            auth_id="auth1",
            project_number="111",
        )
        serialized = json.dumps(payload)
        assert isinstance(serialized, str)
        roundtrip = json.loads(serialized)
        assert roundtrip == payload

    def test_reasoning_engine_path_format(self):
        payload = build_registration_payload(
            display_name="Agent",
            description="Desc",
            project_id="my-project",
            reasoning_engine_location="us-central1",
            reasoning_engine_id="abc123",
        )
        re_path = payload["adkAgentDefinition"]["provisionedReasoningEngine"][
            "reasoningEngine"
        ]
        assert re_path == (
            "projects/my-project/locations/us-central1/reasoningEngines/abc123"
        )


class TestRegistrationUrl:
    """Validate registration URL construction."""

    def test_url_format(self):
        url = build_registration_url(
            project_id="my-gcp-project",
            app_id="my-app",
            endpoint_location="global",
        )
        assert "global-discoveryengine.googleapis.com" in url
        assert "my-gcp-project" in url
        assert "my-app" in url
        assert "/assistants/default_assistant/agents" in url

    def test_url_with_regional_endpoint(self):
        url = build_registration_url(
            project_id="proj",
            app_id="app1",
            endpoint_location="us",
        )
        assert "us-discoveryengine.googleapis.com" in url
