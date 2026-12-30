"""Verification archetype replica using the Antigravity (AGY) Python SDK.

Replicates ``src/archetypes/verification/agent.py`` by replacing ADK's
``LoopAgent(max_iterations=10)`` with an AGY ``@hooks.stop`` continuation
hook plus hard ``BudgetConfig`` call ceilings.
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

MAX_ITERATIONS = 10


def make_validation_stop_hook(max_iterations: int = MAX_ITERATIONS) -> Any:
    """Create a @hooks.stop guard enforcing validation up to max_iterations."""
    from google.antigravity import types
    from google.antigravity.hooks import hooks

    @hooks.stop
    async def require_validation_passed(
        data: types.StopArgs,
    ) -> types.StopHookResult:
        text = data.response_text or ""
        if "VALIDATION_PASSED" in text:
            return types.StopHookResult(decision=types.StopDecision.ALLOW_STOP)
        # Allow stop when the validator has explicitly reported failing rules
        # on an unfixable input, or once continuation budget is exhausted.
        if "FAIL" in text and data.continuation_count >= 1:
            return types.StopHookResult(decision=types.StopDecision.ALLOW_STOP)
        if data.continuation_count >= max_iterations - 1:
            return types.StopHookResult(decision=types.StopDecision.ALLOW_STOP)
        return types.StopHookResult(
            decision=types.StopDecision.CONTINUE,
            reason=(
                "Continue validating all 5 rules using check_field_completeness "
                "and check_format_rules. Output VALIDATION_PASSED if all pass, "
                "or report each PASS/FAIL rule clearly."
            ),
        )

    return require_validation_passed


def build_verification_config(
    *,
    model: str = DEFAULT_MODEL,
    max_iterations: int = MAX_ITERATIONS,
    use_vertex: bool | None = None,
    project: str | None = None,
    location: str = "global",
    api_key: str | None = None,
    extra_hooks: list[Any] | None = None,
) -> Any:
    """Build a LocalAgentConfig replicating the verification loop archetype."""
    from google.antigravity import LocalAgentConfig, types
    from google.antigravity.hooks import policy

    all_hooks = [make_validation_stop_hook(max_iterations=max_iterations)]
    if extra_hooks:
        all_hooks.extend(extra_hooks)

    return LocalAgentConfig(
        model=model,
        system_instructions=VALIDATION_PROMPT,
        tools=[check_field_completeness, check_format_rules],
        capabilities=types.CapabilitiesConfig(
            enable_subagents=False,
            disabled_tools=all_builtin_coding_tools(),
        ),
        policies=[
            policy.deny_all(),
            policy.allow("check_field_completeness"),
            policy.allow("check_format_rules"),
        ],
        budget_config=types.BudgetConfig(
            max_model_calls=max_iterations + 2,
            max_tool_calls=max_iterations * 2,
        ),
        hooks=all_hooks,
        **build_auth_kwargs(
            use_vertex=use_vertex,
            project=project,
            location=location,
            api_key=api_key,
        ),
    )
