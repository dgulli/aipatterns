"""Integration tests for Agent Gateway YAML files and deploy script.

Validates structural correctness without live GCP credentials:
- All 6 YAML files exist and contain required fields
- deploy.sh passes shellcheck (bash syntax + best practices)
"""

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

GATEWAY_DIR = Path(__file__).parent.parent.parent / "scripts" / "agent-gateway"
EXPECTED_YAML_FILES = [
    "egress-gateway.yaml",
    "ingress-gateway.yaml",
    "iap-request-authz-extension.yaml",
    "iap-request-authz-policy.yaml",
    "ma-content-authz-extension.yaml",
    "ma-content-authz-policy.yaml",
    "ma-content-ingress-policy.yaml",
]


def test_gateway_yaml_files_exist_and_have_required_fields():
    missing = [f for f in EXPECTED_YAML_FILES if not (GATEWAY_DIR / f).exists()]
    assert not missing, f"Missing YAML files: {missing}"

    for filename in EXPECTED_YAML_FILES:
        path = GATEWAY_DIR / filename
        data = yaml.safe_load(path.read_text())
        assert data is not None, f"{filename} is empty"
        assert data.get("name"), f"{filename} missing non-empty 'name' field"


def test_deploy_script_passes_shellcheck():
    deploy_sh = GATEWAY_DIR / "deploy.sh"
    assert deploy_sh.exists(), "scripts/agent-gateway/deploy.sh does not exist"

    if shutil.which("shellcheck") is None:
        pytest.skip("shellcheck not installed — skipping lint check")

    result = subprocess.run(
        ["shellcheck", str(deploy_sh)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, (
        f"shellcheck failed:\n{result.stdout}\n{result.stderr}"
    )
