"""Integration tests: VPC-SC Agent Identity SPIFFE principal support.

Validates that terraform/modules/vpc-sc/main.tf gains the agent_identity_principals
variable and dynamic ingress block (FR-001, FR-002) and that dev/staging environments
wire the variable in their vpc_sc module block (FR-004–FR-006).

All tests run without live GCP credentials. The validate test skips when the
terraform CLI is not installed.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

_REPO = Path(__file__).parents[2]
_VPC_SC_DIR = _REPO / "terraform" / "modules" / "vpc-sc"
_DEV_VARS = _REPO / "terraform" / "environments" / "dev" / "variables.tf"
_STAGING_VARS = _REPO / "terraform" / "environments" / "staging" / "variables.tf"

_DEV_MAIN = _REPO / "terraform" / "environments" / "dev" / "main.tf"
_STAGING_MAIN = _REPO / "terraform" / "environments" / "staging" / "main.tf"

_HAS_TERRAFORM = shutil.which("terraform") is not None

skip_no_terraform = pytest.mark.skipif(
    not _HAS_TERRAFORM, reason="terraform CLI not installed"
)


@skip_no_terraform
def test_validates_without_principals():
    """vpc-sc module passes terraform validate with no principals (SC-001)."""
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false"],
        cwd=_VPC_SC_DIR,
        check=True,
        capture_output=True,
    )
    result = subprocess.run(
        ["terraform", "validate"],
        cwd=_VPC_SC_DIR,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"


def test_variable_declared():
    """agent_identity_principals variable is declared in vpc-sc/main.tf (FR-001)."""
    source = (_VPC_SC_DIR / "main.tf").read_text()
    assert "agent_identity_principals" in source, (
        "agent_identity_principals not found in vpc-sc/main.tf"
    )


def test_dynamic_block_present_in_source():
    """SPIFFE dynamic ingress_policies block present in vpc-sc/main.tf (FR-002).

    Verifies structural presence of the for_each block. FR-003 backward compatibility
    (empty list → no rendered rules) is guaranteed by Terraform's for_each = [].
    """
    source = (_VPC_SC_DIR / "main.tf").read_text()
    assert 'dynamic "ingress_policies"' in source, (
        'dynamic "ingress_policies" block not found in terraform/modules/vpc-sc/main.tf'
    )
    assert "for_each = var.agent_identity_principals" in source, (
        "for_each = var.agent_identity_principals not found in vpc-sc/main.tf"
    )


def test_dev_environment_has_agent_identity_principals_variable():
    """dev/variables.tf declares agent_identity_principals (FR-004)."""
    source = _DEV_VARS.read_text()
    assert "agent_identity_principals" in source, (
        "agent_identity_principals not found in dev/variables.tf"
    )


def test_staging_environment_has_agent_identity_principals_variable():
    """staging/variables.tf declares agent_identity_principals (FR-005)."""
    source = _STAGING_VARS.read_text()
    assert "agent_identity_principals" in source, (
        "agent_identity_principals not found in staging/variables.tf"
    )


def test_dev_main_vpc_sc_block_wired():
    """dev/main.tf vpc_sc block passes agent_identity_principals (FR-006)."""
    source = _DEV_MAIN.read_text()
    assert "agent_identity_principals = var.agent_identity_principals" in source, (
        "agent_identity_principals pass-through missing from dev/main.tf vpc_sc block"
    )


def test_staging_main_vpc_sc_block_wired():
    """staging/main.tf vpc_sc block passes agent_identity_principals (FR-006)."""
    source = _STAGING_MAIN.read_text()
    assert "agent_identity_principals = var.agent_identity_principals" in source, (
        "agent_identity_principals pass-through missing from staging/main.tf"
    )
