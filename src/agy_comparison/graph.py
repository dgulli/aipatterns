"""Graph workflow replica using the Antigravity (AGY) Python SDK.

Replicates ``src/workflows/graph/agent.py`` (ADK 2.0 declarative ``Workflow``)
by pairing AGY's Pydantic ``response_schema`` structured output on the classifier
step with explicit Python ``match`` dispatch to specialist agents.
"""

from __future__ import annotations

import time
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.agy_comparison.config import (
    DEFAULT_MODEL,
    RunMetrics,
    all_builtin_coding_tools,
    build_auth_kwargs,
)

RouteCategory = Literal["COMPLIANCE", "OPERATIONS", "GENERAL"]

CLASSIFIER_INSTRUCTION = (
    "Classify the user request into exactly one category: "
    "COMPLIANCE, OPERATIONS, or GENERAL."
)

SPECIALIST_INSTRUCTIONS: dict[str, str] = {
    "COMPLIANCE": (
        "Provide concise, policy-grounded guidance for regulated financial "
        "services governance and control questions."
    ),
    "OPERATIONS": (
        "Provide structured operational guidance covering deployment, "
        "observability, and incident runbooks."
    ),
    "GENERAL": "Answer the user's request clearly and concisely.",
}


class RouteDecision(BaseModel):
    """Structured classification schema enforced via AGY response_schema."""

    category: RouteCategory = Field(
        ..., description="Target specialist category for routing."
    )


def build_classifier_config(
    *,
    model: str = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> Any:
    """Build the structured-output classifier LocalAgentConfig."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    return LocalAgentConfig(
        model=model,
        system_instructions=CLASSIFIER_INSTRUCTION,
        response_schema=RouteDecision,
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        # AGY implements response_schema via an internal "finish" tool.
        # policy.deny_all() alone blocks "finish" and causes structured_output()
        # to return None after exhausting max_model_calls.
        policies=[policy.deny_all(), policy.allow("finish")],
        budget_config=types.BudgetConfig(max_model_calls=2),
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )


def build_specialist_config(
    category: RouteCategory,
    *,
    model: str = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> Any:
    """Build the specialist LocalAgentConfig for the routed category."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    instruction = SPECIALIST_INSTRUCTIONS.get(
        category, SPECIALIST_INSTRUCTIONS["GENERAL"]
    )
    return LocalAgentConfig(
        model=model,
        system_instructions=instruction,
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        policies=[policy.deny_all()],
        budget_config=types.BudgetConfig(max_model_calls=2),
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )


async def run_graph_workflow(
    prompt: str,
    *,
    model: str = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> RunMetrics:
    """Run the 2-stage classify -> dispatch -> format workflow with AGY SDK."""
    from google.antigravity import Agent

    auth_kwargs = dict(
        model=model,
        use_vertex=use_vertex,
        project=project,
        location=location,
        api_key=api_key,
    )

    t0 = time.perf_counter()
    classifier_cfg = build_classifier_config(**auth_kwargs)
    async with Agent(config=classifier_cfg) as classifier:
        cold_1 = (time.perf_counter() - t0) * 1000.0
        t_turn_1 = time.perf_counter()
        cls_resp = await classifier.chat(prompt)
        parsed = await cls_resp.structured_output()
        turn_1 = (time.perf_counter() - t_turn_1) * 1000.0
        u1 = getattr(classifier.conversation, "total_usage", None)

    raw_cat = (parsed or {}).get("category", "GENERAL")
    match raw_cat:
        case "COMPLIANCE" | "OPERATIONS" | "GENERAL":
            category: RouteCategory = raw_cat
        case _:
            category = "GENERAL"

    t1 = time.perf_counter()
    specialist_cfg = build_specialist_config(category, **auth_kwargs)
    async with Agent(config=specialist_cfg) as specialist:
        cold_2 = (time.perf_counter() - t1) * 1000.0
        t_turn_2 = time.perf_counter()
        spec_resp = await specialist.chat(prompt)
        final_text = (await spec_resp.text()).strip()
        turn_2 = (time.perf_counter() - t_turn_2) * 1000.0
        u2 = getattr(specialist.conversation, "total_usage", None)

    def _sum_usage(attr: str) -> int:
        return int(getattr(u1, attr, 0) or 0) + int(getattr(u2, attr, 0) or 0)

    return RunMetrics(
        response_text=final_text,
        cold_start_ms=cold_1 + cold_2,
        turn_latency_ms=turn_1 + turn_2,
        prompt_tokens=_sum_usage("prompt_token_count"),
        output_tokens=_sum_usage("candidates_token_count"),
        thoughts_tokens=_sum_usage("thoughts_token_count"),
        total_tokens=_sum_usage("total_token_count"),
        stop_reason=str(
            getattr(spec_resp, "stop_reason", "UNSPECIFIED") or "UNSPECIFIED"
        ),
        route_label=category,
    )
