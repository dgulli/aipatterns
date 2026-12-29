---
path: src/workflows/core
purpose: Shared ADK workflow helpers — Vertex AI session management plus reusable MCP and HTTP API tool stubs consumed by sibling patterns and archetypes.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.core.session.get_or_create_session
    example: "from src.workflows.core.session import get_or_create_session, query_agent"
  - kind: import
    name: src.workflows.core.tools.create_api_get_tool
    example: "from src.workflows.core.tools import create_api_get_tool, mcp_query_data, mcp_execute_action, mcp_fetch_document, mcp_list_files"
depends_on:
  - google-adk
  - google-cloud-aiplatform
  - httpx
related:
  - src/workflows
  - src/archetypes/conversational
  - src/archetypes/drafting
  - src/archetypes/foundational
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Core Workflow Helpers

## Purpose

This folder holds the shared building blocks that other workflow patterns and archetypes import rather than re-implement. It provides two concerns: Vertex AI Agent Engine session lifecycle helpers (`session.py`) and reusable ADK tool definitions (`tools.py`), including MCP stubs and a generic HTTP `GET` tool factory. Code here has no agent of its own — it is library code consumed by sibling folders.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `session.py` | module | Defines `SessionResult` and the `get_or_create_session` and `query_agent` helpers for Vertex AI Agent Engine remote agents. |
| `tools.py` | module | Provides MCP stub coroutines (`mcp_query_data`, `mcp_execute_action`, `mcp_fetch_document`, `mcp_list_files`) and the `create_api_get_tool` factory that wraps an `httpx`-based `GET` call as an ADK `FunctionTool`. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import the helpers directly from `src.workflows.core`. The session helpers expect a `vertexai.Client` plus an Agent Engine resource ID; the tool helpers are imported by archetype agents at module load time.

```python
import vertexai

from src.workflows.core.session import get_or_create_session, query_agent
from src.workflows.core.tools import create_api_get_tool

client = vertexai.Client()
session = get_or_create_session(
    client=client,
    agent_engine_id="projects/.../reasoningEngines/...",
    user_id="user-123",
)
reply = query_agent(
    client=client,
    agent_engine_id="projects/.../reasoningEngines/...",
    session_id=session["id"],
    user_id="user-123",
    message="Hello",
)

api_tool = create_api_get_tool(base_url="https://api.example.com")
```

The MCP stubs in `tools.py` are async placeholders that return a `mcp_placeholder` payload; archetypes such as `src/archetypes/drafting` and `src/archetypes/conversational` import them today and swap them for real MCP calls in production.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `google.adk.tools.FunctionTool`), `google-cloud-aiplatform` (provides `vertexai.Client` and Agent Engine access), `httpx` (async HTTP client used by `create_api_get_tool`).
- **Tools**: `uv` (package manager), `pytest` (test runner).
- **Env vars**: None required to import. `get_or_create_session` and `query_agent` need credentials and configuration accepted by `google.cloud.aiplatform.vertexai.Client` (typically `GOOGLE_CLOUD_PROJECT` and standard Application Default Credentials).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); calling principals need permission to read and invoke the target Agent Engine resource.

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Consumers:
  - [`src/archetypes/foundational`](../../archetypes/foundational/) — imports `create_api_get_tool` from `src.workflows.core.tools`.
  - [`src/archetypes/conversational`](../../archetypes/conversational/) — imports `mcp_execute_action` and `mcp_query_data`.
  - [`src/archetypes/drafting`](../../archetypes/drafting/) — imports `mcp_fetch_document` and `mcp_list_files`.

## Conventions & Gotchas

- The `mcp_*` functions in `tools.py` are intentional stubs that return a `{"status": "mcp_placeholder", ...}` payload. They exist so archetypes can be imported and tested without a live MCP backend; replace them with real MCP calls in production.
- `create_api_get_tool` relies on ADK's convention of deriving tool name and description from the inner function's `__name__` and docstring — do not rename `api_get` or strip its docstring without updating callers.
- `get_or_create_session` distinguishes three states in `SessionResult["state"]`: `new`, `existing`, and `fallback_new` (the last is returned when a requested `session_id` could not be retrieved and a fresh session was created instead).
