---
feature: 012-agent-platform-assessment
title: "Assess Gemini Enterprise Agent Platform announcements against AIPatterns"
branch: 012-agent-platform-assessment
date: 2026-04-24
tracking-id: #32
status: in-progress
---

# Feature Spec: Gemini Enterprise Agent Platform — Assessment & Adoption Plan

## Problem Statement

Google has rebranded and significantly expanded Vertex AI into **Gemini Enterprise Agent Platform** (announced ~April 2026), introducing seven new capabilities across governance, networking, identity, observability, and state management. Several of these features directly overlap with our bespoke implementations — particularly Agent Identity (which may replace our custom service accounts), Agent Gateway (a managed networking layer), Agent Registry (a managed agent/MCP catalog), Sessions + Memory Bank (managed conversation state), and Agent Observability (platform-managed telemetry). Without a structured assessment, the team risks:

- Running deprecated or soon-to-be-deprecated SDK patterns (the `agent_engines` client-based migration broke in SDK v1.112.0).
- Missing significant simplification opportunities (Agent Identity removes the need for `agent-engine-sa` and the Terraform IAM bindings that provision it).
- Investing in features that the platform now provides for free (observability dashboards, session management).
- Adopting features prematurely that conflict with banking-grade constraints (Agent Gateway does not support VPC Service Controls).

## Goals

- G1. Document every new Gemini Enterprise Agent Platform announcement against every existing AIPatterns artifact it could plausibly replace or simplify.
- G2. Produce a prioritised recommendation matrix with explicit `ADOPT | PARTIAL | DEFER | SKIP` verdicts for each announcement.
- G3. Spawn concrete GitHub issues for every actionable recommendation so that implementation work can be scoped and scheduled.
- G4. Identify any breaking changes that affect the current codebase and flag them clearly.

## Non-Goals

- N1. This feature branch does not implement follow-up issues #34 (Agent Identity), #35 (Agent Registry), #36 (Sessions), #37 (Eval SDK) — those are scoped to their own branches.
- N2. This assessment does not evaluate model quality (Gemini 3 Flash, embedding models, etc.) — only platform/infrastructure features.
- N3. The existing `dev` and `staging` environment Terraform is not modified on this branch.

## User Stories

### US1 — Lifecycle scripts: Are they still current?
As a developer, I want to know whether `scripts/deploy_agent.py`, `scripts/register_agent.py`, `scripts/deregister_agent.py`, and `scripts/run_evaluation.py` are still correct against the new platform APIs, and whether any new managed services can simplify them.

**Acceptance criteria**:
- SC-001: `research.md` states whether each script is on the current SDK API or uses a deprecated pattern.
- SC-002: `research.md` states whether each script can be simplified or replaced by a new platform feature with an explicit verdict.

### US2 — Terraform modules: What can the platform now manage?
As a platform engineer, I want to know whether any of the 11 Terraform modules can be simplified or replaced by managed Agent Platform services, and whether any new Terraform resources (e.g., Agent Gateway, Agent Identity IAM) should be added.

**Acceptance criteria**:
- SC-003: `research.md` provides a `ADOPT | PARTIAL | DEFER | SKIP` verdict for each announcement against the 11 Terraform modules.
- SC-004: Verdicts respect the banking-grade non-negotiables (Shared VPC, VPC-SC, Model Armor).

### US3 — Archetypes: Is there managed state to leverage?
As a developer, I want to know whether the Agent Platform's GA Sessions and Memory Bank should be adopted in the conversational archetype.

**Acceptance criteria**:
- SC-005: `research.md` assesses Sessions + Memory Bank adoption against each of the five archetypes with a concrete recommendation.

### US4 — Security posture: Does Agent Identity simplify or complicate?
As a security engineer, I want to understand how Agent Identity (SPIFFE-based, GA) changes the IAM model for deployed agents and whether our VPC-SC perimeter needs updating to include Agent Identity principals.

**Acceptance criteria**:
- SC-006: `research.md` explains the relationship between Agent Identity and our existing `agent-engine-sa` service account and states whether the SA should be removed.
- SC-007: `research.md` states whether Agent Identity SPIFFE principals should be added to the VPC-SC ingress/egress rules.

### US5 — Produce actionable GitHub issues
As a tech lead, I want a set of GitHub issues filed against this repo that cover each accepted recommendation, so the team can schedule and implement the improvements.

**Acceptance criteria**:
- SC-008: At least one GitHub issue exists for each `ADOPT` or `PARTIAL` recommendation, with sufficient detail to scope the work.
- SC-009: Each issue references `specs/012-agent-platform-assessment/research.md` as the evidence base.

### US6 — Sandbox environment: Agent Identity + Agent Gateway pattern without VPC-SC

As a solutions architect, I want a working `terraform/environments/sandbox/` environment that showcases Agent Identity (GA) and provides a ready-to-extend foundation for Agent Gateway, using the existing module library but without the VPC-SC perimeter, so that:
- Non-regulated workloads have a simpler starting point than `dev`/`staging`.
- We can test and demonstrate Agent Identity and Agent Gateway features without VPC-SC overhead.
- Regulated FSI teams can reference the sandbox diff to understand exactly what VPC-SC and Shared VPC add on top of the base pattern.

**Acceptance criteria**:
- SC-010: `terraform/environments/sandbox/` provisions a valid agent runtime environment (`terraform validate` and `terraform plan` pass) using: `iam` (without `agent-engine-sa`), `networking` (single-project mode), `artifact-registry`, `pattern-b-agent-engine`, `observability`, `model-armor`. The sandbox README documents that `identity_type = AGENT_IDENTITY` must be set at deploy time in `scripts/deploy_agent.py` (implemented in issue #34); this is a Python SDK flag, not a Terraform variable.
- SC-011: `sandbox` explicitly excludes `vpc-sc`, `kms`, `secure-web-proxy`, and `host_project_id` (no Shared VPC). This exclusion is documented in a module-level comment.
- SC-012: A `README.md` in the sandbox environment directory documents the difference between sandbox and banking-grade (`dev`/`staging`) and lists the Agent Gateway activation steps for when Private Preview access is granted.
- SC-013: `terraform validate` passes on the sandbox environment in CI.
- SC-014: An integration test in `tests/integration/test_sandbox_environment.py` runs `terraform plan -json` and asserts: `module.vpc_sc` is absent, `module.pattern_b` is present, `module.model_armor` is present, and no `agent_gateway` resource appears when `enable_agent_gateway=false`.

## Functional Requirements

| ID | Requirement | User Story |
|----|-------------|------------|
| FR-001 | Assessment covers all seven new Agent Platform feature areas: Agent Identity, Agent Gateway, Agent Registry, Sessions/Memory Bank, Agent Observability, Agent Runtime improvements, Eval SDK | US1–US4 |
| FR-002 | Each verdict is justified with a specific claim about the repo artifact it affects | US1–US4 |
| FR-003 | Breaking SDK changes (v1.112.0 `agent_engines` refactor) are identified and our current compliance assessed | US1 |
| FR-004 | Agent Gateway is assessed against VPC-SC compatibility — a key constraint for regulated FSI deployments | US2 |
| FR-005 | VPC-SC ingress/egress rule update for Agent Identity SPIFFE principals is assessed | US4 |
| FR-006 | Sessions/Memory Bank adoption is assessed per archetype | US3 |
| FR-007 | GitHub issues are created for all `ADOPT` or `PARTIAL` recommendations | US5 |
| FR-008 | `terraform/environments/sandbox/` is created using existing modules without VPC-SC | US6 |
| FR-009 | Sandbox README documents that `identity_type = AGENT_IDENTITY` must be set at deploy time in `scripts/deploy_agent.py` (Python SDK flag, not Terraform variable); cross-references issue #34 | US6 |
| FR-010 | Sandbox README documents the delta from banking-grade environments and the Agent Gateway activation path | US6 |
| FR-011 | Integration test validates sandbox `terraform plan` output: `module.vpc_sc` absent, `module.pattern_b` and `module.model_armor` present, no `agent_gateway` resource when `enable_agent_gateway=false` | US6 |

## Constraints

- Assessment documents (research.md etc.) are complete before implementation work begins (US6 depends on US1–US4 findings).
- The new `sandbox` environment MUST NOT modify existing `dev` or `staging` environments.
- All assessments must respect banking-grade non-negotiables: Shared VPC (feature 010), VPC-SC perimeter, Model Armor floor settings — the sandbox explicitly documents where it deviates.
- Pre-GA features (Agent Gateway — Private Preview) must not be in any `required` resource path in the sandbox Terraform; they are gated by a boolean variable defaulting to `false`.
- The assessment itself is time-boxed: aim for a 4000-word `research.md`, not exhaustive coverage of every API endpoint.
