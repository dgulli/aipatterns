"""Shared configuration and instrumentation helpers for AGY SDK replicas."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass, field
from typing import Any

DEFAULT_MODEL = "gemini-3.8-flash"


@dataclass
class RunMetrics:
    """Measured execution telemetry for a single agent turn."""

    response_text: str
    cold_start_ms: float = 0.0
    turn_latency_ms: float = 0.0
    prompt_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    thoughts_tokens: int = 0
    total_tokens: int = 0
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    stop_reason: str = "UNSPECIFIED"
    route_label: str | None = None


def build_auth_kwargs(
    *,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> dict[str, Any]:
    """Build auth kwargs for LocalAgentConfig (Vertex ADC or GEMINI_API_KEY)."""
    resolved_project = project or os.getenv("GOOGLE_CLOUD_PROJECT")
    resolved_vertex = use_vertex if use_vertex is not None else bool(resolved_project)
    if resolved_vertex:
        kwargs: dict[str, Any] = {"vertex": True, "location": location}
        if resolved_project:
            kwargs["project"] = resolved_project
        return kwargs

    key = api_key or os.getenv("GEMINI_API_KEY")
    return {"api_key": key} if key else {}


def resolve_vertex_model_target(
    *,
    model: str = DEFAULT_MODEL,
    project: str,
    location: str = "global",
) -> Any:
    """Build a VertexEndpoint ModelTarget using Python google-auth ADC.

    On Google Workspace domains enforcing Reauth (RAPT), Go's
    ``golang.org/x/oauth2/google`` inside AGY's ``localharness`` cannot refresh
    ``authorized_user`` ADC files containing a ``rapt_token`` and fails with
    ``invalid_rapt``. Refreshing the short-lived bearer token via Python's
    ``google-auth`` and passing it through ``VertexEndpoint.http_headers``
    works reliably on both RAPT and standard GCP environments.
    """
    import google.auth
    import google.auth.transport.requests
    from google.antigravity import ModelTarget, VertexEndpoint

    creds, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    creds.refresh(google.auth.transport.requests.Request())
    token = creds.token
    if not token:
        return model

    base_url = (
        "https://aiplatform.googleapis.com"
        if location == "global"
        else f"https://{location}-aiplatform.googleapis.com"
    )
    return ModelTarget(
        name=model,
        endpoint=VertexEndpoint(
            project=project,
            location=location,
            base_url=base_url,
            http_headers={"Authorization": f"Bearer {token}"},
        ),
    )


def all_builtin_coding_tools() -> list[Any]:
    """Return built-in AGY coding/web tools disabled for pure domain agents."""
    from google.antigravity import types

    return [
        types.BuiltinTools.LIST_DIR,
        types.BuiltinTools.SEARCH_DIR,
        types.BuiltinTools.FIND_FILE,
        types.BuiltinTools.VIEW_FILE,
        types.BuiltinTools.CREATE_FILE,
        types.BuiltinTools.EDIT_FILE,
        types.BuiltinTools.RUN_COMMAND,
        types.BuiltinTools.ASK_QUESTION,
        types.BuiltinTools.GENERATE_IMAGE,
        types.BuiltinTools.SEARCH_WEB,
        types.BuiltinTools.READ_URL_CONTENT,
    ]


async def run_agy_turn(config: Any, prompt: str) -> RunMetrics:
    """Execute one prompt through an AGY Agent and collect full telemetry."""
    from google.antigravity import Agent

    recorded_tools: list[dict[str, Any]] = []
    t_start = time.perf_counter()
    async with Agent(config=config) as agent:
        cold_start_ms = (time.perf_counter() - t_start) * 1000.0

        t_turn = time.perf_counter()
        response = await agent.chat(prompt)
        text = await response.text()
        turn_latency_ms = (time.perf_counter() - t_turn) * 1000.0

        # Collect tool calls recorded on the response if available
        tool_calls_iter = getattr(response, "tool_calls", None)
        if tool_calls_iter is not None and not callable(tool_calls_iter):
            try:
                async for call in tool_calls_iter:
                    recorded_tools.append(
                        {
                            "name": getattr(call, "name", str(call)),
                            "args": getattr(call, "args", {}),
                        }
                    )
            except Exception:
                pass

        usage = getattr(agent.conversation, "total_usage", None)
        prompt_tokens = int(getattr(usage, "prompt_token_count", 0) or 0)
        cached_tokens = int(getattr(usage, "cached_content_token_count", 0) or 0)
        output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0)
        thoughts_tokens = int(getattr(usage, "thoughts_token_count", 0) or 0)
        total_tokens = int(getattr(usage, "total_token_count", 0) or 0)
        stop_reason = str(
            getattr(response, "stop_reason", "UNSPECIFIED") or "UNSPECIFIED"
        )

    return RunMetrics(
        response_text=text,
        cold_start_ms=cold_start_ms,
        turn_latency_ms=turn_latency_ms,
        prompt_tokens=prompt_tokens,
        cached_tokens=cached_tokens,
        output_tokens=output_tokens,
        thoughts_tokens=thoughts_tokens,
        total_tokens=total_tokens,
        tool_calls=recorded_tools,
        stop_reason=stop_reason,
    )
