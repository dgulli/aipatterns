"""Evaluation criteria for agent response validation.

Supports multiple criteria types:
- contains: response must contain all specified strings
- not_contains: response must not contain any specified strings
- regex: response must match the regex pattern
- min_length: response must be at least N characters
"""

from __future__ import annotations

import re
from typing import TypedDict


class EvalCriteria(TypedDict, total=False):
    contains: list[str]
    not_contains: list[str]
    regex: str
    min_length: int


def evaluate_response(
    response: str,
    criteria: EvalCriteria,
) -> tuple[bool, str]:
    """Evaluate an agent response against criteria.

    Args:
        response: Agent response text.
        criteria: Dict of criteria to check.

    Returns:
        (passed, details) tuple.
    """
    if not criteria:
        return True, "No criteria specified"

    failures = []

    if "contains" in criteria:
        for keyword in criteria["contains"]:
            if keyword.lower() not in response.lower():
                failures.append(f"missing keyword: '{keyword}'")

    if "not_contains" in criteria:
        for keyword in criteria["not_contains"]:
            if keyword.lower() in response.lower():
                failures.append(f"unexpected keyword: '{keyword}'")

    if "regex" in criteria:
        pattern = criteria["regex"]
        if not re.search(pattern, response):
            failures.append(f"regex not matched: '{pattern}'")

    if "min_length" in criteria:
        min_len = criteria["min_length"]
        if len(response) < min_len:
            failures.append(f"too short: {len(response)} < {min_len}")

    if failures:
        return False, "; ".join(failures)

    return True, "All criteria passed"
