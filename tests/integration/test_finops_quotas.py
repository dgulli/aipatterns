"""Integration tests: FinOps quota preferences Terraform validation."""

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
    result = subprocess.run(
        ["terraform", "plan", "-no-color", "-input=false"] + var_args,
        cwd=module_path,
        capture_output=True,
        text=True,
    )
    return result.stdout + result.stderr


@skip_no_terraform
def test_finops_quotas_validates_with_quota_preferences():
    """terraform validate passes on finops-guardrails with quota_preferences set."""
    result = _terraform_validate(FINOPS_MODULE)
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"


@skip_no_terraform
def test_quota_preference_resources_in_plan():
    """google_cloud_quotas_quota_preference blocks appear in plan for each quota ID."""
    quota_keys = [
        "reasoning_engine_service_write_requests",
        "reasoning_engine_query_requests",
        "reasoning_engine_session_write_requests",
    ]
    output = _terraform_plan_output(
        FINOPS_MODULE,
        [
            "-var=project_id=my-project",
            "-var=quota_notification_email=test@example.com",
            '-var=labels={"team":"ai-platform","environment":"dev","cost-center":"CC-1001","business-unit":"engineering"}',
        ],
    )
    for key in quota_keys:
        assert key in output, f"Expected quota preference for {key} in plan output"
