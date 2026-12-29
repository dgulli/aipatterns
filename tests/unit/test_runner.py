"""Tests for src.evaluation.runner."""

from pathlib import Path

from src.evaluation.runner import (
    load_test_cases,
    print_results,
    run_evaluation,
)

FOUNDATIONAL_YAML = (
    Path(__file__).resolve().parents[2]
    / "src"
    / "evaluation"
    / "test_cases"
    / "foundational.yaml"
)


class TestLoadTestCases:
    """Tests for load_test_cases."""

    def test_load_from_real_yaml(self):
        cases = load_test_cases(FOUNDATIONAL_YAML)
        assert isinstance(cases, list)
        assert len(cases) > 0
        first = cases[0]
        assert "test_id" in first
        assert "input_prompt" in first

    def test_load_returns_expected_ids(self):
        cases = load_test_cases(FOUNDATIONAL_YAML)
        ids = [c["test_id"] for c in cases]
        assert "foundational_basic_query" in ids


class TestRunEvaluation:
    """Tests for run_evaluation."""

    def test_run_with_passing_query_fn(self):
        def mock_query(prompt: str) -> str:
            return "The system is running with many active services available."

        cases = load_test_cases(FOUNDATIONAL_YAML)
        results = run_evaluation(mock_query, cases)

        assert len(results) == len(cases)
        for r in results:
            assert "test_id" in r
            assert "passed" in r
            assert "details" in r
            assert "input" in r

    def test_run_handles_exception_from_query_fn(self):
        def failing_query(prompt: str) -> str:
            raise RuntimeError("Connection refused")

        cases = [
            {
                "test_id": "error_case",
                "input_prompt": "Hello",
                "expected_criteria": {"min_length": 5},
            }
        ]
        results = run_evaluation(failing_query, cases)

        assert len(results) == 1
        assert results[0]["passed"] is False
        assert "Connection refused" in results[0]["details"]

    def test_run_with_no_criteria(self):
        def echo_query(prompt: str) -> str:
            return prompt

        cases = [
            {
                "test_id": "no_criteria",
                "input_prompt": "Hello",
            }
        ]
        results = run_evaluation(echo_query, cases)
        assert results[0]["passed"] is True


class TestPrintResults:
    """Tests for print_results."""

    def test_all_pass_returns_true(self, capsys):
        results = [
            {
                "test_id": "t1",
                "passed": True,
                "details": "ok",
            },
            {
                "test_id": "t2",
                "passed": True,
                "details": "ok",
            },
        ]
        assert print_results(results) is True
        out = capsys.readouterr().out
        assert "2/2" in out

    def test_any_fail_returns_false(self, capsys):
        results = [
            {
                "test_id": "t1",
                "passed": True,
                "details": "ok",
            },
            {
                "test_id": "t2",
                "passed": False,
                "details": "failed",
            },
        ]
        assert print_results(results) is False
        out = capsys.readouterr().out
        assert "1/2" in out
        assert "FAIL" in out


class TestRunEvaluationBehavioral:
    """Behavioral tests for run_evaluation with various criteria types."""

    def test_run_evaluation_with_all_criteria_types(self):
        """Test all criteria types: contains, min_length, regex."""

        def mock_query(prompt: str) -> str:
            return "The agent found 42 active services running in production."

        cases = [
            {
                "test_id": "all_criteria",
                "input_prompt": "What is running?",
                "expected_criteria": {
                    "contains": ["agent", "services"],
                    "min_length": 10,
                    "regex": r"\d+",
                },
            }
        ]
        results = run_evaluation(mock_query, cases)

        assert len(results) == 1
        assert results[0]["passed"] is True
        assert results[0]["test_id"] == "all_criteria"

    def test_run_evaluation_handles_timeout(self):
        """Mock query fn that raises TimeoutError."""

        def timeout_query(prompt: str) -> str:
            raise TimeoutError("Request timed out after 30s")

        cases = [
            {
                "test_id": "timeout_case",
                "input_prompt": "Slow query",
                "expected_criteria": {"min_length": 5},
            }
        ]
        results = run_evaluation(timeout_query, cases)

        assert len(results) == 1
        assert results[0]["passed"] is False
        assert "timed out" in results[0]["details"].lower()

    def test_load_test_cases_missing_file(self):
        """Verify graceful handling of missing YAML file."""
        import pytest

        with pytest.raises(FileNotFoundError):
            load_test_cases("/nonexistent/path/missing.yaml")
