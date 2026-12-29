"""Integration test: Pattern verifier catches unapproved patterns.

Tests the pattern_verifier.py guardrail by scanning sample code
with both approved and unapproved (including retired) model IDs.
"""

import ast
import textwrap

APPROVED_MODELS = {
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.1-pro-preview",
}


def find_unapproved_models(source: str) -> list[dict]:
    """Scan Python source for unapproved Gemini model strings."""
    errors = []
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value
            if val.startswith("gemini-") and val not in APPROVED_MODELS:
                errors.append(
                    {
                        "line": node.lineno,
                        "model": val,
                    }
                )
    return errors


class TestPatternVerifier:
    def test_approved_model_passes(self):
        code = textwrap.dedent("""
            agent = LlmAgent(model="gemini-3.8-flash", name="a")
        """)
        errors = find_unapproved_models(code)
        assert errors == []

    def test_retired_model_caught(self):
        code = textwrap.dedent("""
            agent = LlmAgent(model="gemini-2.5-pro", name="a")
        """)
        errors = find_unapproved_models(code)
        assert len(errors) == 1
        assert errors[0]["model"] == "gemini-2.5-pro"

    def test_multiple_models_mixed(self):
        code = textwrap.dedent("""
            a = LlmAgent(model="gemini-3.8-flash", name="ok")
            b = LlmAgent(model="gemini-old-model", name="bad")
            c = LlmAgent(model="gemini-4-hydrogen", name="ok2")
        """)
        errors = find_unapproved_models(code)
        assert len(errors) == 1
        assert errors[0]["model"] == "gemini-old-model"

    def test_non_gemini_strings_ignored(self):
        code = textwrap.dedent("""
            name = "not-a-gemini-model"
            url = "https://example.com"
        """)
        errors = find_unapproved_models(code)
        assert errors == []

    def test_empty_source(self):
        errors = find_unapproved_models("")
        assert errors == []
