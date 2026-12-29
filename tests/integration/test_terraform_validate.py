"""Integration test: Terraform modules pass validate.

Tests that all Terraform modules are syntactically valid and that
the dev environment root module can initialize and validate.
This catches broken HCL, missing variable references, and
provider configuration errors.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

TERRAFORM_MODULES_DIR = Path(__file__).parents[2] / "terraform" / "modules"
TERRAFORM_DEV_DIR = Path(__file__).parents[2] / "terraform" / "environments" / "dev"

HAS_TERRAFORM = shutil.which("terraform") is not None
skip_no_terraform = pytest.mark.skipif(
    not HAS_TERRAFORM,
    reason="terraform CLI not installed",
)


def _terraform_validate(module_path: Path) -> subprocess.CompletedProcess:
    """Run terraform init + validate on a module directory."""
    # Init with no backend to avoid needing GCS credentials
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false"],
        cwd=module_path,
        capture_output=True,
        check=True,
    )
    return subprocess.run(
        ["terraform", "validate"],
        cwd=module_path,
        capture_output=True,
        text=True,
    )


@skip_no_terraform
@pytest.mark.parametrize(
    "module_name",
    [
        "networking",
        "iam",
        "artifact-registry",
        "cloud-dns",
        "observability",
        "pattern-b-agent-engine",
        "pattern-c-external",
        "model-armor",
        "vpc-sc",
        "kms",
        "secure-web-proxy",
        "finops-guardrails",
        "agent-gateway",
    ],
)
def test_terraform_module_validates(module_name: str):
    """Each Terraform module passes terraform validate."""
    module_path = TERRAFORM_MODULES_DIR / module_name
    if not module_path.exists():
        pytest.skip(f"Module {module_name} not yet created")

    result = _terraform_validate(module_path)
    assert result.returncode == 0, (
        f"terraform validate failed for {module_name}:\n{result.stderr}"
    )


@skip_no_terraform
def test_dev_environment_validates():
    """Dev environment root module passes terraform validate."""
    if not (TERRAFORM_DEV_DIR / "main.tf").exists():
        pytest.skip("Dev environment not yet created")

    result = _terraform_validate(TERRAFORM_DEV_DIR)
    assert result.returncode == 0, (
        f"terraform validate failed for dev environment:\n{result.stderr}"
    )


def test_all_modules_have_variables():
    """Every module with main.tf should have variables defined."""
    for module_dir in TERRAFORM_MODULES_DIR.iterdir():
        main_tf = module_dir / "main.tf"
        if not main_tf.exists():
            continue
        content = main_tf.read_text()
        # Modules that take no inputs are fine, but if they reference
        # var.something, they need variable blocks
        if "var." in content:
            has_vars = 'variable "' in content
            has_file = (module_dir / "variables.tf").exists()
            assert has_vars or has_file, (
                f"{module_dir.name} references variables but has no variable blocks"
            )


def test_default_region_is_us_central1():
    """Verify default region is us-central1 per constitution."""
    tfvars_example = TERRAFORM_DEV_DIR / "terraform.tfvars.example"
    if not tfvars_example.exists():
        pytest.skip("tfvars.example not yet created")

    content = tfvars_example.read_text()
    assert "us-central1" in content, (
        "Default region must be us-central1 per constitution"
    )
