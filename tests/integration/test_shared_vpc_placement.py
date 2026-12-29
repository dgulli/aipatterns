"""Integration tests for Shared VPC module placement.

These tests drive the `tests/integration/fixtures/shared_vpc_harness`
Terraform root module with different `host_project_id` inputs and
parse `terraform show -json` output to assert that resources land
in the expected project under Shared VPC mode and in the service
project under single-project mode.

Feature: 010-shared-vpc-support (spec.md FR-002..FR-014, FR-020)

Skip semantics
--------------
The harness consumes `pattern-b-agent-engine`, which uses
`data.google_project.current` and therefore requires real GCP ADC
credentials + a readable `project_id` during `terraform plan`. When
those are absent, plan-based tests are skipped with a clear message.
The `test_*_module_validates` structural tests do not need GCP
access and always run.

To run the full suite locally, set:

    export TF_VAR_project_id="<sandbox-service-project>"
    export TF_VAR_host_project_id="<sandbox-host-project>"
    gcloud auth application-default login

and invoke `pytest tests/integration/test_shared_vpc_placement.py -v`.
Project IDs are NEVER committed to the repo.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

HARNESS_DIR = Path(__file__).parent / "fixtures" / "shared_vpc_harness"
MODULES_DIR = Path(__file__).parents[2] / "terraform" / "modules"

HAS_TERRAFORM = shutil.which("terraform") is not None
_ADC_PATH = Path.home() / ".config" / "gcloud" / "application_default_credentials.json"
HAS_ADC = bool(os.environ.get("GOOGLE_APPLICATION_CREDENTIALS") or _ADC_PATH.exists())
TEST_PROJECT = os.environ.get("TF_VAR_project_id")
TEST_HOST_PROJECT = os.environ.get("TF_VAR_host_project_id")

skip_no_terraform = pytest.mark.skipif(
    not HAS_TERRAFORM, reason="terraform CLI not installed"
)
skip_no_gcp_plan = pytest.mark.skipif(
    not (HAS_TERRAFORM and HAS_ADC and TEST_PROJECT),
    reason=(
        "plan-based placement tests require GOOGLE_APPLICATION_CREDENTIALS (or "
        "`gcloud auth application-default login`) plus TF_VAR_project_id set to "
        "a readable GCP project (pattern-b module reads data.google_project)."
    ),
)


@dataclass(frozen=True)
class PlanResources:
    """Flattened view of `planned_values.root_module` from `terraform show -json`."""

    by_address: dict[str, dict]

    def addresses(self) -> list[str]:
        return sorted(self.by_address.keys())

    def project_of(self, address: str) -> str | None:
        r = self.by_address.get(address)
        if not r:
            return None
        return r.get("values", {}).get("project")

    def has(self, address: str) -> bool:
        return address in self.by_address


def _flatten_resources(root_module: dict) -> dict[str, dict]:
    """Walk `planned_values` tree and return {address: resource} map."""
    out: dict[str, dict] = {}
    for r in root_module.get("resources", []):
        out[r["address"]] = r
    for child in root_module.get("child_modules", []):
        out.update(_flatten_resources(child))
    return out


def _run_plan(
    host_project_id: str,
    project_id: str | None = None,
) -> PlanResources:
    """Run `terraform init && terraform plan` in the harness and parse the plan JSON.

    `host_project_id=""` → single-project mode.
    `host_project_id != project_id` → Shared VPC mode.
    """
    if project_id is None:
        project_id = TEST_PROJECT or "test-service-project"
    assert project_id, "project_id must be set"

    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false", "-upgrade"],
        cwd=HARNESS_DIR,
        check=True,
        capture_output=True,
    )
    plan_path = HARNESS_DIR / "tfplan.binary"
    subprocess.run(
        [
            "terraform",
            "plan",
            "-out=tfplan.binary",
            "-input=false",
            f"-var=project_id={project_id}",
            f"-var=host_project_id={host_project_id}",
        ],
        cwd=HARNESS_DIR,
        check=True,
        capture_output=True,
    )
    show = subprocess.run(
        ["terraform", "show", "-json", "tfplan.binary"],
        cwd=HARNESS_DIR,
        check=True,
        capture_output=True,
        text=True,
    )
    plan_path.unlink(missing_ok=True)
    plan = json.loads(show.stdout)
    root = plan.get("planned_values", {}).get("root_module", {})
    return PlanResources(by_address=_flatten_resources(root))


# --- Structural tests (no GCP required) ---------------------------------


@skip_no_terraform
@pytest.mark.parametrize(
    "module_name",
    ["networking", "cloud-dns", "pattern-b-agent-engine"],
)
def test_module_validates(module_name: str):
    """Each modified module still passes `terraform validate` after the refactor."""
    module_path = MODULES_DIR / module_name
    subprocess.run(
        ["terraform", "init", "-backend=false", "-input=false"],
        cwd=module_path,
        check=True,
        capture_output=True,
    )
    result = subprocess.run(
        ["terraform", "validate"],
        cwd=module_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"terraform validate failed for {module_name}:\n{result.stderr}"
    )


# --- Shared VPC mode placement tests (FR-002..FR-013) -------------------


@skip_no_gcp_plan
def test_shared_vpc_subnet_in_host_project():
    host = TEST_HOST_PROJECT or "harness-host-project"
    plan = _run_plan(host_project_id=host)
    addr = "module.networking.google_compute_subnetwork.psc_agent_engine"
    assert plan.has(addr), f"{addr} missing from plan"
    assert plan.project_of(addr) == host


@skip_no_gcp_plan
def test_shared_vpc_firewall_in_host_project():
    host = TEST_HOST_PROJECT or "harness-host-project"
    plan = _run_plan(host_project_id=host)
    addr = "module.networking.google_compute_firewall.allow_psc_agent_engine"
    assert plan.has(addr), f"{addr} missing from plan"
    assert plan.project_of(addr) == host


@skip_no_gcp_plan
def test_shared_vpc_network_attachment_stays_in_service_project():
    host = TEST_HOST_PROJECT or "harness-host-project"
    service = TEST_PROJECT
    plan = _run_plan(host_project_id=host)
    addr = "module.networking.google_compute_network_attachment.agent_engine"
    assert plan.has(addr), f"{addr} missing from plan"
    assert plan.project_of(addr) == service, (
        "Network attachment MUST stay in the service project even in Shared VPC mode."
    )


@skip_no_gcp_plan
def test_shared_vpc_dns_zone_in_host_project():
    host = TEST_HOST_PROJECT or "harness-host-project"
    plan = _run_plan(host_project_id=host)
    addr = "module.cloud_dns.google_dns_managed_zone.agent_internal"
    assert plan.has(addr), f"{addr} missing from plan"
    assert plan.project_of(addr) == host


_IAM_PREFIX = "module.pattern_b.google_project_iam_member"
_NETWORK_HOST_ADDR = f"{_IAM_PREFIX}.vertex_ai_service_agent_network_host[0]"
_DNS_PEER_HOST_ADDR = f"{_IAM_PREFIX}.vertex_ai_service_agent_dns_peer_host[0]"


@skip_no_gcp_plan
def test_shared_vpc_cross_project_network_iam_exists():
    host = TEST_HOST_PROJECT or "harness-host-project"
    plan = _run_plan(host_project_id=host)
    assert plan.has(_NETWORK_HOST_ADDR), (
        f"cross-project networkUser binding {_NETWORK_HOST_ADDR} missing"
    )
    assert plan.project_of(_NETWORK_HOST_ADDR) == host


@skip_no_gcp_plan
def test_shared_vpc_cross_project_dns_peer_iam_exists():
    host = TEST_HOST_PROJECT or "harness-host-project"
    plan = _run_plan(host_project_id=host)
    assert plan.has(_DNS_PEER_HOST_ADDR), (
        f"cross-project dns.peer binding {_DNS_PEER_HOST_ADDR} missing"
    )
    assert plan.project_of(_DNS_PEER_HOST_ADDR) == host


# --- Preservation test (FR-014) ----------------------------------------


_PRESERVED_ADDRESSES = [
    "module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network",
    "module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network_attachment",
    "module.pattern_b.google_project_iam_member.vertex_ai_service_agent_dns_peer",
    "module.pattern_b.google_project_iam_member.vertex_ai_service_agent_modelarmor",
]


@skip_no_gcp_plan
@pytest.mark.parametrize("host_project_id", ["", "harness-host-project"])
def test_service_project_iam_preserved(host_project_id: str):
    """FR-014: existing service-project IAM bindings remain in both modes."""
    plan = _run_plan(host_project_id=host_project_id)
    service = TEST_PROJECT
    for addr in _PRESERVED_ADDRESSES:
        assert plan.has(addr), (
            f"{addr} missing from plan — existing service-project binding "
            "must NOT be removed by the Shared VPC refactor."
        )
        assert plan.project_of(addr) == service, (
            f"{addr} must target service project {service!r}, got "
            f"{plan.project_of(addr)!r}"
        )


# --- Single-project mode tests (FR-003, FR-009, single-project IAM) ----


@skip_no_gcp_plan
def test_single_project_subnet_in_service_project():
    """FR-003, FR-006, FR-009: single-project mode keeps placement in service project."""  # noqa: E501
    plan = _run_plan(host_project_id="")
    service = TEST_PROJECT
    for addr in [
        "module.networking.google_compute_subnetwork.psc_agent_engine",
        "module.networking.google_compute_firewall.allow_psc_agent_engine",
        "module.cloud_dns.google_dns_managed_zone.agent_internal",
    ]:
        assert plan.has(addr), f"{addr} missing from plan"
        assert plan.project_of(addr) == service


@skip_no_gcp_plan
def test_single_project_no_cross_project_iam():
    """Count-gated cross-project IAM bindings MUST be absent in single-project plans."""
    plan = _run_plan(host_project_id="")
    for addr in (_NETWORK_HOST_ADDR, _DNS_PEER_HOST_ADDR):
        assert not plan.has(addr), (
            f"{addr} appeared in single-project plan — count-gate is broken."
        )


@skip_no_gcp_plan
def test_host_equals_service_is_single_project():
    """Edge case from spec: host_project_id == project_id treated as single-project."""
    assert TEST_PROJECT, "TF_VAR_project_id must be set"
    plan = _run_plan(host_project_id=TEST_PROJECT)
    for addr in [
        "module.networking.google_compute_subnetwork.psc_agent_engine",
        "module.cloud_dns.google_dns_managed_zone.agent_internal",
    ]:
        assert plan.project_of(addr) == TEST_PROJECT
    for addr in (_NETWORK_HOST_ADDR, _DNS_PEER_HOST_ADDR):
        assert not plan.has(addr)
