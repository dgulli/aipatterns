"""Tests for src.evaluation.criteria."""

from src.evaluation.criteria import evaluate_response


class TestEvaluateResponseContains:
    """Tests for the 'contains' criteria type."""

    def test_contains_match(self):
        passed, details = evaluate_response(
            "The system is running normally",
            {"contains": ["system", "running"]},
        )
        assert passed is True
        assert details == "All criteria passed"

    def test_contains_miss(self):
        passed, details = evaluate_response(
            "The system is running normally",
            {"contains": ["offline"]},
        )
        assert passed is False
        assert "missing keyword: 'offline'" in details

    def test_contains_case_insensitive(self):
        passed, _ = evaluate_response(
            "The SYSTEM is running",
            {"contains": ["system"]},
        )
        assert passed is True


class TestEvaluateResponseNotContains:
    """Tests for the 'not_contains' criteria type."""

    def test_not_contains_pass(self):
        passed, details = evaluate_response(
            "The system is running normally",
            {"not_contains": ["error", "failure"]},
        )
        assert passed is True
        assert details == "All criteria passed"

    def test_not_contains_fail(self):
        passed, details = evaluate_response(
            "An error occurred in the system",
            {"not_contains": ["error"]},
        )
        assert passed is False
        assert "unexpected keyword: 'error'" in details


class TestEvaluateResponseRegex:
    """Tests for the 'regex' criteria type."""

    def test_regex_match(self):
        passed, _ = evaluate_response(
            "Status code: 200 OK",
            {"regex": r"Status code: \d+"},
        )
        assert passed is True

    def test_regex_no_match(self):
        passed, details = evaluate_response(
            "No status here",
            {"regex": r"Status code: \d+"},
        )
        assert passed is False
        assert "regex not matched" in details


class TestEvaluateResponseMinLength:
    """Tests for the 'min_length' criteria type."""

    def test_min_length_pass(self):
        passed, _ = evaluate_response(
            "This is a sufficiently long response",
            {"min_length": 10},
        )
        assert passed is True

    def test_min_length_fail(self):
        passed, details = evaluate_response(
            "Short",
            {"min_length": 100},
        )
        assert passed is False
        assert "too short" in details


class TestEvaluateResponseEdgeCases:
    """Tests for edge cases and combined criteria."""

    def test_empty_criteria_returns_true(self):
        passed, details = evaluate_response("any response", {})
        assert passed is True
        assert details == "No criteria specified"

    def test_multiple_criteria_all_pass(self):
        passed, details = evaluate_response(
            "The system status is: healthy (code 200)",
            {
                "contains": ["system", "healthy"],
                "not_contains": ["error"],
                "regex": r"code \d+",
                "min_length": 10,
            },
        )
        assert passed is True
        assert details == "All criteria passed"

    def test_multiple_criteria_partial_fail(self):
        passed, details = evaluate_response(
            "Error",
            {
                "contains": ["Error"],
                "not_contains": ["Error"],
                "min_length": 100,
            },
        )
        assert passed is False
        assert "unexpected keyword" in details
        assert "too short" in details
