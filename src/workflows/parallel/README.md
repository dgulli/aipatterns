---
path: src/workflows/parallel
purpose: ADK parallel fan-out workflow that runs three independent analysis agents concurrently and aggregates their results into one executive summary.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.parallel.agent.root_agent
    example: "from src.workflows.parallel.agent import root_agent"
  - kind: test
    name: tests/integration/test_workflows.py::TestParallelWorkflow
    example: "uv run pytest tests/integration/test_workflows.py::TestParallelWorkflow"
depends_on:
  - google-adk
related:
  - src/workflows
  - src/workflows/sequential
  - src/workflows/loop
  - src/workflows/multi_agent
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Parallel Workflow

## Purpose

This folder implements the **parallel fan-out** workflow pattern for Google ADK: a `ParallelAgent` runs several sub-agents concurrently, each writing its own output key into session state, and a downstream `LlmAgent` aggregates those keys into a single summary. It is the reference implementation of the parallel pattern used elsewhere in the repository and is useful whenever the task decomposes into independent analyses that can run at the same time (e.g. pros vs. cons vs. trends, or multi-source research fan-out).

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines the three analysis sub-agents, the `ParallelAgent` that fans them out, the aggregator `LlmAgent`, and the `root_agent` that wires them together. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import `root_agent` and run it through any ADK runner. `root_agent` is a `SequentialAgent` whose first stage is a `ParallelAgent` (the fan-out) and whose second stage is the aggregator `LlmAgent`. The fan-out sub-agents write to session-state keys `pros`, `cons`, and `trends`; the aggregator reads those three keys and emits `executive_summary`.

```python
from google.adk.runners import InMemoryRunner
from google.genai import types

from src.workflows.parallel.agent import root_agent

runner = InMemoryRunner(agent=root_agent, app_name="parallel_demo")
session = runner.session_service.create_session(
    app_name="parallel_demo", user_id="u1"
)

for _ in runner.run(
    user_id="u1",
    session_id=session.id,
    new_message=types.Content(
        role="user",
        parts=[types.Part(text="Remote work adoption")],
    ),
):
    pass

# After execution, session.state contains:
#   pros, cons, trends, executive_summary
print(session.state["executive_summary"])
```

The integration tests exercise the structure directly:

```bash
uv run pytest tests/integration/test_workflows.py::TestParallelWorkflow -v
```

Those tests assert that `root_agent` contains a `ParallelAgent` with at least three sub-agents, that each sub-agent has a distinct `output_key`, and that the aggregator's instruction references every fan-out key.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `ParallelAgent`, `SequentialAgent`)
- **Tools**: `uv` (package manager), `pytest` (for the integration tests)
- **Env vars**: None required for structural tests. Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials and a GCP project configured for Gemini (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Model**: Each sub-agent and the aggregator use `gemini-3.8-flash` (approved per the project constitution).

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Siblings:
  - [`src/workflows/sequential`](../sequential/) — linear pipeline pattern.
  - [`src/workflows/loop`](../loop/) — iterative refinement pattern.
  - [`src/workflows/multi_agent`](../multi_agent/) — multi-agent coordination pattern.
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` contains `TestParallelWorkflow` which validates this module's structure.
