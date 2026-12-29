# Feature Specification: Agent Registry Auto-Registration and Binding

**Feature Branch**: `020-agent-registry`  
**Created**: 2026-04-25  
**Status**: Draft  
**Input**: GitHub issue #49 — wire Agent Registry automatic registration for Agent Engine deployments

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Agent Runtime visible in Agent Registry (Priority: P1)

When `agentregistry.googleapis.com` is enabled in Terraform, our Vertex AI Agent Runtime (Reasoning Engine) deployments are automatically ingested by Agent Registry without any additional SDK calls. A developer can verify the agent exists in the registry using `gcloud alpha agent-registry agents list`.

**Why this priority**: Foundational for Agent Gateway governance (issue #48) and Agent Observability topology (issue #50). Without the agent in the registry, neither feature can function.

**Independent Test**: Run `gcloud alpha agent-registry agents list --project=my-gcp-project --location=australia-southeast1` and confirm the deployed Reasoning Engine appears as an agent resource.

**Acceptance Scenarios**:

1. **Given** `agentregistry.googleapis.com` API is enabled and an Agent Runtime deployment exists, **When** listing Agent Registry agents, **Then** the Reasoning Engine appears with its URN `urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER:locations:REGION:reasoningEngines:AGENT_ID`
2. **Given** API is enabled, **When** `terraform plan` is run, **Then** only `google_project_service` for `agentregistry.googleapis.com` is added with no other changes
3. **Given** API not yet enabled, **When** `gcloud alpha agent-registry agents list` is run, **Then** it returns an API not enabled error (confirming the API controls registration)

---

### User Story 2 — Agent→MCP server Binding created post-deploy (Priority: P2)

After the Agent Runtime and MCP server are both registered in Agent Registry, a Binding resource is created that formally connects the foundational agent (source) to the Pattern C MCP server (target, already registered from issue #35). The binding is created via a new `scripts/register_binding.py` script called from `deploy.yml`.

**Why this priority**: Bindings are required for Agent Gateway egress governance (issue #48) and for the topology view in Agent Observability (issue #50). Without bindings, the relationship between agent and MCP server is invisible to platform governance.

**Independent Test**: Run `uv run pytest tests/contract/test_register_binding.py -v` (no live GCP required) — 3 contract tests validate the binding payload shape per Agent Registry v1alpha REST API.

**Acceptance Scenarios**:

1. **Given** agent and MCP server are both registered, **When** `scripts/register_binding.py` is called with correct args, **Then** it calls `POST /v1alpha/projects/P/locations/L/bindings` with source identifier (agent URN) and target identifier (MCP server URN)
2. **Given** a binding already exists (409 Conflict), **When** the script is called again, **Then** it skips gracefully and exits 0
3. **Given** missing required args, **When** the script is called, **Then** argparse exits non-zero with a descriptive error
4. **Given** binding is created, **When** `gcloud alpha agent-registry bindings list` is run, **Then** the binding appears connecting the agent to the MCP server

---

### Edge Cases

- What if the Agent Registry API is enabled but the existing Reasoning Engine was deployed before API enablement? (auto-registration may not be retroactive — verify and document)
- What if the MCP server URN is not yet known at the time the binding is created? (Binding creation must run after `register-mcp-server` job in `deploy.yml`)
- What if Agent Registry is unavailable? (script exits non-zero; deploy pipeline surfaces the error)
- VPC-SC: Agent Registry does not have VPC-SC incompatibility, so it works in `dev`, `staging`, and `sandbox`

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Terraform MUST enable `agentregistry.googleapis.com` API in all three environments (`dev`, `staging`, `sandbox`)
- **FR-002**: The CI pipeline service account MUST have `roles/agentregistry.admin` (upgrade from current `roles/agentregistry.editor`) to create Binding resources
- **FR-003**: `scripts/register_binding.py` MUST call `POST /v1alpha/{parent}/bindings` with `sourceIdentifier` (agent URN) and `targetIdentifier` (MCP server URN) per Agent Registry v1alpha REST API
- **FR-004**: `register_binding.py` MUST handle 409 Conflict gracefully (binding already exists — skip and succeed)
- **FR-005**: The `create-binding` job MUST be added to `deploy.yml`, gated on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''` and run after both `deploy-agent` and `register-mcp-server` jobs; a code comment MUST explain that `MCP_SERVER_URN` is the Agent Registry URN (`urn:mcp:...`) obtained after initial MCP server registration
- **FR-006**: Contract tests MUST validate the binding API call shape without live GCP credentials
- **FR-007**: `register_binding.py` MUST accept `--agent-urn`, `--mcp-server-urn`, `--project-id`, `--location` arguments

### Key Entities

- **Agent Registry Agent**: Read-only resource auto-created from Reasoning Engine deployment. URN: `urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER:locations:REGION:reasoningEngines:AGENT_ID`
- **Agent Registry McpServer**: Already registered from issue #35. Has a URN in format `urn:mcp:...`
- **Binding**: Writable resource connecting source agent URN to target MCP server URN. Resource path: `projects/P/locations/L/bindings/BINDING_ID`

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `gcloud alpha agent-registry agents list` returns the deployed Reasoning Engine within 5 minutes of API enablement
- **SC-002**: `uv run pytest tests/contract/test_register_binding.py -v` passes (3 tests, no live GCP required)
- **SC-003**: `uv run python scripts/register_binding.py --help` shows all required flags
- **SC-004**: `gcloud alpha agent-registry bindings list` shows binding connecting foundational agent to Pattern C MCP server after `deploy.yml` runs
- **SC-005**: `ci.yml` pipeline passes with no regressions

## Assumptions

- Agent Registry API auto-registers Reasoning Engines deployed before API enablement (may require a re-deploy trigger — to be verified in research)
- MCP server Agent Registry URN is accessible from the output of `register_mcp_server.py` or derivable from the registered service name
- Bindings aren't supported in `us` and `eu` multi-region locations — `australia-southeast1` and `global` are both supported
- `roles/agentregistry.editor` is sufficient to create Services but NOT Bindings; `roles/agentregistry.admin` is required for Binding management
