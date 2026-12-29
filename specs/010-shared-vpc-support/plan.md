# Implementation Plan: Full Shared VPC Support for AI Platform Modules

**Branch**: `010-shared-vpc-support` | **Date**: 2026-04-22 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/010-shared-vpc-support/spec.md` (derived from GitHub issue #28)

## Summary

Make three Terraform modules — `networking`, `cloud-dns`, and `pattern-b-agent-engine` — Shared-VPC-aware by accepting a `host_project_id` input. When set, the PSC subnet and the PSC firewall move to the host project, the private DNS zone moves to the host project, and cross-project `compute.networkUser` + `dns.peer` grants for the Vertex AI Service Agent are created on the host project. Single-project behaviour is preserved via an empty-string default. Wire the changes through `terraform/environments/staging/main.tf` using the existing `local.effective_host_project_id` helper, add integration tests that assert resource project placement under both modes, and update the staging README + 009 briefing §2.3 to match the implemented pattern.

Technical approach: keep the change additive at the variable level (new input with a backwards-compatible default), use a single `local.effective_host_project_id`-style helper inside each module to derive the target project for host-project-scoped resources, and rely on explicit `project = ...` arguments on each affected resource rather than introducing provider aliases. Cross-project IAM uses `count` on the `host_project_id != "" && host_project_id != var.project_id` condition to avoid redundant self-referential bindings.

## Technical Context

**Language/Version**: HCL (Terraform `>= 1.5`) for modules/environment; Python `>= 3.11` for integration tests (`pytest`); Bash for CI scripts.
**Primary Dependencies**: `hashicorp/google ~> 6.0`, `hashicorp/google-beta ~> 6.0`. No new providers or modules introduced.
**Storage**: Terraform state in GCS backend (per environment; unchanged by this feature).
**Testing**: `pytest` for integration tests under `tests/integration/`. `terraform validate` and `terraform plan` invoked from Python via `subprocess`. New tests extend the existing `test_terraform_validate.py` pattern and add targeted placement assertions parsing `terraform plan -json` output.
**Target Platform**: Google Cloud Platform, primarily `australia-southeast1` (Sydney). Tested against a developer-controlled sandbox GCP org in a two-project Shared VPC topology; the specific org and project IDs are supplied via env vars / uncommitted tfvars and are NOT checked into this repo.
**Project Type**: Infrastructure-as-code (Terraform modules) with a supporting Python test layer. Not a service or library.
**Performance Goals**: N/A (declarative infra). Secondary goal: a `terraform plan` on an unchanged single-project deployment after upgrade produces a no-op diff.
**Constraints**:
- Backwards-compatible: existing single-project deployments (`dev` env, staging without `host_project_id`) MUST continue to apply with zero state churn.
- No provider aliases introduced. The `google` / `google-beta` providers in staging remain configured for the service project; cross-project resources carry an explicit `project = ...` argument.
- No implicit bootstrapping of host-project IAM for the applying principal — fail fast with a clear GCP error if permissions are missing.
**Scale/Scope**: Three modules modified (`networking`, `cloud-dns`, `pattern-b-agent-engine`), one root module wired (`terraform/environments/staging/main.tf`), two docs updated (`terraform/environments/staging/README.md`, `specs/009-vertex-ai-networking-briefing/briefing.md` §2.3), one integration-test file extended (`tests/integration/test_terraform_validate.py` and/or a new `test_shared_vpc_placement.py`). No changes to `dev` environment, no changes to `vpc-sc` module (already host-aware via `host_project_number`).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Evaluated against `.specify/memory/constitution.md` v1.5.0.

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. GCP-First Infrastructure | Pass | All resources are GCP (Compute, Cloud DNS, IAM). Region `australia-southeast1`. No click-ops. |
| II. Terraform Best Practices | Pass | Modular change, provider versions pinned, `terraform fmt` + `validate` gated in CI, no secrets added. |
| III. Simplicity Over Abstraction | Pass | Single new variable per module, a `local` for project resolution, `count`-gated cross-project IAM. No new abstractions, wrapper modules, or provider aliases. |
| IV. Meaningful TDD | Applies narrowly | This feature is Terraform-only; the project's TDD mandate applies to *Python* code. The integration tests (Python) that assert module placement ARE written before the module edits to satisfy the spirit of TDD. Not a gate failure. |
| V. Deployability First | Pass | Re-applying staging after the change is a no-op in single-project mode; Shared VPC is validated by an end-to-end `terraform apply` in a developer sandbox org (target IDs passed via env vars, not committed) before merge. |
| VI. Python and Bash | Pass | Integration tests use `pytest` + `subprocess` (no niche deps). CI scripts remain Bash with `set -euo pipefail`. |
| VII. CI & Testing Strategy | Pass | `ci.yml` runs `terraform fmt -check`, `terraform validate`, and the integration test suite. New tests slot into `tests/integration/`. Workflow itself is not modified, so the "green CI on the branch" gate applies to the existing workflow, not to changes to it. |

**Result**: All gates pass. No entries in Complexity Tracking needed.

### Post-Design Re-check (after Phase 1)

Re-evaluated after writing `research.md`, `data-model.md`, `contracts/*.md`, and `quickstart.md`.

| Principle | Result | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | Pass | No change — still GCP-only. |
| II. Terraform Best Practices | Pass | Contracts confirm modular boundaries, explicit `project =` arguments, pinned providers, no provider aliases. |
| III. Simplicity Over Abstraction | Pass | Data model confirms: 1 new variable per module, 1 derived local per module, 2 new `count`-gated resources. No wrapper modules, no new data sources, no cross-module helpers. |
| IV. Meaningful TDD | Pass | `tests/integration/test_shared_vpc_placement.py` added as a new test that fails before implementation and asserts real behavioural properties (resource placement), not implementation mirrors. |
| V. Deployability First | Pass | Quickstart provides a reproducible end-to-end deployment path including IAM prerequisites. Single-project no-op upgrade path is explicit. |
| VI. Python and Bash | Pass | Test uses `pytest` + stdlib `subprocess`/`json`. No new deps. |
| VII. CI & Testing Strategy | Pass | Integration test slots into existing `tests/integration/` layer. No workflow files modified; existing `ci.yml` gates apply. |

No new violations introduced in Phase 1. Complexity Tracking remains empty. Proceeding to Phase 2 (`/speckit.tasks`).

## Project Structure

### Documentation (this feature)

```text
specs/010-shared-vpc-support/
├── spec.md              # Feature spec (already written)
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output (module variable/local/resource contract)
├── quickstart.md        # Phase 1 output (how to deploy + validate Shared VPC)
├── contracts/
│   ├── networking-module.md       # Inputs/outputs/resource placement contract
│   ├── cloud-dns-module.md        # Inputs/outputs/resource placement contract
│   └── pattern-b-module.md        # Inputs/outputs/IAM placement contract
└── tasks.md             # /speckit.tasks output (NOT created here)
```

### Source Code (repository root)

Files touched by this feature (existing paths; no new top-level directories):

```text
terraform/
├── modules/
│   ├── networking/
│   │   └── main.tf               # ADD host_project_id var + local.subnet_project; re-point subnet + firewall
│   ├── cloud-dns/
│   │   └── main.tf               # ADD host_project_id var + local.zone_project; re-point zone
│   └── pattern-b-agent-engine/
│       └── main.tf               # ADD host_project_id var; ADD count-gated cross-project IAM resources
└── environments/
    └── staging/
        ├── main.tf               # WIRE local.effective_host_project_id into the three modules
        └── README.md             # UPDATE Shared VPC Considerations section

specs/
└── 009-vertex-ai-networking-briefing/
    └── briefing.md               # UPDATE §2.3 narrative to match implemented placement

tests/
└── integration/
    ├── test_terraform_validate.py            # (Unchanged, but must still pass)
    └── test_shared_vpc_placement.py          # NEW: parses `terraform plan -json` to assert project placement
```

**Structure Decision**: This feature adds no new directories. It modifies three existing Terraform modules in `terraform/modules/`, the staging root module in `terraform/environments/staging/`, one existing brief in `specs/009-vertex-ai-networking-briefing/`, and adds a single new Python integration-test file under `tests/integration/`. The repository's established `terraform/modules/<name>/` and `tests/integration/test_*.py` layouts are preserved.

## Complexity Tracking

> No Constitution Check violations. Section intentionally left empty.
