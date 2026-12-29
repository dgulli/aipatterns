---
path: src/connectors/sharepoint
purpose: FastMCP server exposing SharePoint sites and files to ADK agents via Microsoft Graph, authenticated through GCP-to-Entra Workload Identity Federation.
languages: [python]
entry_points:
  - kind: import
    name: src.connectors.sharepoint.server.mcp
    example: "from src.connectors.sharepoint.server import mcp"
  - kind: script
    name: src/connectors/sharepoint/server.py
    example: "uv run python src/connectors/sharepoint/server.py"
  - kind: test
    name: tests/integration/test_mcp_connector.py
    example: "uv run pytest tests/integration/test_mcp_connector.py"
depends_on:
  - fastmcp
  - azure-identity
  - msgraph-sdk
  - httpx
related:
  - src/connectors
  - terraform/modules/pattern-c-external
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# SharePoint MCP Connector

## Purpose

This folder packages a standalone FastMCP server that exposes SharePoint sites, folders, and files to Google ADK agents via the Microsoft Graph API. It is the reference Pattern C (external MCP) connector in the repository: a Cloud Run-deployable container that authenticates to Entra ID using Workload Identity Federation, so the running GCP service account can mint Microsoft Graph tokens without storing client secrets. Agents consume it as an MCP tool server over streamable HTTP.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `server.py` | module | Defines the `FastMCP` instance `mcp`, the `_get_azure_token` WIF token-exchange helper, and the three MCP tools `list_sites`, `get_site_content`, and `get_file_content`. Runs as a streamable-HTTP server when executed directly. |
| `pyproject.toml` | manifest | Standalone `aipatterns-connector-sharepoint` package; pinned to `fastmcp`, `azure-identity`, `msgraph-sdk`, and `httpx`. Declared as a `uv` workspace member by the repo-root `pyproject.toml`. |
| `Dockerfile` | container | Python 3.12-slim image that installs dependencies with `uv` and runs `python server.py` on `PORT` (default `8080`). Intended for Cloud Run deployment. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Run the MCP server locally for development. The server speaks streamable HTTP and binds to `0.0.0.0:$PORT`.

```bash
# From the repo root
uv run python src/connectors/sharepoint/server.py
# Server starts on http://0.0.0.0:8080
```

Build and run the container the same way Cloud Run will:

```bash
cd src/connectors/sharepoint
docker build -t sharepoint-connector .
docker run --rm -p 8080:8080 \
  -e AZURE_TENANT_ID=<your-tenant-guid> \
  -e AZURE_CLIENT_ID=<your-app-registration-client-id> \
  -e AZURE_ACCESS_TOKEN=<dev-only-fallback-token> \
  sharepoint-connector
```

The three tools registered via `@mcp.tool()` are:

- `list_sites(search_query: str = "")` returns site `id`, `name`, and `webUrl`.
- `get_site_content(site_id: str, path: str = "/")` lists folder children with `name`, `type`, `webUrl`, `size`.
- `get_file_content(site_id: str, item_id: str)` returns up to the first 10,000 characters of a file's body.

To consume the server from an ADK agent, point a `RemoteA2aAgent`-style MCP client at the deployed Cloud Run URL. The Pattern C Terraform module under `terraform/modules/pattern-c-external` provisions the Cloud Run service with the default name `mcp-sharepoint`.

## Dependencies & Environment

- **External libraries**: `fastmcp` (server framework and `@mcp.tool()` decorator), `azure-identity` (`ClientAssertionCredential` for federated token exchange), `msgraph-sdk`, `httpx` (Graph API HTTP calls and GCP metadata fetch).
- **Tools**: `uv` (package manager), `docker` (container build), `pytest` (`tests/integration/test_mcp_connector.py`).
- **Env vars**:
  - `AZURE_TENANT_ID` — Entra ID tenant GUID for the federated app registration.
  - `AZURE_CLIENT_ID` — Entra ID application (client) ID configured with a federated credential trusting the GCP service account.
  - `PORT` — HTTP listen port (default `8080`, set by the Dockerfile).
  - `AZURE_ACCESS_TOKEN` — optional fallback bearer token used only when the WIF exchange fails (intended for local dev; do not set in Cloud Run).
- **GCP APIs / IAM**: GCE metadata server (`metadata.google.internal`) for the OIDC identity token with audience `api://AzureADTokenExchange`. The runtime service account needs `roles/iam.serviceAccountTokenCreator` on itself (or default Cloud Run identity access) and must be wired as a federated credential in the target Entra ID app registration.
- **Microsoft Graph**: requires application permissions on `https://graph.microsoft.com/.default` sufficient for `Sites.Read.All` and `Files.Read.All` against the target tenant.

## Related Folders

- Parent: [`src/connectors`](../) — connector packages exposed to agents.
- Infrastructure: [`terraform/modules/pattern-c-external`](../../../terraform/modules/pattern-c-external/) — Cloud Run + IAM module that deploys this server (default service name `mcp-sharepoint`).
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_mcp_connector.py` exercises the connector contract.

## Conventions & Gotchas

- The token exchange path runs only on GCP compute with a reachable metadata server. Off-GCP runs must set `AZURE_ACCESS_TOKEN` or the server raises `RuntimeError` on the first tool call.
- `get_file_content` truncates responses to the first 10,000 characters by design; do not rely on it for full-file retrieval of large documents.
- This package is a `uv` workspace member declared in the repo-root `pyproject.toml`; install it from the repo root with `uv sync`, not by `pip install` inside this folder.
- The server uses streamable-HTTP transport (`mcp.run(transport="streamable-http", ...)`), not stdio — MCP clients must be configured accordingly.
