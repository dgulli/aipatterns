---
path: src/workflows
purpose: Catalogue of reference ADK workflow patterns (sequential, parallel, loop, multi-agent, MCP) plus shared core utilities.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.parallel.agent.root_agent
    example: "from src.workflows.parallel.agent import root_agent"
depends_on:
  - google-adk
related:
  - src
  - src/archetypes
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Workflows

## Purpose

This folder is the catalogue of reference ADK workflow patterns used throughout the repository. Each subfolder is a minimal, self-contained template for one Google ADK orchestration shape — sequential pipelines, parallel fan-out, iterative loops, multi-agent A2A, and MCP tool integration — plus a `core/` package of shared session and tool helpers. Archetypes and downstream consumers compose these patterns rather than reinventing them.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `core/` | package | Shared helpers: session management for Vertex AI Agent Engine (`session.py`) and reusable tool stubs (`tools.py`). |
| `graph/` | package | ADK 2.0 Graph Workflow pattern — declarative `Workflow` of `Agent` nodes and deterministic Python routing edges. |
| `loop/` | package | Loop Agent pattern — sub-agents execute repeatedly until `exit_loop` is called or `max_iterations` is reached. |
| `mcp/` | package | MCP integration pattern — connects an `LlmAgent` to a remote tool server over Model Context Protocol via `McpToolset`. |
| `multi_agent/` | package | Multi-agent A2A orchestrator — delegates to a `RemoteA2aAgent` expert alongside a local helper agent. |
| `parallel/` | package | Parallel fan-out pattern — independent sub-agents run concurrently and an aggregator merges their outputs. |
| `sequential/` | package | Sequential pipeline pattern — agents execute in strict order, passing state through `output_key`. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Each subfolder exposes a `root_agent` (or equivalent orchestrator) you can import and run with any ADK runner. Pick the pattern that matches your task shape and import from the corresponding module.

```python
# Pick a pattern and import its root agent
from src.workflows.parallel.agent import root_agent as parallel_root
from src.workflows.sequential.agent import root_agent as sequential_root
from src.workflows.loop.agent import root_agent as loop_root

# Shared helpers
from src.workflows.core.session import SessionResult
from src.workflows.core.tools import mcp_query_data
```

The integration tests under `tests/integration/test_workflows.py` exercise every pattern's structure and serve as runnable examples:

```bash
uv run pytest tests/integration/test_workflows.py -v
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `Agent`, `Workflow`, `Event`, `LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `RemoteA2aAgent`, `McpToolset`)
- **Tools**: `uv` (package manager), `pytest` (integration tests)
- **Env vars**: None required for structural tests. Running any `root_agent` end-to-end against live Vertex AI requires `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); requires a principal with `roles/aiplatform.user`.

## Related Folders

- Parent: [`src`](../) — repository source root.
- Siblings: [`src/archetypes`](../archetypes/) — higher-level use-case agents that compose these workflow patterns.
- Consumers: [`tests/integration`](../../tests/integration/) — `test_workflows.py` validates every pattern in this folder.
