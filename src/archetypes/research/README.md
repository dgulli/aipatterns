---
path: src/archetypes/research
purpose: ADK research archetype that fans out enterprise and public search in parallel, then iteratively refines a synthesized report.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.research.agent.root_agent
    example: "from src.archetypes.research.agent import root_agent"
  - kind: test
    name: tests/evaluation/test_research.py
    example: "uv run pytest tests/evaluation/test_research.py"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src/archetypes
  - src/archetypes/foundational
  - src/archetypes/drafting
  - src/archetypes/verification
  - src/archetypes/conversational
  - src/rag
  - tests/evaluation
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Research Archetype

## Purpose

This folder implements the **research archetype**: a composite ADK agent that performs deep data aggregation by running enterprise and public search concurrently, then iteratively refining the combined findings into a single research report. A `ParallelAgent` fans out a Vertex AI Search-grounded sub-agent and a Google Search-grounded sub-agent at the same time. A `LoopAgent` then drives a synthesis `LlmAgent` that merges, organizes, and re-searches as needed until the report emits the sentinel string `RESEARCH_COMPLETE` (or hits five iterations).

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Wires `vertex_search_agent`, `google_search_agent`, the `parallel_search` `ParallelAgent`, the `synthesis_agent`, the `refinement_loop` `LoopAgent`, and the top-level `root_agent` `SequentialAgent`. |
| `prompt.py` | module | Holds the three instruction strings: `VERTEX_SEARCH_PROMPT`, `GOOGLE_SEARCH_PROMPT`, and `SYNTHESIS_PROMPT`. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |
| `pyproject.toml` | package metadata | Workspace member declaring `google-adk` and `google-cloud-aiplatform` dependencies. |

## Usage

Import `root_agent` and run it through any ADK runner. Before running against live services, replace the two placeholder identifiers in `agent.py` (`PLACEHOLDER_PROJECT_ID` and `PLACEHOLDER_DATA_STORE_ID`) with a real GCP project and Vertex AI Search data store.

```python
# 1. Edit agent.py and replace PLACEHOLDER_PROJECT_ID and
#    PLACEHOLDER_DATA_STORE_ID with your real values before importing.

from google.adk.runners import InMemoryRunner
from google.genai import types

from src.archetypes.research.agent import root_agent

runner = InMemoryRunner(agent=root_agent, app_name="research_demo")
session = runner.session_service.create_session(
    app_name="research_demo", user_id="u1"
)

for _ in runner.run(
    user_id="u1",
    session_id=session.id,
    new_message=types.Content(
        role="user",
        parts=[types.Part(text="What is the state of the art in retrieval-augmented generation?")],
    ),
):
    pass

# refinement_loop stops when synthesis_agent emits RESEARCH_COMPLETE
# (or after max_iterations=5). The final report is in the last event's content.
```

Run the evaluation suite that exercises this archetype:

```bash
uv run pytest tests/evaluation/test_research.py
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `LoopAgent`, `ParallelAgent`, `SequentialAgent`, and `google_search`), `google-cloud-aiplatform` (Vertex AI Search backend used by `src.rag.vertex_ai_search.create_vertex_ai_search_tool`).
- **Tools**: `uv` (workspace-aware package manager), `pytest` (evaluation harness).
- **Env vars**: Standard ADK / Vertex credentials when running live (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, application default credentials).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) and Discovery Engine API (`discoveryengine.googleapis.com`) for Vertex AI Search; principal needs `roles/aiplatform.user` and `roles/discoveryengine.viewer` on the data store.
- **Model**: All three `LlmAgent` instances (`vertex_search_agent`, `google_search_agent`, `synthesis_agent`) use `gemini-3.8-flash`.

## Related Folders

- Parent: [`src/archetypes`](../) — catalogue of agent archetypes.
- Siblings:
  - [`src/archetypes/foundational`](../foundational/)
  - [`src/archetypes/drafting`](../drafting/)
  - [`src/archetypes/verification`](../verification/)
  - [`src/archetypes/conversational`](../conversational/)
- Dependency: [`src/rag`](../../rag/) — provides `create_vertex_ai_search_tool` consumed by `agent.py`.
- Consumers: [`tests/evaluation`](../../../tests/evaluation/) — `test_research.py` evaluates this archetype.

## Conventions & Gotchas

- `agent.py` constructs `vertex_search_tool` at import time using literal `PLACEHOLDER_PROJECT_ID` and `PLACEHOLDER_DATA_STORE_ID` strings. Importing this module against a live Vertex AI Search data store requires replacing those placeholders (or refactoring to read them from environment variables) before deployment.
- The synthesis loop terminates only when `synthesis_agent` emits the literal token `RESEARCH_COMPLETE`; the prompt in `prompt.py` is the contract that enforces this. Editing `SYNTHESIS_PROMPT` without preserving that sentinel will cause the `LoopAgent` to always run to its `max_iterations=5` ceiling.
