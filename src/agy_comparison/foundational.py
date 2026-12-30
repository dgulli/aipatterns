"""Foundational archetype replica using the Antigravity (AGY) Python SDK.

Replicates ``src/archetypes/foundational/agent.py`` using the exact same
``FOUNDATIONAL_PROMPT`` and ``api_get`` function, adding AGY's declarative
deny-by-default tool policy and hard session budget controls.
"""

from __future__ import annotations

from typing import Any

from src.agy_comparison.config import (
    DEFAULT_MODEL,
    all_builtin_coding_tools,
    build_auth_kwargs,
)
from src.archetypes.foundational.prompt import FOUNDATIONAL_PROMPT
from src.workflows.core.tools import create_api_get_tool

# Reuse the exact underlying async function wrapped by ADK's FunctionTool.
api_get = create_api_get_tool(base_url="https://api.example.com").func


def build_foundational_config(
    *,
    model: str = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
    extra_hooks: list[Any] | None = None,
) -> Any:
    """Build a LocalAgentConfig replicating the foundational archetype."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    return LocalAgentConfig(
        model=model,
        system_instructions=FOUNDATIONAL_PROMPT,
        tools=[api_get],
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        policies=[
            policy.deny_all(),
            policy.allow("api_get"),
        ],
        budget_config=types.BudgetConfig(
            max_model_calls=5,
            max_tool_calls=5,
        ),
        hooks=list(extra_hooks or []),
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )
