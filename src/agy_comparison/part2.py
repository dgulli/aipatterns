"""Part 2 benchmark builders for Google ADK vs. Antigravity (AGY) SDK.

Addresses three follow-up engineering questions raised on the Part 1 benchmark:
1. Fair loop-to-loop comparison: ADK LoopAgent with explicit ``exit_loop``
   (``escalate=True``) vs. baseline LoopAgent vs. AGY ``@hooks.stop``.
2. Multi-turn prefix caching: 5-turn stateful session logging per-turn
   ``prompt_tokens``, ``cached_content_token_count``, and uncached deltas.
3. Tool-schema ablation: identical single-turn prompt across 0, 1, and 4
   registered tools on both SDKs to separate base harness prompt overhead
   from per-tool schema injection.
"""

from __future__ import annotations

from typing import Any

from src.agy_comparison.config import (
    DEFAULT_MODEL,
    all_builtin_coding_tools,
    build_auth_kwargs,
)
from src.archetypes.verification.agent import (
    check_field_completeness,
    check_format_rules,
)
from src.archetypes.verification.prompt import VALIDATION_PROMPT
from src.workflows.core.tools import create_api_get_tool

EXIT_LOOP_PROMPT_ADDENDUM = (
    "\n\nTermination rule:\n"
    "Once you have run the relevant checks and produced your complete PASS/FAIL "
    "report (including VALIDATION_PASSED if all rules pass, or your complete list "
    "of failing rules and fixes if the input cannot be fixed further), call the "
    "`exit_loop` tool immediately to finish."
)

MULTITURN_SYSTEM_PROMPT = (
    "You are an enterprise Google Cloud AI architecture advisor for regulated "
    "Australian financial services teams. Keep answers concise (3 to 5 sentences) "
    "and concrete. Use `lookup_policy_control` only when asked for a specific "
    "control ID."
)

FIVE_TURN_PROMPTS: list[str] = [
    (
        "We are designing a customer-facing Vertex AI agent under APRA CPS 234. "
        "List three VPC-SC and identity controls we need before first deploy."
    ),
    (
        "Look up control ID CPS234-IAM-01 using lookup_policy_control and explain "
        "how it fits into the three controls you just listed."
    ),
    (
        "Now suppose we recreate that agent during a blue/green rollout. "
        "What breaks in our VPC-SC allowlist and how do we prevent downtime?"
    ),
    (
        "Add FinOps cost attribution to this design. Which two label surfaces "
        "matter most for Vertex AI Agent Runtime plus Gemini usage?"
    ),
    (
        "Summarize the full architecture we just agreed on across turns 1 to 4 "
        "into a four-bullet readiness checklist."
    ),
]

ABLATION_SYSTEM_PROMPT = (
    "You are a concise cloud architecture assistant. Answer directly in two "
    "sentences without calling any tools unless explicitly asked."
)

ABLATION_PROMPT = (
    "In two sentences, explain the difference between VPC Service Controls "
    "and IAM least privilege on Google Cloud."
)

api_get = create_api_get_tool(base_url="https://api.example.com").func


async def lookup_policy_control(
    control_id: str,
    framework: str = "APRA CPS 234",
) -> dict[str, Any]:
    """Look up a regulatory security control requirement by ID.

    Args:
        control_id: Control identifier such as 'CPS234-IAM-01'.
        framework: Regulatory framework name.

    Returns:
        Structured control metadata including requirement and enforcement point.
    """
    catalog: dict[str, dict[str, str]] = {
        "CPS234-IAM-01": {
            "title": "Per-Workload Non-Human Identity",
            "requirement": (
                "Each deployed AI agent runtime must authenticate with a unique "
                "SPIFFE workload identity rather than a shared service account."
            ),
            "enforcement": "Vertex AI Agent Identity + VPC-SC ingress allowlist",
        },
        "CPS234-NET-02": {
            "title": "Perimeter-First Egress Isolation",
            "requirement": (
                "Projects hosting regulated agents must join an enforced VPC-SC "
                "perimeter before deploying agent code."
            ),
            "enforcement": "VPC Service Controls + Private Service Connect",
        },
    }
    entry = catalog.get(
        control_id.upper(),
        {
            "title": "General Information Security Capability",
            "requirement": "Maintain controls commensurate with asset criticality.",
            "enforcement": "Cloud Foundations + Continuous CI Guardrails",
        },
    )
    return {
        "control_id": control_id.upper(),
        "framework": framework,
        **entry,
    }


def _ablation_tools(tool_count: int) -> list[Any]:
    """Return 0, 1, or 4 domain tool functions identically for both SDKs."""
    all_tools = [
        api_get,
        check_field_completeness,
        check_format_rules,
        lookup_policy_control,
    ]
    if tool_count not in (0, 1, 4):
        raise ValueError(f"tool_count must be 0, 1, or 4; got {tool_count}")
    return all_tools[:tool_count]


def build_adk_verification_exit_loop_agent(
    model: str = DEFAULT_MODEL,
    max_iterations: int = 10,
) -> Any:
    """Build ADK LoopAgent verification variant wired with explicit exit_loop."""
    from google.adk.agents import LlmAgent, LoopAgent
    from google.adk.tools import FunctionTool, exit_loop

    validator = LlmAgent(
        name="validator_with_exit",
        model=model,
        instruction=VALIDATION_PROMPT + EXIT_LOOP_PROMPT_ADDENDUM,
        tools=[
            FunctionTool(func=check_field_completeness),
            FunctionTool(func=check_format_rules),
            exit_loop,
        ],
    )
    return LoopAgent(
        name="verification_agent_exit_loop",
        description=(
            "Iteratively validate data against rules and call exit_loop "
            "as soon as all checks pass or unfixable failures are reported."
        ),
        sub_agents=[validator],
        max_iterations=max_iterations,
    )


def build_adk_verification_callback_agent(
    model: str = DEFAULT_MODEL,
    max_iterations: int = 10,
) -> Any:
    """Build ADK LoopAgent with programmatic after_agent_callback stop guard.

    Mirrors AGY's ``@hooks.stop`` by inspecting the validator's completed text
    after each iteration and setting both ``callback_context.state`` and
    ``callback_context.actions.escalate = True`` so ADK emits the escalation
    event cleanly without cutting off the model's final report.
    """
    from google.adk.agents import LlmAgent, LoopAgent
    from google.adk.tools import FunctionTool

    def stop_on_verdict(callback_context: Any) -> None:
        events = getattr(callback_context.session, "events", []) or []
        for ev in reversed(events):
            if getattr(ev, "author", "") == callback_context.agent_name:
                content = getattr(ev, "content", None)
                if content and getattr(content, "parts", None):
                    txt = "\n".join(
                        p.text for p in content.parts if getattr(p, "text", None)
                    )
                    if "VALIDATION_PASSED" in txt or "FAIL" in txt:
                        callback_context.state["verification_complete"] = True
                        callback_context.actions.escalate = True
                        return None
        return None

    validator = LlmAgent(
        name="validator_with_callback",
        model=model,
        instruction=VALIDATION_PROMPT,
        tools=[
            FunctionTool(func=check_field_completeness),
            FunctionTool(func=check_format_rules),
        ],
        after_agent_callback=stop_on_verdict,
    )
    return LoopAgent(
        name="verification_agent_callback",
        description=(
            "Iteratively validate data against rules and escalate via "
            "after_agent_callback once VALIDATION_PASSED or FAIL is emitted."
        ),
        sub_agents=[validator],
        max_iterations=max_iterations,
    )


def build_adk_multiturn_agent(model: str = DEFAULT_MODEL) -> Any:
    """Build ADK LlmAgent for the 5-turn stateful prefix-caching benchmark."""
    from google.adk.agents import LlmAgent
    from google.adk.tools import FunctionTool

    return LlmAgent(
        name="multiturn_advisor_adk",
        model=model,
        instruction=MULTITURN_SYSTEM_PROMPT,
        tools=[FunctionTool(func=lookup_policy_control)],
    )


def build_agy_multiturn_config(
    *,
    model: Any = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> Any:
    """Build AGY LocalAgentConfig for the 5-turn stateful caching benchmark."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    return LocalAgentConfig(
        model=model,
        system_instructions=MULTITURN_SYSTEM_PROMPT,
        tools=[lookup_policy_control],
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        policies=[policy.deny_all(), policy.allow("lookup_policy_control")],
        budget_config=types.BudgetConfig(max_model_calls=20, max_tool_calls=10),
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )


def build_adk_ablation_agent(
    tool_count: int,
    *,
    model: str = DEFAULT_MODEL,
) -> Any:
    """Build ADK LlmAgent with 0, 1, or 4 tools for token ablation."""
    from google.adk.agents import LlmAgent
    from google.adk.tools import FunctionTool

    funcs = _ablation_tools(tool_count)
    return LlmAgent(
        name=f"ablation_{tool_count}_tools_adk",
        model=model,
        instruction=ABLATION_SYSTEM_PROMPT,
        tools=[FunctionTool(func=fn) for fn in funcs],
    )


def build_agy_ablation_config(
    tool_count: int,
    *,
    model: Any = DEFAULT_MODEL,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
) -> Any:
    """Build AGY LocalAgentConfig with 0, 1, or 4 tools for token ablation."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    funcs = _ablation_tools(tool_count)
    policies: list[Any] = [policy.deny_all()]
    for fn in funcs:
        policies.append(policy.allow(fn.__name__))

    return LocalAgentConfig(
        model=model,
        system_instructions=ABLATION_SYSTEM_PROMPT,
        tools=funcs,
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        policies=policies,
        budget_config=types.BudgetConfig(max_model_calls=3, max_tool_calls=3),
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )
