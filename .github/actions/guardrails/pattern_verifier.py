#!/usr/bin/env python3
"""Pattern verifier guardrail for CI.

Scans Python source files under src/ and scripts/ via AST to verify:
1. Only approved Gemini model IDs are used (per constitution Model Currency)
2. No hardcoded API keys or secret literals are committed

Model Armor enforcement is validated separately via model_armor_check.py,
Agent Gateway CONTENT_AUTHZ policies, and project-level Model Armor floor
settings.

Exit code 0 = pass, 1 = violations found.
"""

import ast
import sys
from pathlib import Path

APPROVED_MODELS = {
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.1-pro-preview",
}

SCAN_DIRS = ["src/", "scripts/"]


def find_unapproved_models(
    source: str,
    filepath: str,
) -> list[str]:
    """Find unapproved Gemini model strings in source."""
    errors = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val = node.value
            if val.startswith("gemini-") and val not in APPROVED_MODELS:
                errors.append(f"{filepath}:{node.lineno} unapproved model: {val}")
    return errors


def find_hardcoded_secrets(
    source: str,
    filepath: str,
) -> list[str]:
    """Find potential hardcoded secrets."""
    errors = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    secret_patterns = [
        "PRIVATE_KEY",
        "api_key=",
        "password=",
        "secret=",
    ]

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            val_lower = node.value.lower()
            for pattern in secret_patterns:
                if pattern.lower() in val_lower and len(node.value) > 20:
                    errors.append(
                        f"{filepath}:{node.lineno} potential hardcoded secret"
                    )
    return errors


def main() -> int:
    all_errors = []

    for scan_dir in SCAN_DIRS:
        scan_path = Path(scan_dir)
        if not scan_path.exists():
            continue

        for py_file in scan_path.rglob("*.py"):
            source = py_file.read_text()
            rel_path = str(py_file)

            all_errors.extend(find_unapproved_models(source, rel_path))
            all_errors.extend(find_hardcoded_secrets(source, rel_path))

    if all_errors:
        print("Pattern verification FAILED:")
        for error in all_errors:
            print(f"  {error}")
        return 1

    print("Pattern verification PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
