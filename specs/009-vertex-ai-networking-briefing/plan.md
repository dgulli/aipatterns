# Implementation Plan: Vertex AI Networking Technical Briefing

**Branch**: `009-vertex-ai-networking-briefing` | **Date**: 2026-04-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/009-vertex-ai-networking-briefing/spec.md`

## Summary

Create a technical briefing document for a same-day meeting covering reusable Vertex AI networking patterns. Two connectivity vectors: outbound (Model Armor → Gemini inline screening via floor settings) and inbound (Agent Engine via PSC + VPC-SC). Research grounded in existing repo Terraform modules and supplemented by Google developer knowledge APIs for VPC-SC policies, PSC deployment configuration, Model Armor floor settings, and internet egress patterns.

## Technical Context

**Language/Version**: Markdown (CommonMark + Mermaid diagrams)
**Primary Dependencies**: Existing Terraform modules (`networking`, `vpc-sc`, `model-armor`, `pattern-b-agent-engine`, `pattern-c-external`, `cloud-dns`, `iam`); Google developer knowledge APIs for gap-filling
**Storage**: N/A (documentation only)
**Testing**: N/A (briefing document — no code deliverable)
**Target Platform**: Technical review meeting / presentation
**Project Type**: Documentation / briefing
**Performance Goals**: N/A
**Constraints**: Must be ready same-day (2026-04-17)
**Scale/Scope**: Single briefing document with 5 Mermaid architecture diagrams

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Status | Notes |
|-----------|------|--------|-------|
| I. GCP-First | All services GCP | PASS | All patterns are GCP-native (Vertex AI, VPC-SC, PSC, Model Armor, Cloud NAT) |
| II. Terraform Best Practices | IaC for infra | N/A | No new infrastructure; references existing modules only |
| III. Simplicity | Simplest solution | PASS | Single Markdown document deliverable |
| IV. TDD | Tests before code | N/A | No Python code produced |
| V. Deployability | Deployable artifacts | N/A | Documentation only — no deployment |
| VI. Python and Bash | Language constraints | N/A | No code deliverable; gcloud examples in briefing are illustrative |
| VII. CI & Testing | Workflows pass | N/A | No workflow changes |

All gates pass. No violations to justify.

**Post-design re-check**: All gates still pass. No code, infrastructure, or workflow changes introduced.

## Project Structure

### Documentation (this feature)

```text
specs/009-vertex-ai-networking-briefing/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0: Research findings (6 items, R-1 through R-6)
├── quickstart.md        # Phase 1: How to use the briefing
└── briefing.md          # Deliverable: technical briefing document (7 sections, 5 diagrams)
```

### Source Code (repository root)

No source code changes. This feature is documentation-only, referencing existing Terraform modules and scripts:

```text
terraform/modules/
├── model-armor/             # Model Armor template (4 filters) — referenced in Section 1
├── networking/              # PSC subnet + network attachment — referenced in Section 2
├── vpc-sc/                  # VPC-SC perimeter (commented out in dev) — referenced in Section 3
├── pattern-b-agent-engine/  # Agent Engine APIs + IAM — referenced in Section 2
├── pattern-c-external/      # Cloud Run MCP + Cloud Armor — referenced in Section 3
├── cloud-dns/               # Private DNS zone (agents.internal.) — referenced in Section 2
└── iam/                     # Service accounts — referenced in Section 5

scripts/
└── deploy_agent.py          # Agent deployment with PSC interface config — referenced in Section 2

terraform/environments/
└── dev/main.tf              # Module wiring — referenced in Section 5
```

**Structure Decision**: Documentation-only feature. No source tree changes.

## Deliverables

| Artifact | Description |
|----------|-------------|
| `briefing.md` | Technical briefing: 7 sections, 5 Mermaid diagrams, 9-item gap analysis, 6 discussion points |
| `research.md` | Research findings: 6 items (Model Armor inline integration, PSC for Agent Engine, VPC-SC perimeter, internet egress, DNS peering, gap analysis) |
| `quickstart.md` | How to use the briefing document (section map, time estimates, supporting files) |
| `plan.md` | This implementation plan |
| `spec.md` | Feature specification (3 user stories, 7 FRs) |

## Phase 0 Research Summary

| ID | Topic | Decision | Source |
|----|-------|----------|--------|
| R-1 | Model Armor + Vertex AI | Floor settings provide inline `generateContent` screening — zero code change | Google dev knowledge |
| R-2 | PSC for Agent Engine | PSC interface provisioned at deploy time via `psc_interface_config` | Google dev knowledge + repo |
| R-3 | VPC-SC for Agent Engine | `aiplatform.googleapis.com` mandatory; Reasoning Engine SA ingress rule critical | Google dev knowledge |
| R-4 | Internet egress | Proxy VM (RFC 1918) + Cloud NAT required — no default internet path with PSC | Google dev knowledge |
| R-5 | DNS peering | `roles/dns.peer` on Vertex AI SA; config via `dns_peering_configs` at deploy time | Google dev knowledge + repo |
| R-6 | Gap analysis | 9 gaps identified (floor settings, IAM, VPC-SC policies, proxy, firewall, DNS, logging) | Repo audit |

## Complexity Tracking

No constitution violations. No complexity to justify.
