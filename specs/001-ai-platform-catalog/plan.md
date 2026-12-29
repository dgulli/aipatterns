# Implementation Plan: AI Platform & Catalog

**Branch**: `001-ai-platform-catalog` | **Date**: 2026-03-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-ai-platform-catalog/spec.md`

## Summary

Build the foundational AI Platform (Pattern B — Agent Engine + PSC +
Cloud DNS, CI/CD guardrails, agent registration) and AI Catalog
(Pattern C — MCP/SharePoint, 5 workflow templates, 5 archetypes,
RAG patterns, UI/headless interaction patterns). All infrastructure
via Terraform targeting GCP `australia-southeast1`. Agent code in
Python using ADK. Deployment automation via GitHub Actions (portable to GitLab CI later).

## Technical Context

**Language/Version**: Python >= 3.11, Bash, HCL (Terraform)
**Package Manager**: uv (pyproject.toml + uv.lock)
**Primary Dependencies**: google-adk, google-cloud-aiplatform[agent_engines,adk],
  google-cloud-modelarmor, a2a-sdk, fastmcp, vertexai
**Storage**: GCS (Terraform state, agent artifacts), Vertex AI Search
  (RAG data stores)
**Testing**: pytest (unit, integration, evaluation), terraform validate
**Target Platform**: GCP — Vertex AI Agent Engine, Cloud Run, Cloud DNS
**Project Type**: Infrastructure modules + Python agent catalog
**Performance Goals**: Agent response < 30s p95, terraform plan < 60s
**Constraints**: australia-southeast1/2 regions, non-production only,
  Shared VPC provided by customer
**Scale/Scope**: ~15 Terraform modules, ~12 Python packages, 5
  archetypes, 5 workflow templates, 2 interaction patterns

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ PASS | All services are GCP. Default region: australia-southeast1 |
| II. Terraform Best Practices | ✅ PASS | All infra via Terraform modules. Agent deploy via Python (no TF resource available) — justified |
| III. Simplicity Over Abstraction | ✅ PASS | Flat module structure, no meta-abstractions |
| IV. Meaningful TDD | ✅ PASS | Evaluation framework tests real agent behavior, not mocks |
| V. Deployability First | ✅ PASS | Every artifact deployable via CI. Quickstart documented |
| VI. Python and Bash | ✅ PASS | Python for agents/scripts, Bash for CI glue, HCL for infra |

**Post-design re-check**: Agent Engine deployment cannot use Terraform
directly (no `google_vertex_ai_reasoning_engine` resource). This is a
justified exception — Python SDK is the official deployment method for
CI/CD. Documented in research.md.

## Project Structure

### Documentation (this feature)

```text
specs/001-ai-platform-catalog/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── agent-registration-api.md
│   ├── agent-engine-deploy-api.md
│   └── model-armor-api.md
└── tasks.md             # Phase 2 output (via /speckit.tasks)
```

### Source Code (repository root)

```text
terraform/
├── modules/
│   ├── pattern-b-agent-engine/   # Agent Engine + PSC + DNS
│   ├── pattern-c-external/       # Cloud Run MCP + connectors
│   ├── model-armor/              # Model Armor templates
│   ├── networking/               # PSC subnet, network attachment
│   ├── iam/                      # Service accounts, role bindings
│   ├── artifact-registry/        # Container image repos
│   ├── cloud-dns/                # DNS zones and records
│   └── observability/            # Cloud Logging, OpenTelemetry
├── environments/
│   ├── dev/
│   │   ├── main.tf
│   │   ├── variables.tf
│   │   ├── outputs.tf
│   │   └── terraform.tfvars.example
│   └── staging/
│       └── (same structure)
└── backend.tf.example            # GCS backend config

pyproject.toml                    # Root: shared deps, workspace config
uv.lock                           # Lockfile (committed, reproducible)

docs/
└── tdd.md                        # Technical Design Document (living, mandatory)

src/
├── agent_registration/           # Python: register agents w/ Gemini Enterprise
│   ├── register.py
│   └── deregister.py
├── evaluation/                   # Agent evaluation framework
│   ├── runner.py
│   ├── criteria.py
│   └── test_cases/               # YAML test case definitions
├── connectors/
│   └── sharepoint/               # SharePoint MCP server
│       ├── server.py
│       ├── pyproject.toml        # Connector-specific deps (uv workspace member)
│       └── Dockerfile
├── workflows/
│   ├── sequential/               # Sequential ADK workflow
│   │   └── agent.py
│   ├── loop/                     # Loop ADK workflow
│   │   └── agent.py
│   ├── parallel/                 # Parallel ADK workflow
│   │   └── agent.py
│   ├── multi_agent/              # Multi-Agent A2A workflow
│   │   └── agent.py
│   ├── mcp/                      # MCP integration workflow
│   │   └── agent.py
│   └── core/                     # Shared: session mgmt, API tools
│       ├── session.py
│       └── tools.py
├── archetypes/
│   ├── drafting/                 # Sequential + SharePoint
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   └── pyproject.toml        # Archetype-specific deps
│   ├── research/                 # Parallel + Loop + Search Grounding
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   └── pyproject.toml
│   ├── foundational/             # Sequential + API tools
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   └── pyproject.toml
│   ├── conversational/           # Multi-Agent A2A + MCP
│   │   ├── agent.py
│   │   ├── prompt.py
│   │   └── pyproject.toml
│   └── verification/             # Loop + OCR + API tools
│       ├── agent.py
│       ├── prompt.py
│       └── pyproject.toml
├── integrations/
│   ├── generic_ui/               # User-present pattern
│   │   ├── app.py                # FastAPI service
│   │   ├── pyproject.toml
│   │   └── Dockerfile
│   └── headless/                 # Service-to-agent pattern
│       ├── handler.py            # Cloud Run function
│       ├── pyproject.toml
│       └── Dockerfile
└── rag/
    ├── vertex_ai_search.py       # Vertex AI Search Grounding
    └── google_search.py          # Google Search Grounding

scripts/
├── deploy_agent.py               # Deploy agent to Agent Engine
├── register_agent.py             # Register agent with Gemini Enterprise
├── run_evaluation.py             # Run agent evaluation suite
└── ci/
    ├── lint.sh                   # Ruff + shellcheck + terraform validate
    ├── test.sh                   # pytest runner
    ├── security_scan.sh          # Model Armor + pattern verification
    ├── deploy.sh                 # Terraform apply + agent deploy
    └── register.sh               # Agent registration

.github/
├── workflows/
│   ├── ci.yml                    # Main CI pipeline (lint, test, security)
│   ├── deploy.yml                # Infra + agent deploy + register
│   └── evaluate.yml              # Agent evaluation suite
└── actions/
    └── guardrails/
        ├── pattern_verifier.py   # Check approved patterns used
        └── model_armor_check.py  # CI Model Armor integration

tests/
├── integration/
│   ├── test_terraform_validate.py
│   ├── test_agent_deploy.py
│   └── test_mcp_connector.py
├── contract/
│   ├── test_registration_api.py
│   └── test_model_armor_api.py
└── evaluation/
    ├── test_foundational.py
    ├── test_research.py
    ├── test_drafting.py
    ├── test_conversational.py
    └── test_verification.py
```

**Structure Decision**: Multi-directory layout at repo root separating
`terraform/`, `src/`, `scripts/`, `.github/`, and `tests/`. This
reflects the mixed IaC + Python + CI nature of the project. Each
archetype/workflow is a self-contained package deployable to Agent
Engine independently.

## Out of Scope (Process / Advisory Items)

These governance and organizational items are outside the codebase:

| Item | Type | Action |
|------|------|--------|
| Organizational OKR / KPI workshops | Governance | Out of scope — not code |
| Domain-specific business use-case agents | Application | Built by product teams on top of archetypes |
| Organizational program governance | Process | Out of scope — not code |
| Cross-Cloud Interconnect (CCI) backbone design | Network architecture | Enterprise prerequisite |
| Pre-existing enterprise VPC/KMS/hybrid networking | Platform-owned | Prerequisite |
| TDD document | Living markdown doc (`docs/tdd.md`) | Updated alongside code — IN scope |

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Agent deploy via Python SDK not Terraform | TF resource exists (`google_vertex_ai_reasoning_engine`) but requires pickle/GCS staging | "Deploy from source files" via SDK is better for CI/CD — no GCS bucket needed, direct source upload |
| GitHub Actions instead of Cloud Build | Keeps CI platform-agnostic and portable to enterprise GitLab CI | Cloud Build ties pipelines to a single CI runner; GitHub Actions + shared `scripts/ci/` ports cleanly to GitLab CI |
