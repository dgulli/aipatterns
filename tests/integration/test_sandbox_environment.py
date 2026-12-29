"""Integration tests for the sandbox Terraform environment.

Validates that terraform/environments/sandbox/ satisfies SC-010–SC-014
from specs/012-agent-platform-assessment/spec.md:

  SC-013: terraform validate passes
  SC-014a: module.vpc_sc absent (sandbox is VPC-SC-free by design)
  SC-014b: module.pattern_b present
  SC-014c: module.model_armor present
  SC-014d: no agent_gateway resource when enable_agent_gateway=false

Skip semantics
--------------
Plan-based tests (SC-014a–d) require GCP ADC and TF_VAR_project_id. They
skip gracefully when those are absent. The structural test (SC-013) requires
only the terraform CLI and always runs when it is present.

To run the full suite locally:

    export TF_VAR_project_id="my-gcp-project"
    gcloud auth application-default login
    pytest tests/integration/test_sandbox_environment.py -v
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

SANDBOX_DIR = Path(__file__).parents[2] / "terraform" / "environments" / "sandbox"

HAS_TERRAFORM = shutil.which("terraform") is not None
_ADC_PATH = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
HAS_ADC = bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") or _ADC_PATH.exists())
TEST_PROJECT = os.environ.get("TF_VAR_project_id")

skip_no_terraform = pytest.mark.skipif(
    not HAS_TERRAFORM, reason="terraform CLI not installed"
)
skip_no_gcp_plan = pytest.mark.skipif(
    not (HAS_TERRAFORM and HAS_ADC and TEST_PROJECT),
    reason=(
        "plan-based sandbox tests require ADC credentials "
        "(`gcloud auth application-default login`) and TF_VAR_project_id"
    ),
)


# --- Helpers -----------------------------------------------------------


@dataclass(frozen=True)
class PlanResources:
    """Flattened view of planned_values.root_module from terraform show -json."""

    by_address: dict[str, dict]

    def has_module(self, prefix: str) -> bool:
        return any(addr.startswith(prefix) for addr in self.by_address)

    def has_resource(self, pattern: str) -> bool:
        return any(pattern in addr for addr in self.by_address)


def _flatten_resources(root_module: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for r in root_module.get("resources", []):
        out[r["address"]] = r
    for child in root_module.get("child_modules", []):
        out.update(_flatten_resources(child))
    return out


def _run_plan(project_id: str) -> PlanResources:
    """Run terraform init + plan -json in SANDBOX_DIR and return parsed resources."""
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false", "-upgrade"],
        cwd=SANDBOX_DIR,
        check=True,
        capture_output=True,
    )
    plan_path = SANDBOX_DIR / "tfplan.binary"
    subprocess.run(
        [
            "terraform",
            "plan",
            "-out=tfplan.binary",
            "-input=false",
            f"-var=project_id={project_id}",
        ],
        cwd=SANDBOX_DIR,
        check=True,
        capture_output=True,
    )
    show = subprocess.run(
        ["terraform", "show", "-json", "tfplan.binary"],
        cwd=SANDBOX_DIR,
        check=True,
        capture_output=True,
        text=True,
    )
    plan_path.unlink(missing_ok=True)
    data = json.loads(show.stdout)
    root = data.get("planned_values", {}).get("root_module", {})
    return PlanResources(by_address=_flatten_resources(root))


# --- Structural test (SC-013, no GCP required) -------------------------


@skip_no_terraform
def test_sandbox_validates():
    """Sandbox environment passes terraform validate (SC-013)."""
    assert (SANDBOX_DIR / "main.tf").exists(), (
        "sandbox main.tf does not exist — run the sandbox implementation tasks first"
    )
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false"],
        cwd=SANDBOX_DIR,
        check=True,
        capture_output=True,
    )
    result = subprocess.run(
        ["terraform", "validate"],
        cwd=SANDBOX_DIR,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"terraform validate failed:\n{result.stderr}"


# --- Plan-based tests (SC-014a–d, require GCP ADC) --------------------


@skip_no_gcp_plan
def test_vpc_sc_module_absent():
    """SC-014a: module.vpc_sc must not appear in the sandbox plan."""
    plan = _run_plan(TEST_PROJECT)
    assert not plan.has_module("module.vpc_sc"), (
        "module.vpc_sc appeared in sandbox plan — sandbox must be VPC-SC-free"
    )


@skip_no_gcp_plan
def test_pattern_b_agent_engine_present():
    """SC-014b: module.pattern_b must be present in the sandbox plan."""
    plan = _run_plan(TEST_PROJECT)
    assert plan.has_module("module.pattern_b"), (
        "module.pattern_b missing from sandbox plan"
    )


@skip_no_gcp_plan
def test_model_armor_present():
    """SC-014c: module.model_armor must be present in the sandbox plan."""
    plan = _run_plan(TEST_PROJECT)
    assert plan.has_module("module.model_armor"), (
        "module.model_armor missing from sandbox plan"
    )


@skip_no_gcp_plan
def test_agent_gateway_disabled_by_default():
    """SC-014d: no agent_gateway resource when enable_agent_gateway defaults to false."""  # noqa: E501
    plan = _run_plan(TEST_PROJECT)
    assert not plan.has_resource("agent_gateway"), (
        "agent_gateway resource appeared in sandbox plan — "
        "enable_agent_gateway default must be false"
    )
