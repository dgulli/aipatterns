# Data Model: Pattern C MCP Server — Agent Registry Registration

**Feature**: `014-pattern-c-mcp-registration`  
**Date**: 2026-04-25

---

## Entities

This feature has no persistent data model — all entities are transient HTTP request/response
payloads exchanged with the Agent Registry REST API.

---

### RegistrationRequest (POST body)

Sent to `POST https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/services`.

| Field | Type | Required | Constraints |
|-------|------|----------|-------------|
| `displayName` | string | No | Max 63 chars |
| `description` | string | No | Max 2048 chars |
| `interfaces` | Interface[] | No (but useful) | Connection details for the server |
| `mcpServerSpec` | McpServerSpec | Yes (union field) | Sets type = `McpServer` |

---

### Interface

| Field | Type | Constraints |
|-------|------|-------------|
| `protocolBinding` | string | `HTTP_JSON`, `GRPC`, or `JSONRPC` |
| `url` | string | Cloud Run service URL |

---

### McpServerSpec

| Field | Type | Values |
|-------|------|--------|
| `type` | enum | `NO_SPEC` (no tool introspection), `TOOL_SPEC` (tools/list JSON) |
| `content` | object | Required if `type = TOOL_SPEC`; must be empty for `NO_SPEC` |

---

### RegistrationResponse (POST response body)

Returned by Agent Registry on successful registration (`200 OK`).

| Field | Type | Notes |
|-------|------|-------|
| `name` | string | Resource path: `projects/{project}/locations/{location}/services/{id}` |
| `displayName` | string | Echo of request |
| `description` | string | Echo of request |
| `interfaces` | Interface[] | Echo of request |
| `mcpServerSpec` | McpServerSpec | Echo of request |
| `registryResource` | string | Read-only path to the `McpServer` resource |
| `createTime` | string (RFC3339) | Server-set timestamp |
| `updateTime` | string (RFC3339) | Server-set timestamp |

---

## State Transitions

```mermaid
flowchart TD
    A[Not registered] -->|register_mcp_server.py| B[Service created]
    B -->|re-run script| C[New Service created\n(duplicate allowed)]
    B -->|manual DELETE| A
```

Agent Registry allows multiple `Service` resources with the same `displayName`. Re-running the
script creates a new entry rather than updating the existing one. Future work can implement
idempotent upsert logic (list → delete → create).
