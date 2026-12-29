"""Agent registration logic for Gemini Enterprise Discovery Engine API."""

from __future__ import annotations

import httpx

from src.agent_registration.auth import (
    build_registration_url,
    get_auth_token,
)


def build_registration_payload(
    display_name: str,
    description: str,
    project_id: str,
    reasoning_engine_location: str,
    reasoning_engine_id: str,
    icon_uri: str | None = None,
) -> dict:
    """Build the agent registration request body."""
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

    return payload


def register_agent(
    project_id: str,
    app_id: str,
    display_name: str,
    description: str,
    reasoning_engine_id: str,
    reasoning_engine_location: str = "us-central1",
    endpoint_location: str = "global",
    icon_uri: str | None = None,
) -> dict:
    """Register an agent with Gemini Enterprise.

    Returns the agent resource from the Discovery Engine API.

    Raises
    ------
    RuntimeError
        If the API returns a non-success status code.
    """
    token = get_auth_token()
    url = build_registration_url(project_id, app_id, endpoint_location)
    payload = build_registration_payload(
        display_name=display_name,
        description=description,
        project_id=project_id,
        reasoning_engine_location=reasoning_engine_location,
        reasoning_engine_id=reasoning_engine_id,
        icon_uri=icon_uri,
    )

    response = httpx.post(
        url,
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Goog-User-Project": project_id,
        },
        timeout=30,
    )

    if response.status_code not in (200, 201):
        raise RuntimeError(
            f"Error registering agent: {response.status_code}\n{response.text}"
        )

    result = response.json()
    print(f"Registered agent: {result.get('name', 'unknown')}")
    return result
