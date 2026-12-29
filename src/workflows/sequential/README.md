---
path: src/workflows/sequential
purpose: ADK sequential pipeline workflow that chains sub-agents in fixed order, passing each stage's output to the next via session state.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.sequential.agent.root_agent
    example: "from src.workflows.sequential.agent import root_agent"
  - kind: test
    name: tests/integration/test_workflows.py::TestSequentialWorkflow
    example: "uv run pytest tests/integration/test_workflows.py::TestSequentialWorkflow"
depends_on:
  - google-adk
related:
  - src/workflows
  - src/workflows/parallel
  - src/workflows/loop
  - src/workflows/multi_agent
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Sequential Workflow

## Purpose

This folder implements the **sequential pipeline** workflow pattern for Google ADK: a `SequentialAgent` runs sub-agents in a strict, predefined order, and each stage's output is published to session state under an `output_key` so the next stage can interpolate it via curly-brace placeholders in its instruction. It is the reference implementation of the sequential pattern used elsewhere in the repository and is the right choice for staged analyses, ETL-style processing, and multi-step pipelines where one step's output is the next step's input.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines the `summarizer` and `action_planner` `LlmAgent` stages and the `root_agent` `SequentialAgent` that chains them. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import `root_agent` and run it through any ADK runner. `root_agent` is a `SequentialAgent` whose first stage (`summarizer`) writes session-state key `summary`, and whose second stage (`action_planner`) reads `{summary}` from its instruction template and writes `action_plan`.

```python
from src.workflows.sequential.agent import root_agent

# root_agent is a google.adk.agents.SequentialAgent wrapping:
#   summarizer (LlmAgent)  ->  action_planner (LlmAgent)
#
# Run it with your preferred ADK runner and pass a user request as input.
# After execution, session state contains:
#   - summary      (from summarizer)
#   - action_plan  (from action_planner)
```

The integration tests exercise the structure directly:

```bash
uv run pytest tests/integration/test_workflows.py::TestSequentialWorkflow -v
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent` and `SequentialAgent`)
- **Tools**: `uv` (package manager), `pytest` (for the integration tests)
- **Env vars**: None required for structural tests. Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials and a GCP project configured for Gemini (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Model**: Both stages use `gemini-3.8-flash` (approved per the project constitution).

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Siblings:
  - [`src/workflows/parallel`](../parallel/) — concurrent fan-out / fan-in pattern.
  - [`src/workflows/loop`](../loop/) — iterative refinement pattern.
  - [`src/workflows/multi_agent`](../multi_agent/) — multi-agent coordination pattern.
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` contains `TestSequentialWorkflow` which validates this module's structure.
