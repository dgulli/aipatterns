---
feature: 013-agent-identity
title: "Adopt Agent Identity: replace agent-engine-sa with platform SPIFFE identity"
branch: 013-agent-identity
date: 2026-04-24
tracking-id: #34
status: in-progress
---

# Feature Spec: Agent Identity Adoption

## Problem Statement

`deploy_agent.py` currently passes a custom service account (`agent-engine-sa`) to the
Agent Runtime at deploy time via `config["service_account"]`. This service account is
created in `terraform/modules/iam/main.tf` and its email is threaded through
`pattern-b-agent-engine`, all root-module environments, and the `deploy.yml` workflow.

Since **Agent Identity reached GA in November 2025**, the platform auto-provisions a
per-agent SPIFFE identity (`spiffe://agents.global.org-{ORG_ID}.system.id.goog/...`)
with X.509 certs rotated every 24 hours. The custom SA is now redundant — keeping it
adds IAM surface, Terraform complexity, and a long-lived credential that serves no
purpose once Agent Identity is the default.

**Evidence**: `specs/012-agent-platform-assessment/research.md §R2`

## Goals

- G1. Add `identity_type = types.IdentityType.AGENT_IDENTITY` to the deploy config in `deploy_agent.py` and remove the `service_account` parameter entirely.
- G2. Remove the `agent-engine-sa` service account and its IAM bindings from `terraform/modules/iam/main.tf`.
- G3. Remove `agent_engine_sa_email` as a variable and output from `terraform/modules/pattern-b-agent-engine/main.tf` and all root modules that pass it.
- G4. Update descriptive text (docstrings, comments, CLI help, README) to say "Agent Runtime" instead of "Agent Engine" throughout `scripts/`.
- G5. Maintain full test coverage: update unit tests, add a contract test for the new deploy config shape.

## Non-Goals

- N1. Renaming the `--agent-engine-id` CLI flag in `run_evaluation.py` — backward-compatible; flag names are part of the public interface used by `evaluate.yml`.
- N2. Renaming the `reasoningEngines` path in `register_agent.py` — that is the GCP REST API resource name, not a branding term.
- N3. Renaming the `terraform/modules/pattern-b-agent-engine/` directory — directory renames require all import path updates and increase blast radius without benefit this sprint.
- N4. Applying `terraform apply` in this branch — changes are code-only; the next apply in each environment will destroy `agent-engine-sa` from state as expected.
- N5. Updating the `vpc-sc` module's `identity_type = "ANY_IDENTITY"` blocks — those are access policy identity types, a different concept entirely.

## User Stories

### US1 — Deploy script: Agent Identity as the default
As a developer, I want `deploy_agent.py` to use `identity_type = AGENT_IDENTITY` and
drop the `--service-account` flag, so every new agent deployment automatically gets a
per-agent SPIFFE identity without any manual SA management.

**Acceptance criteria**:
- SC-001: `deploy_agent.py` adds `"identity_type": types.IdentityType.AGENT_IDENTITY` to the deploy config.
- SC-002: `deploy_agent.py` no longer has `config["service_account"]` or the `--service-account` CLI argument.
- SC-003: `deploy.yml` contains no `--service-account` reference.

### US2 — IAM module: remove agent-engine-sa
As a platform engineer, I want `terraform/modules/iam/main.tf` to stop creating
`agent-engine-sa` and its IAM bindings, so no unnecessary long-lived credentials exist.

**Acceptance criteria**:
- SC-004: `terraform/modules/iam/main.tf` contains no `google_service_account.agent_engine` resource.
- SC-005: `terraform/modules/iam/main.tf` contains no `agent_engine_ai_user` or `agent_engine_storage` bindings.
- SC-006: `terraform/modules/iam/main.tf` contains no `agent_engine_sa_email` output.

### US3 — Pattern-B module: remove agent_engine_sa_email variable
As a platform engineer, I want `terraform/modules/pattern-b-agent-engine/main.tf` to
no longer accept or expose `agent_engine_sa_email`, since the SA no longer exists.

**Acceptance criteria**:
- SC-007: `pattern-b-agent-engine/main.tf` contains no `variable "agent_engine_sa_email"`.
- SC-008: `pattern-b-agent-engine/main.tf` contains no `output "agent_engine_sa_email"`.

### US4 — Root modules and fixtures: remove the passing of agent_engine_sa_email
As a developer, I want all Terraform environments (`dev`, `staging`, `sandbox`) and
integration test fixtures to not pass the now-removed `agent_engine_sa_email` argument.

**Acceptance criteria**:
- SC-009: `environments/dev/main.tf`, `environments/staging/main.tf`, `environments/sandbox/main.tf` contain no `agent_engine_sa_email` argument on `module "pattern_b"`.
- SC-010: `environments/dev/outputs.tf` and `environments/staging/outputs.tf` contain no `agent_engine_sa_email` output.
- SC-011: `tests/integration/fixtures/shared_vpc_harness/main.tf` contains no `agent_engine_sa_email` argument.
- SC-012: `terraform validate` passes on all modified modules and environments.

### US5 — Naming: "Agent Runtime" throughout scripts
As a developer, I want all module-level docstrings, function docstrings, inline
comments, and the `scripts/README.md` to say "Agent Runtime" instead of "Agent Engine"
wherever the text describes the Google platform service (not a CLI flag name or GCP API path).

**Acceptance criteria**:
- SC-013: `deploy_agent.py` module docstring and all descriptive strings say "Agent Runtime".
- SC-014: `run_evaluation.py` module docstring says "Agent Runtime".
- SC-015: `register_agent.py` module docstring says "Agent Runtime" where appropriate.
- SC-016: `scripts/README.md` descriptions say "Agent Runtime".

### US6 — Tests: contract test + unit test updates
As a developer, I want a contract test that validates the new deploy config shape and
updated unit tests that cover the Agent Identity path.

**Acceptance criteria**:
- SC-017: `tests/contract/test_deploy_config.py` asserts `identity_type` is present and equals `types.IdentityType.AGENT_IDENTITY` in the built config.
- SC-018: `tests/contract/test_deploy_config.py` asserts `service_account` key is absent from the built config.
- SC-019: `tests/unit/test_deploy.py` is updated to reflect the removal of `service_account` parameter.
- SC-020: All tests pass; CI is green.

## Functional Requirements

| ID | Requirement | User Story |
|----|-------------|------------|
| FR-001 | `deploy_agent.py` adds `identity_type = types.IdentityType.AGENT_IDENTITY` to config dict | US1 |
| FR-002 | `deploy_agent.py` removes `service_account` from config dict and function signature | US1 |
| FR-003 | `deploy_agent.py` removes `--service-account` argparse argument | US1 |
| FR-004 | `deploy.yml` contains no `--service-account` flag on the deploy step | US1 |
| FR-005 | `terraform/modules/iam/main.tf` removes `agent_engine` SA resource and two IAM bindings | US2 |
| FR-006 | `terraform/modules/iam/main.tf` removes `agent_engine_sa_email` output | US2 |
| FR-007 | `terraform/modules/pattern-b-agent-engine/main.tf` removes `agent_engine_sa_email` variable and output | US3 |
| FR-008 | All three root-module environments remove `agent_engine_sa_email` from `module.pattern_b` call | US4 |
| FR-009 | `dev/outputs.tf` and `staging/outputs.tf` remove `agent_engine_sa_email` output block | US4 |
| FR-010 | `shared_vpc_harness/main.tf` removes `agent_engine_sa_email` from `module.pattern_b` call | US4 |
| FR-011 | All descriptive text in `scripts/` updated from "Agent Engine" to "Agent Runtime" | US5 |
| FR-012 | `tests/contract/test_deploy_config.py` validates config shape: `identity_type` present, `service_account` absent | US6 |
| FR-013 | `tests/unit/test_deploy.py` updated to remove `service_account` coverage and add `identity_type` coverage | US6 |

## Constraints

- The `google_project_service_identity.aiplatform` resource in `pattern-b-agent-engine` MUST NOT be removed — it provisions the Vertex AI Service Agent for PSC networking, which is distinct from Agent Identity.
- `mcp_server_sa` and `ci_pipeline_sa` in the IAM module MUST NOT be removed.
- The `agent_engine_sa_email` output is consumed by pattern-b environments; it must be removed from both the IAM module and all consuming call sites in the same PR to avoid `terraform validate` errors.
- No live `terraform apply` is required on this branch; state cleanup happens on the next environment deploy.
