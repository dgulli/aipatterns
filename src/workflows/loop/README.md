---
path: src/workflows/loop
purpose: ADK loop workflow that iteratively drafts and reviews content until a reviewer sub-agent calls exit_loop or max_iterations is hit.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.loop.agent.root_agent
    example: "from src.workflows.loop.agent import root_agent"
  - kind: test
    name: tests/integration/test_workflows.py::TestLoopWorkflow
    example: "uv run pytest tests/integration/test_workflows.py::TestLoopWorkflow"
depends_on:
  - google-adk
related:
  - src/workflows
  - src/workflows/sequential
  - src/workflows/parallel
  - src/workflows/multi_agent
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Loop Workflow

## Purpose

This folder implements the **iterative refinement** workflow pattern for Google ADK: a `LoopAgent` repeatedly executes an ordered list of sub-agents until one of them signals completion via the built-in `exit_loop` tool, or until `max_iterations` is reached. It is the reference implementation of the loop pattern in this repository and fits use cases such as draft-and-review cycles, self-correcting pipelines, and polling loops where the stop condition is data-dependent rather than fixed.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines the `drafter` and `reviewer` `LlmAgent` sub-agents and the `root_agent` `LoopAgent` that runs them in a loop with `max_iterations=5`. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import `root_agent` and run it through any ADK runner. Each iteration runs `drafter` (writes or revises `current_draft` based on prior `feedback`) followed by `reviewer` (reads `current_draft` and either calls `exit_loop` to stop the loop or writes new `feedback`). The loop terminates when `reviewer` invokes `exit_loop` (which sets `escalate=True` on the tool context) or after five iterations, whichever comes first.

```python
from src.workflows.loop.agent import root_agent

# root_agent is a google.adk.agents.LoopAgent wrapping:
#   [drafter (LlmAgent), reviewer (LlmAgent)]  with max_iterations=5
#
# Run it with your preferred ADK runner and pass a topic as the user input.
# Session state keys used across iterations:
#   - current_draft   (written by drafter, read by reviewer)
#   - feedback        (written by reviewer, read by drafter on the next pass)
```

The integration tests exercise the loop structure directly:

```bash
uv run pytest tests/integration/test_workflows.py::TestLoopWorkflow -v
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `LoopAgent`, and the `exit_loop` tool)
- **Tools**: `uv` (package manager), `pytest` (for the integration tests)
- **Env vars**: None required for structural tests. Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials and a GCP project configured for Gemini (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Model**: Both `drafter` and `reviewer` use `gemini-3.8-flash` (approved per the project constitution).

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Siblings:
  - [`src/workflows/sequential`](../sequential/) — linear pipeline pattern.
  - [`src/workflows/parallel`](../parallel/) — fan-out / fan-in pattern.
  - [`src/workflows/multi_agent`](../multi_agent/) — multi-agent coordination pattern.
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` contains `TestLoopWorkflow` which validates this module's structure.

## Conventions & Gotchas

- The loop only exits early when a sub-agent calls `exit_loop` (the ADK built-in tool wired into `reviewer.tools`). Without that tool, the loop will always run the full `max_iterations=5` passes.
- `drafter`'s instruction template references `{feedback}`, so on the first iteration `feedback` will be empty — sub-agents must tolerate missing prior state.
