# Implementation Plan: Agent Identity Adoption

**Branch**: `013-agent-identity` | **Date**: 2026-04-24 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/013-agent-identity/spec.md`
**GitHub issue**: #34

## Summary

Remove the shared `agent-engine-sa` service account from the deploy path and replace it
with platform-managed Agent Identity (`types.IdentityType.AGENT_IDENTITY`). The change
touches four layers atomically: the deploy script, the IAM Terraform module, the
pattern-b module interface, and all root modules and test fixtures that pass the now-
removed `agent_engine_sa_email`. A new contract test validates the deploy config shape;
unit tests are updated; `terraform validate` must pass on all modified targets.

Technical approach: (1) Extract `_build_deploy_config` helper from `deploy_agent.py`
to make config building unit-testable; (2) write failing contract test; (3) implement
script + Terraform changes; (4) make tests green; (5) naming cleanup pass.

## Technical Context

**Language/Version**: Python 3.11; HCL (Terraform ≥ 1.5)
**Primary Dependencies**: `google-cloud-aiplatform[agent_engines,adk]` (already installed); `vertexai.types.IdentityType` (SDK ≥ 1.112.0, confirmed available); `hashicorp/google ~> 6.0`
**Storage**: N/A — no persistent data changes. Terraform state update (SA destruction) happens on next `terraform apply`, not on this branch.
**Testing**: pytest — `tests/contract/test_deploy_config.py` (new), `tests/unit/test_deploy.py` (updated); `terraform validate` on four targets.
**Target Platform**: GCP (Vertex AI Agent Runtime, australia-southeast1)
**Project Type**: Feature — script modification + Terraform module + tests
**Performance Goals**: N/A
**Constraints**:
- `google_project_service_identity.aiplatform` and its four IAM bindings in `pattern-b-agent-engine` MUST NOT be removed (Vertex AI Service Agent for PSC networking).
- `mcp_server_sa` and `ci_pipeline_sa` MUST remain in the IAM module.
- `agent_engine_sa_email` output must be removed from all six call sites atomically so `terraform validate` passes throughout.
- No live `terraform apply` on this branch.
- CLI flag `--agent-engine-id` in `run_evaluation.py` is NOT renamed (backward compatibility).
**Scale/Scope**: 3 scripts + 1 workflow + 1 Terraform module + 1 Terraform module + 3 environments + 1 test fixture + 2 test files + scripts/README.md

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. GCP-First Infrastructure | Pass | Agent Identity is a GCP-native GA feature; removing the custom SA reduces IAM surface. |
| II. Terraform Best Practices | Pass | Removing unused resources; `terraform validate` required in CI for all modified targets. All environments updated atomically. |
| III. Simplicity Over Abstraction | Pass | This IS the simplification — fewer SAs, fewer bindings, fewer flags. The `_build_deploy_config` extraction is the minimum refactor needed for testability. |
| IV. Meaningful TDD (NON-NEGOTIABLE) | Pass | Contract test written before implementation (`test_deploy_config.py`). Tests answer real failures: "Would a regression accidentally re-add service_account to the config?" |
| V. Deployability First | Pass | No apply on this branch. Code removal is safe; next environment apply will destroy the SA cleanly. |
| VI. Python and Bash | Pass | Python 3.11, pytest. No Bash changes. |
| VII. CI & Testing Strategy | Pass | All tests must pass; `terraform validate` runs in CI for all modules and sandbox. |

**Result**: All gates pass. No Complexity Tracking entries needed.

### Post-Design Re-check

| Principle | Result | Notes |
|-----------|--------|-------|
| I. GCP-First | Pass | Confirmed — Agent Identity is the GCP-recommended credential model for GA. |
| II. Terraform | Pass | Confirmed — atomic removal across all six files; validate gates in CI. |
| III. Simplicity | Pass | `_build_deploy_config` is a pure function with no external dependencies; minimal indirection. |
| IV. TDD | Pass | Contract test written before implementation; covers identity_type presence AND service_account absence. |
| V. Deployability | Pass | `terraform validate` passes before any apply is needed. |
| VI. Python/Bash | Pass | No new dependencies. |
| VII. CI | Pass | CI adds no new workflow steps (existing `terraform validate` loop covers all modules). |

No violations introduced.

## Project Structure

### Documentation (this feature)

```text
specs/013-agent-identity/
├── spec.md                              # Feature spec ✅
├── plan.md                              # This file ✅
├── research.md                          # Phase 0 — SDK + Terraform impact analysis ✅
├── data-model.md                        # Phase 1 — deploy config before/after + cascade ✅
├── quickstart.md                        # Phase 1 — 10-min verification guide ✅
├── contracts/
│   └── deploy-config-contract.md       # Phase 1 — config dict contract ✅
└── tasks.md                             # Phase 2 — /speckit.tasks output
```

### Source Code

```text
# New files:
tests/contract/test_deploy_config.py    # Contract test for deploy config shape (US6)

# Modified files:
scripts/deploy_agent.py                 # Add identity_type, remove service_account,
                                        # extract _build_deploy_config, rename docstrings (US1, US5)
scripts/run_evaluation.py               # Rename docstrings (US5)
scripts/register_agent.py              # Rename docstrings (US5)
scripts/README.md                       # Rename prose (US5)

terraform/modules/iam/main.tf           # Remove agent_engine SA + bindings + output (US2)
terraform/modules/pattern-b-agent-engine/main.tf  # Remove agent_engine_sa_email var + output (US3)

terraform/environments/dev/main.tf      # Remove agent_engine_sa_email from module.pattern_b (US4)
terraform/environments/dev/outputs.tf   # Remove agent_engine_sa_email output block (US4)
terraform/environments/staging/main.tf  # Remove agent_engine_sa_email from module.pattern_b (US4)
terraform/environments/staging/outputs.tf  # Remove agent_engine_sa_email output block (US4)
terraform/environments/sandbox/main.tf  # Remove agent_engine_sa_email from module.pattern_b (US4)
tests/integration/fixtures/shared_vpc_harness/main.tf  # Remove agent_engine_sa_email (US4)
tests/unit/test_deploy.py               # Update to cover _build_deploy_config (US6)
```

**Structure Decision**: All changes in repo root. No new directories except `specs/013-agent-identity/` (docs) and `tests/contract/test_deploy_config.py` (test). The `tests/contract/` directory already exists.

## Complexity Tracking

> No Constitution Check violations. Section intentionally empty.
