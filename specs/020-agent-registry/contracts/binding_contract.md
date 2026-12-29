# Contract: Agent Registry Binding API

**Version**: v1alpha (Public Preview)  
**Service endpoint**: `https://agentregistry.googleapis.com`  
**Branch**: `020-agent-registry`

## Create Binding

**Method**: `POST /v1alpha/{parent}/bindings`  
**Parent format**: `projects/{project_id}/locations/{location}`  
**Auth**: Bearer token (OAuth2 with `agentregistry.bindings.create` permission)  
**Required IAM role**: `roles/agentregistry.admin`

### Request Headers

| Header | Value |
|--------|-------|
| `Authorization` | `Bearer {token}` |
| `Content-Type` | `application/json` |
| `X-Goog-User-Project` | `{project_id}` |

### Request Body

```json
{
  "displayName": "string (max 63 chars)",
  "description": "string (optional)",
  "sourceIdentifier": "urn:agent:projects-{PROJECT_NUMBER}:projects:{PROJECT_NUMBER}:locations:{REGION}:reasoningEngines:{AGENT_ID}",
  "targetIdentifier": "urn:mcp:{publisher}:{namespace}:{name}"
}
```

### Response (201 Created)

```json
{
  "name": "projects/{project_id}/locations/{location}/bindings/{binding_id}",
  "displayName": "string",
  "description": "string",
  "sourceIdentifier": "urn:agent:...",
  "targetIdentifier": "urn:mcp:...",
  "createTime": "2026-04-25T00:00:00Z",
  "updateTime": "2026-04-25T00:00:00Z"
}
```

### Error Responses

| HTTP Status | Meaning | Handling |
|------------|---------|---------|
| `409 Conflict` | Binding already exists | Log and continue (idempotent) |
| `400 Bad Request` | Invalid URN format | Raise `SystemExit` with error message |
| `403 Forbidden` | Missing `agentregistry.admin` role | Raise `SystemExit` with IAM error |
| `404 Not Found` | Source or target resource not registered | Raise `SystemExit` — run after registration completes |

## List Bindings (verification)

**Method**: `GET /v1alpha/{parent}/bindings`

```
GET https://agentregistry.googleapis.com/v1alpha/projects/{project_id}/locations/{location}/bindings
Authorization: Bearer {token}
```

## Constraints

- Bindings NOT supported in `us` or `eu` multi-region locations
- Use `australia-southeast1` or `global` location
- Maximum binding `displayName` length: 63 characters
- `sourceIdentifier` MUST be an agent URN (`urn:agent:...`)
- `targetIdentifier` MUST be an agent, MCP server, or endpoint URN
