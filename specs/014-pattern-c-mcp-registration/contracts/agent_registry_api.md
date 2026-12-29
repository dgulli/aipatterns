# Contract: Agent Registry — Create Service (MCP Server Registration)

**API**: `agentregistry.googleapis.com` (Public Preview — `v1alpha`)  
**Feature**: `014-pattern-c-mcp-registration`  
**Corresponding test**: `tests/contract/test_mcp_server_registration_api.py`

---

## Create Service

Registers an MCP server in Agent Registry as a `Service` resource.

### Request

```
POST https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/services
Authorization: Bearer {token}
Content-Type: application/json
X-Goog-User-Project: {project}
```

**Path parameters**:

| Parameter | Description | Example |
|-----------|-------------|---------|
| `project` | GCP project ID | `my-gcp-project` |
| `location` | Agent Registry location | `global` |

**Request body** (minimal — `NO_SPEC`):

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

**Constraints**:

| Field | Constraint |
|-------|-----------|
| `displayName` | Max 63 characters |
| `description` | Max 2048 characters |
| `mcpServerSpec.type` | Must be `NO_SPEC` (content empty) or `TOOL_SPEC` (content = tools/list JSON) |
| `interfaces[].protocolBinding` | One of: `HTTP_JSON`, `GRPC`, `JSONRPC` |

---

### Response

**Success: `200 OK`**

```json
{
  "name": "projects/my-gcp-project/locations/global/services/abc123def456",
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
  },
  "registryResource": "projects/my-gcp-project/locations/global/mcpServers/abc123def456",
  "createTime": "2026-04-25T00:00:00Z",
  "updateTime": "2026-04-25T00:00:00Z"
}
```

**Error: `403 Forbidden`** — `ci-pipeline-sa` lacks `roles/agentregistry.editor`.

**Error: `400 Bad Request`** — Invalid payload (e.g., `displayName` > 63 chars, unknown `protocolBinding`).

**Error: `404 Not Found`** — `agentregistry.googleapis.com` not enabled in the project.

---

## Supported locations

> Manual registration is **NOT** supported in `us` or `eu` multi-region locations — use `global` or a specific single region. Data residency is out of scope for this repo; select the location that matches your architecture and risk assessment.

| Geography | Location value | Notes |
|-----------|---------------|-------|
| `global` | `global` | Global location |
| Australia | `australia-southeast1` | Sydney (repo primary region default) |
| Australia | `australia-southeast2` | Melbourne |
| Singapore | `asia-southeast1` | Asia-Pacific |
| Belgium / Germany / UK | `europe-west1`, `europe-west3`, `europe-west2` | Europe |
| US | `us-central1` | US single-region (not multi-region `us`) |

---

## URL construction

The script constructs the URL as:

```python
def build_registration_url(project_id: str, location: str = "global") -> str:
    return (
        f"https://agentregistry.googleapis.com"
        f"/v1alpha/projects/{project_id}/locations/{location}/services"
    )
```

### URL contract tests

The test file `tests/contract/test_mcp_server_registration_api.py` must verify:

1. URL contains `agentregistry.googleapis.com`
2. URL path starts with `/v1alpha/`
3. URL contains the project ID
4. URL contains the location (`global` by default)
5. URL ends with `/services`
6. `displayName` max length check (> 63 chars raises or truncates)
7. `mcpServerSpec.type` is present in the payload
8. `interfaces` list is non-empty when a URL is provided
9. `protocolBinding` defaults to `HTTP_JSON`
10. Payload is JSON-serializable
