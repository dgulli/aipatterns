"""Integration tests: FinOps label Terraform validation."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[2]
FINOPS_MODULE = REPO_ROOT / "terraform" / "modules" / "finops-guardrails"
PATTERN_C_MODULE = REPO_ROOT / "terraform" / "modules" / "pattern-c-external"

HAS_TERRAFORM = shutil.which("terraform") is not None
skip_no_terraform = pytest.mark.skipif(
    not HAS_TERRAFORM,
    reason="terraform CLI not installed",
)


def _terraform_validate(module_path: Path) -> subprocess.CompletedProcess:
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false"],
        cwd=module_path,
        check=True,
        capture_output=True,
    )
    return subprocess.run(
        ["terraform", "validate"],
        cwd=module_path,
        capture_output=True,
        text=True,
    )


@skip_no_terraform
def test_finops_guardrails_module_validates():
    """finops-guardrails module passes terraform validate."""
    result = _terraform_validate(FINOPS_MODULE)
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"


@skip_no_terraform
def test_pattern_c_external_accepts_labels_variable():
    """pattern-c-external module accepts a labels variable without error."""
    result = _terraform_validate(PATTERN_C_MODULE)
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"
