"""Deregister an agent from Gemini Enterprise.

Removes an agent from a Gemini Enterprise app via the Discovery Engine API.
"""

import logging

import httpx

from src.agent_registration.auth import (
    build_registration_url,
    get_auth_token,
)

logger = logging.getLogger(__name__)


def deregister_agent(
    project_id: str,
    app_id: str,
    agent_id: str,
    endpoint_location: str = "global",
) -> bool:
    """Remove an agent from Gemini Enterprise.

    Args:
        project_id: GCP project ID.
        app_id: Gemini Enterprise app ID.
        agent_id: Agent ID to deregister.
        endpoint_location: Discovery Engine endpoint (global, us, eu).

    Returns:
        True if successfully deregistered.
    """
    token = get_auth_token()
    base_url = build_registration_url(
        project_id,
        app_id,
        endpoint_location,
    )
    url = f"{base_url}/{agent_id}"

    response = httpx.delete(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "X-Goog-User-Project": project_id,
        },
        timeout=30,
    )

    if response.status_code in (200, 204):
        logger.info("Deregistered agent %s", agent_id)
        return True

    logger.warning(
        "Error deregistering agent: %s\n%s",
        response.status_code,
        response.text,
    )
    return False
