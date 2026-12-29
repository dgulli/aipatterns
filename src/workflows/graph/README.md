---
path: src/workflows/graph
purpose: ADK 2.0 graph-based workflow template combining Agent nodes, deterministic Python routing, and explicit edge transitions.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.graph.agent.root_agent
    example: "from src.workflows.graph.agent import root_agent"
depends_on:
  - google-adk
related:
  - src/workflows
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Graph Workflow Template (ADK 2.0)

## Purpose

This template demonstrates **ADK 2.0's declarative graph-based Workflow Runtime** (`google.adk.Workflow`). Instead of relying solely on prompt instructions or legacy container agents (`SequentialAgent`, `ParallelAgent`, `LoopAgent`), it models execution as explicit nodes and edges: an LLM classifier node feeds a deterministic Python router (`Event(route=...)`) that dispatches to specialist `Agent` branches and converges on a deterministic post-processing function node without an extra model pass.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | python | Defines `classifier_agent`, deterministic `route_request`, specialist branch agents (`compliance_specialist`, `operations_specialist`, `general_assistant`), `format_completion`, and wires them into `root_agent` (`Workflow`). |
| `__init__.py` | package init | Marks `src/workflows/graph` as an importable Python package. |

## Usage

Import `root_agent` and execute it through any ADK 2.x runner:

```python
from src.workflows.graph.agent import root_agent
```

Run structural verification via pytest:

```bash
uv run pytest tests/integration/test_workflows.py -k TestGraphWorkflow -v
```

## Dependencies & Environment

- **External libraries**: `google-adk>=2.12.0` (`Agent`, `Event`, `Workflow`)
- **Model**: All agent nodes use `gemini-3.8-flash` (approved per the project constitution).
- **Tools**: `uv`, `pytest`.

## Related Folders

- Parent: [`src/workflows`](../) — workflow template catalogue.
- Tests: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` validates graph structure and routing behavior.
