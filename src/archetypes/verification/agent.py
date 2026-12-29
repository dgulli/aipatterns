"""Verification archetype agent.

A LoopAgent that iteratively validates data against rules.
Exits when validation passes (all rules satisfied) or after
max_iterations is reached.
"""

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import FunctionTool

from src.archetypes.verification.prompt import VALIDATION_PROMPT

# --- Tools ----------------------------------------------------------------


async def check_field_completeness(document: dict) -> dict:
    """Check that all required fields are present and non-empty.

    Args:
        document: The document to validate.

    Returns:
        Completeness check results with pass/fail per field.
    """
    required_fields = ["title", "date", "author", "content", "status"]
    results = {}
    for field in required_fields:
        results[field] = {
            "present": field in document,
            "non_empty": bool(document.get(field)),
        }
    all_pass = all(r["present"] and r["non_empty"] for r in results.values())
    return {"check": "completeness", "passed": all_pass, "details": results}


async def check_format_rules(value: str, expected_format: str) -> dict:
    """Validate a value against an expected format.

    TODO: Implement real format validation rules.
    This is a stub that always passes -- replace with
    actual validation logic for production use.

    Args:
        value: The value to check.
        expected_format: Description of the expected format (e.g. 'ISO date').

    Returns:
        Format validation result.
    """
    return {
        "check": "format",
        "value": value,
        "expected_format": expected_format,
        "passed": True,
        "note": "Format validation placeholder — implement per format type.",
    }


completeness_tool = FunctionTool(
    func=check_field_completeness,
)

format_tool = FunctionTool(func=check_format_rules)

# --- Sub-agent ------------------------------------------------------------

validation_agent = LlmAgent(
    name="validator",
    model="gemini-3.8-flash",
    instruction=VALIDATION_PROMPT,
    tools=[completeness_tool, format_tool],
)

# --- Root agent -----------------------------------------------------------

root_agent = LoopAgent(
    name="verification_agent",
    description=(
        "Iteratively validate data against rules. Exits when the "
        "validator outputs VALIDATION_PASSED or after 10 iterations."
    ),
    sub_agents=[validation_agent],
    max_iterations=10,
)
