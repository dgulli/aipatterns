---
path: src/workflows/mcp
purpose: ADK workflow template that connects an LlmAgent to a remote Model Context Protocol (MCP) server over SSE for dynamic tool discovery.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.mcp.agent.root_agent
    example: "from src.workflows.mcp.agent import root_agent"
  - kind: import
    name: src.workflows.mcp.agent.mcp_toolset
    example: "from src.workflows.mcp.agent import mcp_toolset"
  - kind: test
    name: tests/integration/test_workflows.py::TestMCPWorkflow
    example: "uv run pytest tests/integration/test_workflows.py::TestMCPWorkflow"
depends_on:
  - google-adk
related:
  - src/workflows
  - src/workflows/sequential
  - src/workflows/parallel
  - src/workflows/loop
  - src/workflows/multi_agent
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# MCP Tool Integration Workflow

## Purpose

This folder is the reference template for wiring a Google ADK `LlmAgent` to an external **Model Context Protocol (MCP)** server. It shows how to register an `McpToolset` that connects to a remote MCP endpoint over Server-Sent Events (SSE), letting the agent discover and invoke tools hosted out-of-process at runtime. Use it as the starting point for any pattern that consumes shared tool registries or third-party MCP-compatible services instead of bundling tool code into the agent.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines `mcp_toolset` (an `McpToolset` configured with `SseConnectionParams`) and `root_agent`, an `LlmAgent` that exposes those remote tools to the model. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |

## Usage

Import `root_agent` and run it through any ADK runner. The agent expects an MCP server reachable at the URL configured in `mcp_toolset.connection_params` (the template defaults to `http://localhost:3000/sse`); edit that URL in `agent.py` to point at your own server before running.

```python
from src.workflows.mcp.agent import root_agent

# root_agent is a google.adk.agents.LlmAgent whose `tools` list contains
# a single McpToolset. At invocation time the toolset connects to the
# configured MCP endpoint, lists the remote tools, and exposes them to
# the Gemini model.
```

To exercise the template locally, start a sample MCP server in one terminal and run the agent (or its tests) in another:

```bash
uvx --from 'git+https://github.com/modelcontextprotocol/python-sdk.git' \
    mcp-simple-tool --transport sse --port 3000
```

```bash
uv run pytest tests/integration/test_workflows.py::TestMCPWorkflow -v
```

The integration tests assert that `root_agent.tools` contains an `McpToolset` and that the toolset is configured with `SseConnectionParams`.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `McpToolset`, and `SseConnectionParams`).
- **Tools**: `uv` (package manager), `pytest` (integration tests), `uvx` (only needed if you want to run the reference `mcp-simple-tool` server).
- **Env vars**: None required for the structural integration tests. Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials and a GCP project configured for Gemini (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Network**: An MCP server must be reachable at the URL set in `mcp_toolset.connection_params.url`.
- **Model**: `gemini-3.8-flash` (approved per the project constitution).

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Siblings:
  - [`src/workflows/sequential`](../sequential/) — linear pipeline pattern.
  - [`src/workflows/parallel`](../parallel/) — concurrent fan-out/fan-in pattern.
  - [`src/workflows/loop`](../loop/) — iterative refinement pattern.
  - [`src/workflows/multi_agent`](../multi_agent/) — multi-agent coordination pattern.
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` contains `TestMCPWorkflow`, which validates this module's structure.

## Conventions & Gotchas

- The default MCP endpoint (`http://localhost:3000/sse`) is a placeholder. The agent will fail tool discovery at runtime unless an SSE-capable MCP server is actually listening on that URL.
- `McpToolset` discovers remote tools lazily when the agent runs; static analysis of `agent.py` will not reveal which tools the model can call. Inspect the running MCP server for the authoritative tool list.
