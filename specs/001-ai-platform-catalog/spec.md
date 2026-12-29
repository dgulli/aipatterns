# Feature Specification: AI Platform & Catalog

**Feature Branch**: `001-ai-platform-catalog`
**Created**: 2026-03-27
**Status**: Draft
**Input**: Initial reference architecture scope for regulated Financial Services (FSI) AI Platform & Catalog

## Scope Analysis

This spec covers the **code and documentation deliverables** for the
regulated FSI AI Platform & Catalog reference architecture. Process-only
and governance-workshop items are flagged as out-of-scope.

### In Scope (Code & Documentation)

**Layer 1 — AI Platform:**
- Terraform modules for Pattern B (Agent Engine + PSC + Cloud DNS)
- CI/CD pipeline with automated guardrails (linting, Model Armor,
  pattern verification, ADK version validation)
- Python agent registration code (Discovery Engine API → Gemini Enterprise)
- GitHub Actions pipeline for end-to-end deploy + register flow
- Agent evaluation/testing framework (expected vs actual output)
- Model Armor configuration for prompt/response sanitization
- Observability patterns (Cloud Logging + OpenTelemetry integration)

**Layer 2 — AI Catalog:**
- Pattern C Terraform modules + Python (External Interactions / MCP / SharePoint)
- MCP server deployment patterns (network topology, auth, security)
- RAG patterns (Vertex AI Search Grounding + Google Search Grounding)
- 5 AI Workflow templates: Sequential, Loop, Parallel, Multi-Agent (A2A), MCP
- Generic UI pattern (user-present, session/artifact management)
- Headless Interactions pattern (service-to-agent, sync + async)
- 5 AI Archetypes: Drafting, Research, Foundational, Conversational, Verification

### Out of Scope (Process / Advisory)

| Item | Reason |
|------|--------|
| Organizational OKR / KPI workshops | Governance process, not code |
| Domain-specific business use-case agents | Built by product teams on top of the archetypes |
| Organizational program governance | Non-code governance process |
| Cross-Cloud Interconnect (CCI) design | Organization-provided network backbone |
| Pre-existing enterprise infra (Shared VPC, KMS, hybrid networking) | Platform-team owned |
| ~~TDD document authoring~~ | **Moved in-scope** — living doc at `docs/tdd.md`, updated alongside code per constitution v1.3.0 |

## User Scenarios & Testing

### User Story 1 - Deploy an ADK Agent to Agent Engine (Priority: P1)

A platform engineer uses Terraform modules to deploy an ADK-based agent
to Vertex AI Agent Engine with PSC networking and Cloud DNS, then
registers it with Gemini Enterprise via an automated pipeline.

**Why this priority**: This is the foundational "Pattern B" that all
archetypes and workflows depend on. Nothing else works without it.

**Independent Test**: `terraform plan` succeeds against a non-prod
project; `terraform apply` creates the Agent Engine resources;
registration script returns success and agent appears in Gemini
Enterprise UI.

**Acceptance Scenarios**:

1. **Given** a valid ADK agent codebase and GCP project, **When** the
   engineer runs `terraform apply` with the Pattern B module, **Then**
   the agent is deployed to Agent Engine with PSC endpoint and DNS
   record.
2. **Given** a deployed Pattern B agent, **When** the CI pipeline
   runs the registration step, **Then** the agent is registered in
   Gemini Enterprise and accessible to qualified users.

---

### User Story 2 - Connect External Data via Pattern C (Priority: P2)

A developer deploys an MCP-based connector (e.g., SharePoint) using
Terraform and Python, enabling agents to access external data while
respecting access control policies.

**Why this priority**: External interactions are the second pattern
required — agents need data from outside GCP.

**Independent Test**: MCP server deploys to Cloud Run; agent can
retrieve SharePoint data via MCP with correct auth (WIF + Entra ID).

**Acceptance Scenarios**:

1. **Given** SharePoint credentials via WIF, **When** the Pattern C
   module is applied, **Then** an MCP server is deployed that can
   fetch SharePoint content.
2. **Given** a deployed MCP server, **When** an agent queries it,
   **Then** responses respect SharePoint access control policies.

---

### User Story 3 - Use AI Workflow Templates (Priority: P3)

A developer selects a workflow template (Sequential, Loop, Parallel,
Multi-Agent, or MCP integration) and deploys it as a working agent.

**Why this priority**: Workflows are building blocks for archetypes.

**Independent Test**: Each workflow template can be deployed
independently to Agent Engine and responds to test inputs.

**Acceptance Scenarios**:

1. **Given** the Sequential workflow template, **When** deployed with
   sample tools, **Then** it executes steps in order and returns output.
2. **Given** the Parallel workflow template, **When** deployed with
   multiple tool calls, **Then** tools execute concurrently and results
   are aggregated.

---

### User Story 4 - Deploy AI Archetypes (Priority: P4)

A developer deploys one of the five archetypes (Drafting, Research,
Foundational, Conversational, Verification) as a complete agent with
prompt + tools + workflow, registered in Gemini Enterprise.

**Why this priority**: Archetypes are the highest-value deliverable
but depend on patterns and workflows being in place.

**Independent Test**: Each archetype deploys via `terraform apply`,
registers in Gemini Enterprise, and responds to domain-appropriate
test inputs.

**Acceptance Scenarios**:

1. **Given** the Research archetype code, **When** deployed, **Then**
   it uses Vertex AI Search + Google Search Grounding to produce a
   research summary.
2. **Given** the Conversational archetype, **When** a user interacts
   via Gemini Enterprise, **Then** it routes to sub-agents via A2A
   and returns consolidated results.

---

### User Story 5 - Run CI Pipeline with Guardrails (Priority: P2)

A developer pushes agent code and the CI pipeline automatically runs
pattern verification, security scans, Model Armor checks, linting,
and agent evaluation tests.

**Why this priority**: Guardrails are critical for safe promotion to
production; needed alongside Pattern B.

**Independent Test**: Push a sample agent; pipeline runs all checks;
passing code merges, failing code is blocked.

**Acceptance Scenarios**:

1. **Given** a CI pipeline with guardrails configured, **When** a
   developer pushes code using an unapproved pattern, **Then** the
   AI Pattern Verification check fails and the pipeline is blocked.
2. **Given** agent code that passes all checks, **When** the pipeline
   completes, **Then** the agent is deployed and registered
   automatically.

---

### User Story 6 - Interact with Agents as Tools (Priority: P3)

A developer uses the Generic UI or Headless pattern to integrate an
ADK agent into a traditional application, managing sessions and
artifacts via the ADK API.

**Why this priority**: Extends agent utility beyond Gemini Enterprise
to custom applications.

**Independent Test**: Generic UI authenticates a user, creates a
session, sends a message, and receives a response. Headless service
calls agent API and handles both sync and async responses.

**Acceptance Scenarios**:

1. **Given** the Generic UI pattern deployed, **When** a user
   authenticates and sends a query, **Then** the UI creates a session,
   invokes the agent, and displays the response.
2. **Given** the Headless pattern, **When** a Cloud Run function
   triggers a long-running agent task, **Then** it receives an async
   callback with the result.

### Edge Cases

- What happens when Agent Engine is not allow-listed in the target region?
- How does the system handle SharePoint OAuth token expiry mid-session?
- What if Model Armor blocks a legitimate prompt (false positive)?
- How does A2A handle agent-to-agent auth across different GCP projects?

## Requirements

### Functional Requirements

- **FR-001**: System MUST deploy ADK agents to Vertex AI Agent Engine
  via Terraform with PSC and Cloud DNS.
- **FR-002**: System MUST register deployed agents with Gemini
  Enterprise via the Discovery Engine API.
- **FR-003**: System MUST deploy MCP servers for external data access
  (SharePoint as reference implementation).
- **FR-004**: System MUST provide 5 reusable ADK workflow templates
  (Sequential, Loop, Parallel, Multi-Agent, MCP).
- **FR-005**: System MUST provide 5 AI Archetype implementations
  (Drafting, Research, Foundational, Conversational, Verification).
- **FR-006**: CI pipeline MUST include automated pattern verification,
  security scans, Model Armor checks, and agent evaluation.
- **FR-007**: System MUST support both user-present (Generic UI) and
  headless agent interaction patterns.
- **FR-008**: All Terraform modules MUST target `australia-southeast1`
  as default region.
- **FR-009**: System MUST implement RAG patterns using Vertex AI Search
  Grounding and Google Search Grounding.
- **FR-010**: Agent evaluation framework MUST test expected output
  against consistent input as part of CI.

### Key Entities

- **Agent**: ADK-based agent code + prompt + tools, deployable to Agent Engine
- **Pattern**: Reusable Terraform + Python template (Pattern B, Pattern C)
- **Workflow**: ADK workflow type (Sequential, Loop, Parallel, Multi-Agent, MCP)
- **Archetype**: Specific combination of prompt + tools + workflow
- **MCP Server**: External data connector deployed to Cloud Run
- **Guardrail**: CI check (pattern verification, security, Model Armor, eval)

## Success Criteria

### Measurable Outcomes

- **SC-001**: All Terraform modules pass `terraform validate` and
  `terraform plan` without errors.
- **SC-002**: Pattern B module successfully deploys an agent to Agent
  Engine in a non-prod GCP project.
- **SC-003**: Agent registration script creates a visible agent in
  Gemini Enterprise UI.
- **SC-004**: All 5 workflow templates deploy and respond to test inputs.
- **SC-005**: All 5 archetypes deploy and produce domain-appropriate outputs.
- **SC-006**: CI pipeline catches known-bad patterns and blocks the build.
- **SC-007**: MCP connector retrieves SharePoint data respecting ACLs.

## Assumptions

- Agent Runtime / Vertex AI APIs are enabled in the target GCP project.
- Enterprise environments provide Shared VPC, KMS, Secret Manager, and WIF as pre-existing baseline infrastructure.
- Agent code is ADK-compatible and stateless.
- SharePoint is on Office 365 with Entra ID for WIF.
- GitHub Actions is the primary CI/CD runner, mirrored to GitLab CI via shared scripts in `scripts/ci/`.
- Sample code targets non-production environments by default.
- Python interfaces with standard Google Cloud APIs only.
