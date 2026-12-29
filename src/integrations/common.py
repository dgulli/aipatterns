"""Shared helpers for Vertex AI Agent Engine integrations.

Centralises environment variable reads and the client /
resource-name helpers that both generic_ui and headless use.

Environment variables are read lazily (inside functions) to
avoid import-time side effects and make the module easier to
test and import without a fully configured environment.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from typing import Any

import agentplatform


def _get_project_id() -> str:
    """Read PROJECT_ID from the environment at call time."""
    return os.environ.get("PROJECT_ID", "")


def _get_region() -> str:
    """Read REGION from the environment at call time."""
    return os.environ.get("REGION", "us-central1")


def _get_agent_engine_id() -> str:
    """Read AGENT_ENGINE_ID from the environment at call time."""
    return os.environ.get("AGENT_ENGINE_ID", "")


def get_client() -> agentplatform.Client:
    """Return a Gemini Enterprise Agent Platform client."""
    return agentplatform.Client(
        project=_get_project_id(),
        location=_get_region(),
    )


def resolve_agent_resource_name(
    agent_engine_id: str,
    project: str | None = None,
    region: str | None = None,
) -> str:
    """Normalize a bare ID or full path into a Reasoning Engine resource name."""
    if agent_engine_id.startswith("projects/"):
        return agent_engine_id
    resolved_project = project if project is not None else _get_project_id()
    resolved_region = region if region is not None else _get_region()
    return (
        f"projects/{resolved_project}/locations/{resolved_region}"
        f"/reasoningEngines/{agent_engine_id}"
    )


def agent_resource_name() -> str:
    """Build the fully-qualified Agent Runtime resource name."""
    return resolve_agent_resource_name(
        _get_agent_engine_id(),
        project=_get_project_id(),
        region=_get_region(),
    )


def get_agent(client: agentplatform.Client | None = None) -> Any:
    """Get the remote Agent Runtime instance.

    Lazily creates the ``agentplatform.Client`` and retrieves the
    deployed runtime via ``client.runtimes.get(name=...)``.
    """
    if client is None:
        client = get_client()
    resource = agent_resource_name()
    return client.runtimes.get(name=resource)


def extract_session_id(session: Any) -> str:
    """Extract the session ID from an AdkApp dict or object response."""
    if isinstance(session, dict):
        value = session.get("id") or session.get("name") or ""
        return str(value)
    value = getattr(session, "id", None) or getattr(session, "name", None) or ""
    return str(value)


def extract_stream_text(events: Iterable[Any]) -> str:
    """Extract concatenated text from AdkApp ``stream_query`` events.

    ``AdkApp.stream_query`` yields dicts shaped like
    ``{"content": {"parts": [{"text": "..."}]}}``. Also supports event
    objects exposing ``.text`` for compatibility with custom wrappers.
    """
    parts: list[str] = []
    for event in events:
        if isinstance(event, dict):
            content = event.get("content")
            if isinstance(content, dict):
                for part in content.get("parts") or []:
                    if isinstance(part, dict) and isinstance(part.get("text"), str):
                        parts.append(part["text"])
            elif isinstance(event.get("text"), str):
                parts.append(event["text"])
        elif hasattr(event, "text") and isinstance(event.text, str):
            parts.append(event.text)
    return "".join(parts)


def extract_session_artifacts(session: Any) -> list[dict[str, Any]]:
    """Extract normalized artifact dicts from a session payload."""
    if isinstance(session, dict):
        state = session.get("state")
        if isinstance(state, dict):
            raw_artifacts = state.get("artifacts")
            if isinstance(raw_artifacts, list):
                return [
                    {"name": str(a.get("name", "")), "content": a.get("content")}
                    for a in raw_artifacts
                    if isinstance(a, dict)
                ]
        return []
    artifacts_attr = getattr(session, "artifacts", None)
    if artifacts_attr is not None and hasattr(artifacts_attr, "list"):
        return [
            {"name": getattr(a, "name", ""), "content": getattr(a, "content", None)}
            for a in artifacts_attr.list()
        ]
    return []
