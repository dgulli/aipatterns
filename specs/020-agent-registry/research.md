# Research: Agent Registry Auto-Registration and Binding

**Branch**: `020-agent-registry` | **Date**: 2026-04-25

## Decision 1: Auto-registration mechanism

**Decision**: Enabling `agentregistry.googleapis.com` is sufficient to trigger automatic registration of Vertex AI Agent Engine (Reasoning Engine) deployments. No SDK code changes needed.

**Rationale**: The Agent Registry docs confirm: "Agents deployed using the SDK are registered without additional configuration." The registry automatically synchronizes changes when you update or delete the agent in Agent Engine.

**Alternatives considered**: Manual registration via `create_service()` API call — rejected because automatic registration is simpler and keeps the registry in sync with the actual deployment state.

**Caveat**: If the Reasoning Engine was deployed *before* the API was enabled, re-running the deploy script (updating the agent) will trigger registration. Documenting this in the quickstart.

## Decision 2: IAM role upgrade for CI pipeline SA

**Decision**: Upgrade CI pipeline SA from `roles/agentregistry.editor` to `roles/agentregistry.admin`.

**Rationale**: The docs state creating/updating/deleting Bindings requires `roles/agentregistry.admin`. `roles/agentregistry.editor` is sufficient only for Service resources (manual registration). Bindings are a separate RBAC concern.

**Alternatives considered**: Creating a custom role with only binding permissions — rejected per constitution §III (Simplicity Over Abstraction; no hypothetical future need for finer granularity).

## Decision 3: Binding creation approach

**Decision**: Use the Agent Registry REST API v1alpha `POST /v1alpha/{parent}/bindings` via `httpx`, following the same pattern as `register_mcp_server.py`. Script is `scripts/register_binding.py`.

**Rationale**: The gcloud CLI approach (`gcloud alpha agent-registry bindings create`) requires an `alpha` component and is less portable in CI. Using the REST API directly (same as existing `register_mcp_server.py`) is consistent with the codebase pattern.

**Alternatives considered**: `gcloud alpha agent-registry bindings create` — rejected for CI portability; REST API approach aligns with existing pattern.

**Binding REST API endpoint**: `POST https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/bindings`

**Binding REST request body**:
```json
{
  "displayName": "Foundational Agent → Pattern C MCP Server",
  "description": "Agent Runtime → MCP server tool access binding",
  "sourceIdentifier": "urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER:locations:REGION:reasoningEngines:AGENT_ID",
  "targetIdentifier": "urn:mcp:..."
}
```

## Decision 4: Location

**Decision**: Use `australia-southeast1` as the default regional location for binding registrations to match the repo's primary deployment region (configurable via `--location`).

**Note**: Bindings are NOT supported in `us` and `eu` multi-region locations. `australia-southeast1` and `global` are both supported.

## Decision 5: URN sourcing in deploy.yml

**Decision**: The agent URN must be constructed from the `resource_name` output of the `deploy-agent` job. The MCP server URN must be retrieved via `GET /v1alpha/projects/P/locations/L/mcpServers` after `register-mcp-server` runs, or by listing services and finding the registered one.

**Implementation**: `register_binding.py` will accept `--agent-resource-name` (full Reasoning Engine resource path) and `--mcp-server-name` (Agent Registry service name), and will look up the URNs from the API before creating the binding.

## Decision 6: Retroactive registration of existing Reasoning Engines

**Research finding**: The docs state registration is automatic for "agents deployed using the SDK". There is no explicit statement about retroactive registration of pre-existing deployments. To be safe, the implementation will trigger a lightweight `update()` call on the existing Reasoning Engine after enabling the API, which forces the Agent Registry sync.

**Practical approach**: After enabling the API in Terraform, the next `deploy.yml` run will either create or update the Reasoning Engine, which triggers Agent Registry ingestion. No separate "re-register" step required for CI.

## Decision 7: TDD approach

**Decision**: Write contract tests first (RED) for `register_binding.py`. Three tests: (1) verify binding POST is called with correct URNs, (2) verify 409 is handled gracefully, (3) verify required args enforced.

**Rationale**: Constitution §IV mandates TDD for Python. The binding API call shape is the most critical contract to verify without live GCP.
