# Implementation Plan: Pattern C MCP Server — Agent Registry Registration

**Branch**: `014-pattern-c-mcp-registration` | **Date**: 2026-04-25 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `specs/014-pattern-c-mcp-registration/spec.md`

## Summary

Register the Pattern C Cloud Run MCP server in Agent Registry (Public Preview) after deploy.
Adds API enablement in Terraform, `roles/agentregistry.editor` IAM grant, a new
`scripts/register_mcp_server.py` script that POSTs a `Service` resource to the
`agentregistry.googleapis.com/v1alpha` REST API, and a conditional `register-mcp-server`
job in `deploy.yml`.

## Technical Context

**Language/Version**: Python 3.11, HCL (Terraform ≥ 1.5), Bash  
**Primary Dependencies**: `httpx` (already in pyproject.toml), `google-auth` (already installed), `hashicorp/google ~> 6.0`  
**Storage**: N/A  
**Testing**: pytest  
**Target Platform**: Linux (CI), GCP (deploy targets: dev, staging)  
**Project Type**: Script + IaC  
**Performance Goals**: N/A (single registration call per deploy)  
**Constraints**: Agent Registry API is `v1alpha` (Public Preview); pin version in URL; `displayName` max 63 chars  
**Scale/Scope**: One MCP server registration per environment per deploy

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ PASS | Uses GCP Agent Registry |
| II. Terraform Best Practices | ✅ PASS | API enablement + IAM via Terraform modules |
| III. Simplicity Over Abstraction | ✅ PASS | Single script, no new abstractions; mirrors existing `register_agent.py` |
| IV. Meaningful TDD (NON-NEGOTIABLE) | ✅ PASS | Contract test for payload builder written RED before implementation |
| V. Deployability First | ✅ PASS | CI workflow step wires registration into deploy pipeline |
| VI. Python and Bash | ✅ PASS | Python for script; Bash for any glue |
| VII. CI & Testing Strategy | ✅ PASS | Contract test in `tests/contract/`; workflow conditional guards failure |

**No violations.** Proceed.

## Project Structure

### Documentation (this feature)

```text
specs/014-pattern-c-mcp-registration/
├── plan.md              # This file
├── spec.md              # Feature spec
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   └── agent_registry_api.md
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
scripts/
└── register_mcp_server.py      # new

terraform/
├── modules/
│   └── iam/
│       └── main.tf             # + ci_agent_registry_editor IAM binding
└── environments/
    ├── dev/
    │   └── main.tf             # + google_project_service "agent_registry"
    └── staging/
        └── main.tf             # + google_project_service "agent_registry"

.github/workflows/
└── deploy.yml                  # + register-mcp-server job

tests/
└── contract/
    └── test_mcp_server_registration_api.py   # new (TDD: RED first)
```

**Structure Decision**: Single-project layout following existing script and contract test patterns.
No new directories — `scripts/`, `tests/contract/`, and the Terraform environments already exist.

## Complexity Tracking

No complexity violations. This feature:
- Adds one Python script following the existing `register_agent.py` pattern
- Adds one Terraform resource to an existing module
- Adds two Terraform resources to two existing environment files
- Adds one job to an existing workflow
