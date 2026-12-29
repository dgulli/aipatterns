"""Session management utilities for ADK workflows.

Provides helpers for creating, retrieving, and managing sessions
when interacting with agents deployed to Gemini Enterprise Agent Platform
(Agent Runtime).
"""

import logging
from typing import Literal, TypedDict

import agentplatform
from google.genai import errors as genai_errors

from src.integrations.common import (
    extract_session_id,
    extract_stream_text,
    resolve_agent_resource_name,
)

logger = logging.getLogger(__name__)


def _is_not_found_error(exc: genai_errors.ClientError) -> bool:
    """Return True only when a ClientError indicates a missing session."""
    if getattr(exc, "code", None) == 404:
        return True
    status = str(getattr(exc, "status", "") or "").upper()
    message = str(exc).upper()
    return "NOT_FOUND" in status or "NOT_FOUND" in message or "NOT FOUND" in message


class SessionResult(TypedDict):
    id: str
    user_id: str
    state: Literal["new", "existing", "fallback_new"]


def _session_result(
    session_id: str,
    user_id: str,
    state: Literal["new", "existing", "fallback_new"],
) -> SessionResult:
    return {"id": session_id, "user_id": user_id, "state": state}


def _get_remote_runtime(
    client: agentplatform.Client,
    agent_engine_id: str,
    project: str | None = None,
    location: str | None = None,
):
    """Resolve and fetch a deployed Agent Runtime handle."""
    api_client = getattr(client, "_api_client", None)
    resolved_project = project or getattr(api_client, "project", None)
    resolved_location = location or getattr(api_client, "location", None)
    resource_name = resolve_agent_resource_name(
        agent_engine_id,
        project=resolved_project if isinstance(resolved_project, str) else None,
        region=resolved_location if isinstance(resolved_location, str) else None,
    )
    return client.runtimes.get(name=resource_name)


def get_or_create_session(
    client: agentplatform.Client,
    agent_engine_id: str,
    user_id: str,
    session_id: str | None = None,
) -> SessionResult:
    """Get an existing session or create a new one.

    Args:
        client: Agent Platform client instance.
        agent_engine_id: Reasoning Engine resource ID or full resource name.
        user_id: User identifier for the session.
        session_id: Optional existing session ID to retrieve.

    Returns:
        Session dict with id, user_id, and state.
    """
    remote_agent = _get_remote_runtime(client, agent_engine_id)

    if session_id:
        try:
            session = remote_agent.get_session(
                user_id=user_id,
                session_id=session_id,
            )
            return _session_result(extract_session_id(session), user_id, "existing")
        except genai_errors.ClientError as exc:
            if not _is_not_found_error(exc):
                raise
            logger.warning(
                "Session %s not found, creating new: %s",
                session_id,
                exc,
            )
            session = remote_agent.create_session(user_id=user_id)
            return _session_result(extract_session_id(session), user_id, "fallback_new")
        except (ValueError, RuntimeError) as exc:
            logger.warning(
                "Session %s not found, creating new: %s",
                session_id,
                exc,
            )
            session = remote_agent.create_session(user_id=user_id)
            return _session_result(extract_session_id(session), user_id, "fallback_new")

    session = remote_agent.create_session(user_id=user_id)
    return _session_result(extract_session_id(session), user_id, "new")


def query_agent(
    client: agentplatform.Client,
    agent_engine_id: str,
    session_id: str,
    user_id: str,
    message: str,
) -> str:
    """Send a message to an agent and return the response.

    Args:
        client: Agent Platform client instance.
        agent_engine_id: Reasoning Engine resource ID or full resource name.
        session_id: Session ID for context continuity.
        user_id: User identifier.
        message: User message to send.

    Returns:
        Agent response text.
    """
    remote_agent = _get_remote_runtime(client, agent_engine_id)

    response = remote_agent.stream_query(
        user_id=user_id,
        session_id=session_id,
        message=message,
    )

    return extract_stream_text(response)
