# Implementation Plan: Technical Overview Documentation Update

**Branch**: `022-technical-overview-docs` | **Date**: 2026-04-27 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `/specs/022-technical-overview-docs/spec.md`

## Summary

Update `docs/technical-overview/` to explain the four new platform services shipped in branches
013–021 (Agent Identity, Agent Registry, Agent Gateway, Agent Observability). Three existing
files are edited and one new chapter added. No code changes. All diagrams use Mermaid syntax.

## Technical Context

**Language/Version**: Markdown (CommonMark + Mermaid diagrams)  
**Primary Dependencies**: `technical-writer:technical-writer` skill, `mcp__google-dev-knowledge__answer_query` (already queried in Phase 0)  
**Storage**: Files on disk, committed to `022-technical-overview-docs` branch  
**Testing**: Visual review of Mermaid diagrams; `grep` for broken cross-references  
**Target Platform**: GitHub Markdown renderer  
**Project Type**: Documentation update  
**Performance Goals**: N/A  
**Constraints**: All diagrams must render in GitHub Markdown preview; no ASCII art  
**Scale/Scope**: 4 files edited, 1 file created, 1 README row added

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ Pass | All services described are GCP |
| II. Terraform Best Practices | ✅ Pass | Infra-as-code described accurately |
| III. Simplicity Over Abstraction | ✅ Pass | Docs update only; no new abstractions |
| IV. Meaningful TDD | ✅ N/A | Documentation; no Python written |
| V. Deployability First | ✅ N/A | Documentation only |
| VI. Python and Bash | ✅ N/A | Documentation only |
| VII. CI & Testing Strategy | ✅ Pass | No workflow changes |
| Constitution §Development Workflow — Branch documentation | ✅ Gate | `docs/022-technical-overview-docs.md` must be created before PR |
| Constitution §Development Workflow — Technical overview updates | ✅ This feature IS that update | This branch IS the technical overview update |
| Constitution §Development Workflow — Diagrams | ✅ Gate | All new diagrams must use Mermaid syntax |

**Gates passed.** No violations.

## Project Structure

### Documentation (this feature)

```text
specs/022-technical-overview-docs/
├── plan.md              ← this file
├── spec.md              ← feature spec
├── research.md          ← Phase 0 output (complete)
└── quickstart.md        ← Phase 1 output (content outline per file)
```

### Files to create/edit

```text
docs/technical-overview/
├── 00-introduction.md   ← EDIT: architecture diagram + platform services section
├── 08-security.md       ← EDIT: add Agent Gateway to defence-in-depth diagram
├── 10-platform-services.md  ← CREATE: new chapter, full depth on 4 services
└── README.md            ← EDIT: add row for chapter 10

docs/
└── 022-technical-overview-docs.md  ← CREATE: branch doc (required by constitution)
```

## Phase 0: Research (Complete)

All four services researched via `mcp__google-dev-knowledge__answer_query`. Findings in
`research.md`. Key decisions:

- **Agent Identity**: SPIFFE per-agent identity; replaces `agent-engine-sa` custom SA; GA Nov 2025
- **Agent Registry**: Unified catalog; auto-ingests Reasoning Engines; Bindings enable Gateway + Observability topology
- **Agent Gateway**: Network governance layer; mTLS + DPoP + IAP + Model Armor; two modes (ingress + egress); Private Preview
- **Agent Observability**: OTLP pipeline to Telemetry API; topology + traces + metrics + eval; no code changes to agents needed
- **Composition**: Identity → Registry → Gateway → Observability forms a coherent governance stack

## Phase 1: Design

### File 1: `docs/technical-overview/00-introduction.md`

**Changes:**

1. **Architecture diagram** — update the `graph TB` Mermaid diagram to add:
   - `AgentGW[Agent Gateway<br/>ingress + egress]` node in the Infrastructure Layer
   - `AR_Reg[Agent Registry]` node in the Infrastructure Layer
   - `OBS[Agent Observability<br/>Telemetry API + Cloud Trace]` node in the Infrastructure Layer
   - Edges: Agent Layer → AgentGW → Tool Layer (egress); User Layer → AgentGW → Agent Layer (ingress)
   - Edge: Agent Layer → OBS (OTLP)
   - Edge: AR_Reg → AgentGW (lookup)

2. **"A few things to notice" → "Key platform services"** — rename the section and expand to
   six sub-sections (retain existing 5 bullets as named sub-sections, add two new ones):
   - **Gemini Enterprise is the front door** (existing)
   - **The Conversational archetype is an orchestrator** (existing)
   - **Agent Identity gives every agent its own cryptographic identity** (NEW)
     - What: per-agent SPIFFE identity, X.509 certs rotated every 24h, GA Nov 2025
     - Why: eliminates shared `agent-engine-sa` SA, per-agent least privilege, no long-lived credential
     - Gap: before, all agents shared one SA; one compromise meant all agents compromised
   - **Agent Registry is the platform's source of truth for what exists** (NEW)
     - What: unified catalog; auto-ingests Reasoning Engines; Bindings declare agent→tool relationships
     - Why: unlocks Agent Gateway governance and Observability topology
     - Gap: agent-to-MCP relationships were implicit; no platform-level discoverability or enforcement
   - **Agent Gateway enforces security policy at the network layer** (NEW)
     - What: two modes — ingress (client→agent) and egress (agent→MCP); mTLS + DPoP + IAP + Model Armor
     - Why: moves content safety and identity enforcement out of agent code into platform infrastructure
     - Gap: before, Model Armor was a developer concern; a misconfigured agent could bypass it
   - **Agent Observability gives you distributed traces, not just logs** (NEW)
     - What: OTLP pipeline to Telemetry API; topology map, trace explorer, token metrics, eval data
     - Why: Cloud Logging gives raw events; Observability gives cross-boundary traces and AI-specific metrics
     - Gap: before, debugging required correlating multiple log queries; now one topology view shows it all
   - **The SharePoint MCP server is the bridge to the outside world** (existing)
   - **Everything goes through PSC** (existing)
   - **Model Armor sits in front of every agent** (existing — augment to note Gateway integration)

3. **"How to read this guide"** — add line pointing infrastructure engineers to `10-platform-services.md`

### File 2: `docs/technical-overview/08-security.md`

**Changes:**

1. **Defence-in-depth diagram** — add Agent Gateway as an explicit component:
   - Add `subgraph "Layer 1b: Network governance"` containing:
     - `GW[Agent Gateway<br/>ingress + egress]`
     - `IAP[IAP / Context-Aware Access<br/>mTLS + DPoP]`
   - Add edge: `PSC --> GW --> WIF`

2. **Narrative update** — the "Agent Gateway enforcement model" aside (currently in the Layer 2
   Identity section) should be promoted to its own Layer 1b subsection:
   - Explain the two modes (ingress + egress)
   - Explain DRY_RUN → enforcement upgrade path
   - Reference `docs/019-agent-gateway.md` for the operational procedure

3. **Threat-to-control table** — add two new rows:
   - Agent impersonation / SPIFFE forgery → Identity → Agent Identity mTLS + DPoP
   - Unauthorized tool access (agent calling unapproved MCP server) → Network → Agent Gateway egress + Registry Binding

### File 3: `docs/technical-overview/10-platform-services.md` (NEW)

Full chapter. Sections:

1. **Overview** — the four services form a governance stack: Identity → Registry → Gateway → Observability
2. **Agent Identity** — what/why/gap + Mermaid showing SPIFFE principal format; link to 08-security.md and spec 013
3. **Agent Registry** — what/why/gap + Mermaid showing resource types (Agent, McpServer, Binding, Endpoint) + API; link to 020 docs
4. **Agent Gateway** — what/why/gap + Mermaid showing ingress/egress paths + security controls; DRY_RUN note; link to 019 docs
5. **Agent Observability** — what/why/gap + Mermaid showing OTLP pipeline + what the UI shows; link to 021 docs
6. **How the four compose** — composition diagram showing Identity → Registry → Gateway → Observability
7. **Google Cloud references** — official docs links

### File 4: `docs/technical-overview/02-pattern-b-agent-engine.md`

**Changes (minor):**

1. **Phase 2 / Phase 3 narrative** — add a note after Phase 2 (deploy) explaining that
   Agent Registry automatically ingests the Reasoning Engine once `agentregistry.googleapis.com`
   is enabled (no extra script required). Cross-reference Agent Registry in chapter 10.

2. **"Full deploy pipeline" section** — expand the prose to mention the two additional jobs
   now in `deploy.yml` that run after the three core phases:
   - `create-binding`: creates the Agent Registry Binding linking agent→MCP server
   - `deploy-gateway`: deploys/refreshes Agent Gateway resources (sandbox only)

### File 5: `docs/technical-overview/03-pattern-c-mcp.md`

**Changes (minor):**

1. **The SharePoint connector section** — add a brief paragraph after the three tools
   are described noting that `server.py` calls `configure_otel("sharepoint-mcp-server")`
   at startup (from `otel_setup.py`, added in branch 021). This makes MCP tool calls
   visible as spans in the distributed trace, linking agent-side OTel spans to MCP-side spans.
   Cross-reference `docs/021-agent-observability.md`.

### File 6: `docs/technical-overview/07-cicd-guardrails.md`

**Changes:**

1. **Deploy pipeline diagram** — update the Mermaid `graph LR` to show the full job graph
   as it exists in `deploy.yml` today:
   - Add `CB[create-binding]` job, depending on `deploy-agent` and `register-mcp-server`,
     gated on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`
   - Add `GW[deploy-gateway]` job, depending on `deploy-agent`, sandbox-only

2. **Deploy pipeline prose** — add descriptions of the two new jobs:
   - `create-binding`: calls `scripts/register_binding.py` to create an Agent Registry
     Binding connecting the deployed agent to the MCP server
   - `deploy-gateway`: runs `bash scripts/agent-gateway/deploy.sh` to deploy or refresh
     Agent Gateway resources (sandbox environment only, gated on `vars.SANDBOX_PROJECT_ID`)

3. **deploy-agent step** — note that `--enable-telemetry` is passed unconditionally,
   injecting OTel env vars into the Agent Runtime deploy config.

### File 7: `docs/technical-overview/09-testing.md`

**Changes:**

1. **Contract tests section** — add entries for:
   - `tests/contract/test_register_binding.py` (from branch 020): validates the Binding
     API call shape (`POST /v1alpha/{parent}/bindings`) and 409 conflict handling without
     live GCP credentials
   - `tests/contract/test_sharepoint_otel.py` (from branch 021): validates that
     `configure_otel()` creates an OTLP exporter with the correct endpoint and credentials

2. **Unit tests section** — add entry for:
   - `tests/unit/test_deploy_agent.py` (OTel flag from branch 021): validates that
     `--enable-telemetry` injects the correct three OTel env vars into the deploy config

3. **Integration tests section** — add entry for:
   - `tests/integration/test_sandbox_gateway.py` (from branch 019): validates that the
     Agent Gateway YAML files have the correct structure (network, authz extension, authz
     policy); runs without live GCP credentials

4. **Test-to-module coverage matrix** — add missing rows:
   - `scripts/register_binding` → `tests/contract/test_register_binding.py`
   - `src/connectors/sharepoint/otel_setup` → `tests/contract/test_sharepoint_otel.py`
   - `scripts/deploy_agent` (OTel) → `tests/unit/test_deploy_agent.py`
   - `scripts/agent-gateway` → `tests/integration/test_sandbox_gateway.py`

5. **Terraform modules count** — update "8 modules" to the correct current count (check
   `terraform/modules/` for the actual number).

### File 8: `docs/technical-overview/README.md`

Add row: `| 10 | [Platform services](10-platform-services.md) | The four governance services: Agent Identity, Agent Registry, Agent Gateway, Agent Observability |`

### File 9: `docs/022-technical-overview-docs.md`

Branch documentation file required by the constitution.

## Chapters with no changes needed

| Chapter | Verdict | Reason |
|---------|---------|--------|
| `04-workflow-templates.md` | No change | MCP workflow template uses SSE intentionally (generic template); Pattern C specifics are in chapter 03. All workflow patterns accurate. |
| `05-archetypes.md` | No change | Archetypes unchanged since branch 021; session persistence section already present in chapter 02. |
| `06-interaction-patterns.md` | No change | FastAPI interaction patterns unchanged by branches 013–021. |
| `appendix-glossary.md` | No change | All four new services already have accurate glossary entries (Agent Gateway, Agent Registry, Agent Registry Binding, Agent Identity, OpenTelemetry, OTLP, Telemetry API). |

## Complexity Tracking

No constitution violations. No complexity justification needed.
