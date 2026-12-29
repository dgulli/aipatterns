"""Integration tests: FinOps billing budget Terraform validation."""

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[2]
FINOPS_MODULE = REPO_ROOT / "terraform" / "modules" / "finops-guardrails"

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


def _terraform_plan_output(module_path: Path, var_args: list[str]) -> str:
    """Run terraform plan and return combined stdout+stderr."""
    result = subprocess.run(
        ["terraform", "plan", "-no-color", "-input=false"] + var_args,
        cwd=module_path,
        capture_output=True,
        text=True,
    )
    return result.stdout + result.stderr


@skip_no_terraform
def test_finops_budget_validates_with_billing_account():
    """terraform validate passes with a non-empty billing_account_id."""
    result = _terraform_validate(FINOPS_MODULE)
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"


@skip_no_terraform
@pytest.mark.skipif(
    shutil.which("terraform") is None,
    reason="terraform CLI not installed",
)
def test_billing_budget_resource_in_plan_when_billing_account_set():
    """google_billing_budget appears in plan output when billing_account_id is set."""
    output = _terraform_plan_output(
        FINOPS_MODULE,
        [
            "-var=project_id=my-project",
            "-var=billing_account_id=012345-ABCDEF-ABCDEF",
            "-var=quota_notification_email=test@example.com",
            '-var=labels={"team":"ai-platform","environment":"dev","cost-center":"CC-1001","business-unit":"engineering"}',
        ],
    )
    assert "google_billing_budget" in output


@skip_no_terraform
def test_no_billing_budget_when_billing_account_empty():
    """No google_billing_budget resource when billing_account_id is empty string."""
    output = _terraform_plan_output(
        FINOPS_MODULE,
        [
            "-var=project_id=my-project",
            "-var=billing_account_id=",
            "-var=quota_notification_email=test@example.com",
            '-var=labels={"team":"ai-platform","environment":"dev","cost-center":"CC-1001","business-unit":"engineering"}',
        ],
    )
    assert "google_billing_budget.environment" not in output
