# Phase 0 Research: Pattern C MCP Server — Agent Registry Registration

**Feature**: `014-pattern-c-mcp-registration`  
**Date**: 2026-04-25  
**Sources**: Google Cloud Agent Registry documentation; `specs/012-agent-platform-assessment/research.md §R4`

---

## Summary

All NEEDS CLARIFICATION items are resolved. The Agent Registry REST API is `v1alpha`, uses a
`Service` resource with a `mcpServerSpec` union field and an `interfaces` array for the connection
URL. Auth is standard ADC Bearer token — identical to `register_agent.py`. The script can closely
mirror the existing registration script.

---

## R1. Agent Registry API shape

**Decision**: Use the Agent Registry REST API `v1alpha` endpoint directly via `httpx`. No client
library is available yet (the API is Public Preview). This mirrors how `register_agent.py`
calls the Discovery Engine REST API.

**Endpoint**:
```
POST https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/services
```

**Service resource (request payload)**:
```json
{
  "displayName": "AIPatterns MCP Server",
  "description": "Pattern C external MCP server for AIPatterns",
  "interfaces": [
    {
      "protocolBinding": "HTTP_JSON",
      "url": "https://mcp-sharepoint-xxxxx-xx.a.run.app"
    }
  ],
  "mcpServerSpec": {
    "type": "NO_SPEC"
  }
}
```

**Key fields**:

| Field | Required | Notes |
|-------|----------|-------|
| `displayName` | No | Max 63 chars; human-readable name |
| `description` | No | Max 2048 chars |
| `interfaces[].protocolBinding` | For MCP servers | `HTTP_JSON` for Cloud Run MCP servers |
| `interfaces[].url` | For MCP servers | Cloud Run service URL |
| `mcpServerSpec.type` | Yes | `NO_SPEC` (no tool introspection) or `TOOL_SPEC` (attach tools/list JSON) |

**Response**: `200 OK` with the created `Service` resource, including:
- `name`: `projects/{project}/locations/{location}/services/{service_id}` (resource path)
- `registryResource`: read-only path to the resulting `McpServer` resource
- `createTime`, `updateTime`

**Rationale for `NO_SPEC`**: Phase 1 ships without tool spec introspection to keep the
implementation minimal. A follow-on feature can add `TOOL_SPEC` content (the `tools/list`
JSON response from the live MCP server).

**Alternatives considered**: Using the Agent Registry MCP server itself to call `create_service`.
Rejected — using the REST API directly is simpler, avoids MCP-over-MCP complexity, and matches
the established pattern.

---

## R2. Location for Agent Registry resources

**Decision**: Default `--location` to `global` in the standalone script and `australia-southeast1` in `deploy.yml` (configurable via `vars.AGENT_REGISTRY_LOCATION`).

**Note**: Data residency is out of scope for this repository and should be assessed through your own risk process. Manual registration is **NOT** supported in `us` or `eu` multi-region locations — always use `global` or a specific single region.

### Example supported Agent Registry locations

| Geography | Region name | Description |
|-----------|-------------|-------------|
| `global` | `global` | Global location |
| Asia Pacific | `australia-southeast1` | Sydney |
| Asia Pacific | `australia-southeast2` | Melbourne |
| Asia Pacific | `asia-southeast1` | Singapore |
| Asia Pacific | `asia-northeast1` | Tokyo |
| Europe | `europe-west1` | Belgium |
| Europe | `europe-west2` | London |
| Europe | `europe-west3` | Frankfurt |
| Americas | `us-central1` | Iowa (single-region) |
| Africa | `africa-south1` | Johannesburg | South African SARB-regulated |

**Source**: [Agent Registry locations](https://docs.cloud.google.com/agent-registry/locations)

### FSI configuration guide

To configure a region-specific location:
1. Set `--location australia-southeast1` (or your region) when calling `register_mcp_server.py`
2. Set `AGENT_REGISTRY_LOCATION=australia-southeast1` as a GitHub Actions variable
3. Ensure `agentregistry.googleapis.com` is enabled in the project (the API is global; location
   only affects where your registry data is stored)

**Follow-on task:** parameterise location across all environments and align the default Agent Registry location with the primary deployment region in `deploy.yml`.

---

## R3. IAM requirements

**Decision**: Grant `roles/agentregistry.editor` to `ci-pipeline-sa`.

**What it covers**:
- `agentregistry.services.create` — POST /services (register MCP server)
- `agentregistry.services.delete` — DELETE /services/{id} (deregister)
- `agentregistry.services.update` — PATCH /services/{id}
- Read operations

**Rationale**: Least-privilege predefined role for the create/manage lifecycle. The existing
`ci-pipeline-sa` already has `roles/discoveryengine.admin` for the equivalent Gemini Enterprise
registration — adding `roles/agentregistry.editor` follows the same pattern.

---

## R4. Authentication

**Decision**: Reuse `src/agent_registration/auth.py`'s `get_auth_token()` function.

`get_auth_token()` returns a Bearer token from Application Default Credentials with
`cloud-platform` scope. The Agent Registry API accepts this scope. No changes to the auth module
are needed.

**Alternatives considered**: Extracting auth into a shared module. Rejected under Principle III
(YAGNI) — both scripts are small and the import path is short.

---

## R5. Handling the Pattern C Terraform module state

**Decision**: The `register-mcp-server` job in `deploy.yml` is conditional on
`vars.MCP_SERVER_URL != ''`. The Pattern C module remains commented out in dev/staging on this
branch.

**Rationale**: The Pattern C module in dev/staging currently requires a container image to exist
before Terraform can apply it. Activating it is out of scope for this feature. The deploy.yml
job must work in environments where Pattern C is not yet active, so the conditional guard is
essential. When Pattern C is activated in an environment, the operator sets `MCP_SERVER_URL`
in GitHub Actions variables and the job starts registering automatically.

---

## R6. Error handling

**Decision**: The script raises `SystemExit` on HTTP error (non-200/201), matching the behaviour
of `register_agent.py`. No retry logic — CI will surface failures naturally.

---

## R7. Preview API stability note

Agent Registry is `v1alpha`. The URL is pinned to `v1alpha` in the script. If the API
graduates to `v1`, a one-line URL change is required. Add an inline comment marking the
Preview status so future maintainers know to check.
