# Implementation Plan: Gemini Enterprise Agent Platform Assessment

**Branch**: `012-agent-platform-assessment` | **Date**: 2026-04-24 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/012-agent-platform-assessment/spec.md`
**GitHub issue**: #32

## Summary

Produce a structured assessment of the Gemini Enterprise Agent Platform announcements (April 2026 rebranding) against every AIPatterns artifact they could plausibly replace or simplify. The deliverable is `research.md` with a per-feature verdict matrix, plus concrete GitHub issues for each actionable recommendation. Additionally, implement `terraform/environments/sandbox/` — a new environment that uses the existing module library without VPC-SC or Shared VPC — to serve as a working pattern for Agent Identity (GA) and future Agent Gateway adoption. The sandbox is the concrete implementation deliverable; it does not modify `dev` or `staging`.

Technical approach: (1) Query Google Developer Knowledge MCP server for each announcement's documentation; (2) cross-reference against current repo scripts, Terraform modules, archetypes, and workflows; (3) produce per-feature verdicts with explicit rationale; (4) create GitHub issues for each actionable recommendation; (5) land a single PR closing issue #32.

## Technical Context

**Language/Version**: Markdown (CommonMark) for assessment artefacts; HCL (Terraform ≥ 1.5) for `terraform/environments/sandbox/`; Python 3.11 for the integration test.
**Primary Dependencies**: `mcp__google-dev-knowledge__search_documents` (for documentation research), `gh` CLI (for issue creation), `uv` + Python 3.11 (for quickstart verification steps and integration test).
**Storage**: N/A — no persistent state. All verification steps use `my-gcp-project` transiently.
**Testing**: pytest integration test in `tests/integration/test_sandbox_environment.py` (TDD — T013 writes failing tests before implementation per Constitution §IV). US1–US5 are assessment/verification only — no automated tests added for those stories.
**Target Platform**: Repo-local artefacts; sandbox Terraform targets `my-gcp-project` (single GCP project, `australia-southeast1`).
**Project Type**: Assessment + sandbox implementation. Assessment is documentation-only; sandbox is a new Terraform environment.
**Performance Goals**: N/A.
**Constraints**:
- Assessment documents complete before sandbox implementation begins.
- `dev` and `staging` environments MUST NOT be modified on this branch.
- Agent Gateway block in sandbox is gated by `var.enable_agent_gateway = false` default — no live Private Preview dependency in CI.
- Must respect banking-grade non-negotiables for existing environments; sandbox explicitly documents its deviations.
- Agent Gateway's VPC-SC incompatibility is a hard blocker for banking environments — this must be called out clearly in the sandbox README.
**Scale/Scope**: 6 assessment documents + `terraform/environments/sandbox/` (main.tf, variables.tf, versions.tf, terraform.tfvars.example, README.md) + `tests/integration/test_sandbox_environment.py` + 6 GitHub issues + `tasks.md`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. GCP-First Infrastructure | Pass | Sandbox uses GCP-native Agent Identity (GA), Agent Registry, and a standard PSC networking pattern. All resources are GCP-managed. |
| II. Terraform Best Practices | Pass | `sandbox` environment follows the same module/root-module pattern as `dev`/`staging`. New variables validated; backend uses GCS. `terraform validate` required in CI. |
| III. Simplicity Over Abstraction | Pass | Sandbox is deliberately simpler than `dev`/`staging` — it removes VPC-SC, KMS, Shared VPC. Agent Gateway gated by a bool var (not forced). No new abstractions introduced. |
| IV. Meaningful TDD | Pass | Integration test in `tests/integration/test_sandbox_environment.py` validates `terraform plan -json` output (Agent Identity present, vpc-sc module absent). |
| V. Deployability First | Pass | Sandbox is deployable with `terraform apply` from a clean checkout using `my-gcp-project` as the single project. `terraform.tfvars.example` covers all required vars. |
| VI. Python and Bash | Pass | Integration test is Python 3.11 + pytest. No Bash changes. |
| VII. CI & Testing Strategy | Pass | `ci.yml` must be updated to run `terraform validate` on `terraform/environments/sandbox/`. The integration test joins the existing test suite. |

**Result**: All gates pass. No Complexity Tracking entries needed.

### Post-Design Re-check (after Phase 1)

| Principle | Result | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | Pass | All sandbox resources are GCP-native. Agent Gateway activation deferred to a bool var. |
| II. Terraform Best Practices | Pass | Sandbox follows existing module pattern. State in GCS backend. Provider versions pinned. |
| III. Simplicity Over Abstraction | Pass | Sandbox is strictly simpler than dev/staging (fewer modules). Agent Gateway bool var avoids forcing a preview dependency. |
| IV. Meaningful TDD | Pass | `test_sandbox_environment.py` validates the plan output. Tests answer: "would a misconfiguration accidentally enable VPC-SC in sandbox?" |
| V. Deployability First | Pass | Sandbox deploys to a single GCP project. Tested against `my-gcp-project`. `terraform.tfvars.example` documented. |
| VI. Python and Bash | Pass | Integration test is Python 3.11. |
| VII. CI & Testing Strategy | Pass | `ci.yml` extended with sandbox `terraform validate` step. Integration test added. |

No violations introduced.

## Project Structure

### Documentation (this feature)

```text
specs/012-agent-platform-assessment/
├── spec.md              # Feature spec ✅
├── plan.md              # This file ✅
├── research.md          # Phase 0 — assessment + recommendation matrix ✅
├── data-model.md        # Phase 1 — announcement/verdict entity model ✅
├── quickstart.md        # Phase 1 — 20-min reproduction guide ✅
├── contracts/
│   └── agent-platform-interface.md  # Phase 1 — SDK/API surface documented ✅
└── tasks.md             # Phase 2 — /speckit.tasks output (NOT created by /speckit.plan)
```

### Source Code (repository root)

**No source code changes on this branch.** The assessment may recommend changes to the below artifacts, but those land in future branches per the GitHub issues created by this feature:

```text
# New artifacts on this branch (sandbox implementation):
terraform/environments/sandbox/
├── main.tf              # modules: iam, networking, artifact-registry, pattern-b-agent-engine, observability, model-armor
├── variables.tf         # project_id, region, network_name, enable_agent_gateway (default false)
├── versions.tf          # pinned google ~> 6.0
├── terraform.tfvars.example
└── README.md            # sandbox vs banking-grade delta; Agent Gateway activation steps

tests/integration/
└── test_sandbox_environment.py  # terraform plan -json assertions

.github/workflows/
└── ci.yml               # add: terraform validate on sandbox/ environment

# Artifacts evaluated (not modified) on this branch:
scripts/
├── deploy_agent.py        # Evaluated in R1 (SDK compliance) and R2 (Agent Identity)
├── register_agent.py      # Evaluated in R4 (Agent Registry)
├── deregister_agent.py    # Evaluated in R4 (Agent Registry)
└── run_evaluation.py      # Evaluated in R8 (Eval SDK)

src/
└── archetypes/
    └── conversational/    # Evaluated in R5 (Sessions + Memory Bank)

terraform/
└── modules/
    ├── iam/               # Evaluated in R2 (agent-engine-sa removal)
    ├── vpc-sc/            # Evaluated in R9 (Agent Identity principals)
    ├── networking/        # Evaluated in R3 (Agent Gateway)
    └── observability/     # Evaluated in R6 (Agent Observability)

.github/workflows/
├── deploy.yml             # Evaluated in R2 and R4
└── evaluate.yml           # Evaluated in R8
```

**Structure Decision**: Core assessment artefacts under `specs/012-agent-platform-assessment/`. Sandbox implementation under `terraform/environments/sandbox/` and `tests/integration/`. Follow-on feature work (Agent Identity adoption, Agent Registry, Sessions, Eval SDK, VPC-SC update) is deferred to GitHub issues #34–#39.

## Complexity Tracking

> No Constitution Check violations. Section intentionally empty.
