---
path: tests/integration/fixtures/shared_vpc_harness
purpose: Minimal Terraform test fixture wiring networking, cloud-dns, and pattern-b-agent-engine modules to validate Shared VPC cross-project placement.
languages: [terraform]
entry_points:
  - kind: terraform_root
    name: tests/integration/fixtures/shared_vpc_harness
    example: "terraform -chdir=tests/integration/fixtures/shared_vpc_harness validate"
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - tests/integration
  - terraform/modules/networking
  - terraform/modules/pattern-b-agent-engine
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Shared VPC Test Harness Fixture

## Purpose

Provides a minimal Terraform root fixture consumed by `tests/integration/test_shared_vpc_placement.py` to assert that PSC subnets, PSC firewalls, private DNS zones, and cross-project Vertex AI Service Agent IAM bindings target `host_project_id` in Shared VPC mode and fall back to `project_id` in single-project mode.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Instantiates `networking`, `cloud-dns`, and `pattern-b-agent-engine` modules with `host_project_id`. |
| `variables.tf` | terraform | Declares fixture inputs (`project_id`, `host_project_id`, `region`, `network_self_link`). |
| `versions.tf` | terraform | Pins Terraform `>= 1.5` and `hashicorp/google` + `hashicorp/google-beta` `~> 7.0`. |

## Usage

Executed automatically by pytest when Shared VPC credentials are configured, or validated locally:

```bash
terraform -chdir=tests/integration/fixtures/shared_vpc_harness init -backend=false
terraform -chdir=tests/integration/fixtures/shared_vpc_harness validate
```

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`), `hashicorp/google-beta` (`~> 7.0`).
- **Tools**: `terraform` (`>= 1.5`), `pytest`.

## Related Folders

- Parent: [`tests/integration`](../../) — integration test suite (`test_shared_vpc_placement.py`).
- Modules under test: [`terraform/modules/networking`](../../../../terraform/modules/networking/), [`terraform/modules/cloud-dns`](../../../../terraform/modules/cloud-dns/), [`terraform/modules/pattern-b-agent-engine`](../../../../terraform/modules/pattern-b-agent-engine/).
