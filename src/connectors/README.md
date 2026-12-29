---
path: src/connectors
purpose: Standalone connector packages that expose external systems (e.g. SharePoint) to ADK agents as MCP tool servers.
languages: [python]
entry_points:
  - kind: import
    name: src.connectors.sharepoint.server.mcp
    example: "from src.connectors.sharepoint.server import mcp"
  - kind: script
    name: src/connectors/sharepoint/server.py
    example: "uv run python src/connectors/sharepoint/server.py"
depends_on:
  - fastmcp
  - httpx
related:
  - src
  - src/connectors/sharepoint
  - terraform/modules/pattern-c-external
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Connectors

## Purpose

This folder is the home for standalone connector packages that bridge external systems (SaaS, identity providers, document stores) into Google ADK agents. Each subfolder is a self-contained `uv` workspace member that ships a FastMCP tool server, deployable independently (typically to Cloud Run via the Pattern C external-MCP module) so that agents consume the connector over the network rather than importing it in-process.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `sharepoint/` | subpackage | FastMCP server exposing SharePoint sites and files via Microsoft Graph, authenticated through GCP-to-Entra Workload Identity Federation. See its README. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Connectors are not consumed in-process from this folder. Each subfolder defines its own `pyproject.toml`, `Dockerfile`, and `server.py`, and is run as an independent MCP server. To run the SharePoint connector locally from the repo root:

```bash
uv sync
uv run python src/connectors/sharepoint/server.py
# Server starts on http://0.0.0.0:8080 (streamable-HTTP transport)
```

For full configuration, container build, environment variables, and tool surface, see [`src/connectors/sharepoint`](./sharepoint/README.md).

## Dependencies & Environment

- **External libraries**: `fastmcp` (MCP server framework used by every connector), `httpx` (HTTP client used by connector implementations). Connector-specific dependencies (e.g. `azure-identity`, `msgraph-sdk`) are pinned in each subfolder's own `pyproject.toml`.
- **Tools**: `uv` (workspace package manager), `docker` (container build for deployment).
- **GCP APIs / IAM**: Connector deployments target Cloud Run via the Pattern C Terraform module; per-connector IAM and federation requirements live in each subfolder's README.

## Related Folders

- Parent: [`src`](../README.md) — repository source root.
- Children:
  - [`src/connectors/sharepoint`](./sharepoint/README.md) — SharePoint MCP connector (currently the only connector in the catalogue).
- Infrastructure: [`terraform/modules/pattern-c-external`](../../terraform/modules/pattern-c-external/) — Cloud Run + IAM module that deploys connectors from this folder (default service name `mcp-sharepoint` for the SharePoint connector).

## Conventions & Gotchas

- Each connector is a `uv` workspace member declared in the repo-root `pyproject.toml` (`[tool.uv.workspace]`). Install from the repo root with `uv sync`; do not `pip install` inside a subfolder.
- Connectors are designed for out-of-process consumption (Pattern C). They speak streamable-HTTP MCP, not stdio — clients must be configured for streamable-HTTP transport.
