"""Agent evaluation framework runner.

Loads test cases from YAML files and evaluates agent responses
against defined criteria. Designed for CI integration.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TypedDict

import yaml

from src.evaluation.criteria import EvalCriteria, evaluate_response


class EvalResult(TypedDict):
    test_id: str
    passed: bool
    details: str
    input: str


class TestCase(TypedDict):
    test_id: str
    input_prompt: str
    expected_criteria: EvalCriteria
    timeout_seconds: int


def load_test_cases(test_case_path: str | Path) -> list[TestCase]:
    """Load test cases from a YAML file.

    Expected format:
        test_cases:
          - test_id: "name"
            input_prompt: "prompt text"
            expected_criteria:
              contains: ["word1", "word2"]
            timeout_seconds: 30
    """
    path = Path(test_case_path)
    with path.open() as f:
        data = yaml.safe_load(f)
    return data.get("test_cases", [])


def run_evaluation(
    agent_query_fn: Callable[[str], str],
    test_cases: list[TestCase],
) -> list[EvalResult]:
    """Run evaluation test cases against an agent.

    Args:
        agent_query_fn: Callable(prompt: str) -> str
            that sends a prompt and returns the response.
        test_cases: List of test case dicts.

    Returns:
        List of result dicts with test_id, passed, details.
    """
    results = []

    for tc in test_cases:
        test_id = tc["test_id"]
        prompt = tc["input_prompt"]
        criteria = tc.get("expected_criteria", {})

        try:
            response = agent_query_fn(prompt)
            passed, details = evaluate_response(
                response,
                criteria,
            )
        except Exception as e:
            passed = False
            details = f"Error: {e}"

        results.append(
            {
                "test_id": test_id,
                "passed": passed,
                "details": details,
                "input": prompt,
            }
        )

    return results


def print_results(results: list[dict]) -> bool:
    """Print evaluation results. Returns True if all passed."""
    all_passed = True

    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        if not r["passed"]:
            all_passed = False
        print(f"  [{status}] {r['test_id']}: {r['details']}")

    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    print(f"\n{passed}/{total} tests passed")

    return all_passed
