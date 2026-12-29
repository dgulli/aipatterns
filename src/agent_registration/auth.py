"""Shared authentication helpers for agent registration.

Centralises the OAuth token acquisition and Discovery Engine
URL construction used by both register and deregister scripts.
"""

from __future__ import annotations

from google.auth import default
from google.auth.transport.requests import Request


def get_auth_token() -> str:
    """Get a Bearer token via application default credentials."""
    credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    credentials.refresh(Request())
    return credentials.token


def build_registration_url(
    project_id: str,
    app_id: str,
    endpoint_location: str = "global",
) -> str:
    """Build the Discovery Engine agent registration URL."""
    return (
        f"https://{endpoint_location}"
        f"-discoveryengine.googleapis.com"
        f"/v1alpha/projects/{project_id}/locations/global"
        f"/collections/default_collection"
        f"/engines/{app_id}"
        f"/assistants/default_assistant/agents"
    )
