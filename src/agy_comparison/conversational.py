"""Conversational archetype replica using the Antigravity (AGY) Python SDK.

Replicates ``src/archetypes/conversational/agent.py`` using AGY ``SubagentConfig``,
``allowed_subagents``, ``max_subagent_depth=1``, and local ``save_dir`` persistence
(contrasting with ADK's cloud-managed ``VertexAiSessionService``).
"""

from __future__ import annotations

from typing import Any

from src.agy_comparison.config import (
    DEFAULT_MODEL,
    all_builtin_coding_tools,
    build_auth_kwargs,
)
from src.archetypes.conversational.prompt import (
    DATA_LOOKUP_PROMPT,
    ROUTER_PROMPT,
    TASK_EXECUTOR_PROMPT,
)
from src.workflows.core.tools import mcp_execute_action, mcp_query_data


def build_conversational_config(
    *,
    model: str = DEFAULT_MODEL,
    save_dir: str | None = None,
    conversation_id: str | None = None,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
    extra_hooks: list[Any] | None = None,
) -> Any:
    """Build a LocalAgentConfig replicating the conversational router archetype."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    disabled = all_builtin_coding_tools()

    data_lookup_subagent = types.SubagentConfig(
        name="data_lookup_agent",
        description="Retrieves account, transaction, and status data via MCP.",
        system_instructions=DATA_LOOKUP_PROMPT,
        tools=[mcp_query_data],
        model=model,
        capabilities=types.SubagentCapabilities(
            disabled_tools=disabled,
        ),
    )

    task_executor_subagent = types.SubagentConfig(
        name="task_executor_agent",
        description="Executes operational tasks and actions via MCP.",
        system_instructions=TASK_EXECUTOR_PROMPT,
        tools=[mcp_execute_action],
        model=model,
        capabilities=types.SubagentCapabilities(
            disabled_tools=disabled,
        ),
    )

    extra_kwargs: dict[str, Any] = {}
    if save_dir:
        extra_kwargs["save_dir"] = save_dir
    if conversation_id:
        extra_kwargs["conversation_id"] = conversation_id

    return LocalAgentConfig(
        model=model,
        system_instructions=ROUTER_PROMPT,
        subagents=[data_lookup_subagent, task_executor_subagent],
        capabilities=types.CapabilitiesConfig(
            enable_subagents=True,
            max_subagent_depth=1,
            allowed_subagents=["data_lookup_agent", "task_executor_agent"],
            disabled_tools=disabled,
        ),
        policies=[
            policy.deny_all(),
            policy.allow("start_subagent"),
            policy.allow("mcp_query_data"),
            policy.allow("mcp_execute_action"),
        ],
        budget_config=types.BudgetConfig(
            max_model_calls=10,
            max_tool_calls=10,
        ),
        hooks=list(extra_hooks or []),
        **extra_kwargs,
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )
