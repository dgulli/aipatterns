---
path: src/archetypes/drafting
purpose: Sequential ADK archetype that drafts a document from SharePoint sources, then runs a reviewer agent for completeness and consistency checks.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.drafting.agent.root_agent
    example: "from src.archetypes.drafting.agent import root_agent"
  - kind: test
    name: tests/evaluation/test_drafting.py
    example: "uv run pytest tests/evaluation/test_drafting.py -v"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src/archetypes
  - src/workflows/core
  - src/connectors/sharepoint
  - tests/evaluation
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Drafting Archetype

## Purpose

This folder implements the **drafting archetype**: a `SequentialAgent` that first synthesizes a document from enterprise financial services source data (retrieved via SharePoint MCP tools), then hands the draft to a reviewer sub-agent that checks for completeness, internal consistency, and structural correctness. It is the reference implementation of the "draft then review" pattern used to produce structured artifacts such as memos, reports, and summaries from heterogeneous source content.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines the `drafter` and `reviewer` `LlmAgent` instances and wires them into `root_agent` (a `SequentialAgent`). Binds the SharePoint MCP `FunctionTool` wrappers to the drafter. |
| `prompt.py` | module | Holds the `DRAFTING_PROMPT` and `REVIEW_PROMPT` instruction strings used by the two sub-agents. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |
| `pyproject.toml` | uv workspace member | Declares this archetype as a uv workspace member with its `google-adk` and `google-cloud-aiplatform` dependencies. |

## Usage

Import `root_agent` and run it through any ADK runner. The first sub-agent (`drafter`) calls the SharePoint MCP tools `mcp_fetch_document` and `mcp_list_files` (re-exported from `src/workflows/core/tools.py`) to pull source content, then produces a structured draft. The second sub-agent (`reviewer`) consumes the draft and emits a short review summary.

```python
from src.archetypes.drafting.agent import root_agent

# root_agent is a google.adk.agents.SequentialAgent named "drafting_agent"
# with two sub-agents executed in order:
#   1. drafter   (LlmAgent, model=gemini-3.8-flash, SharePoint tools)
#   2. reviewer  (LlmAgent, model=gemini-3.8-flash, no tools)
#
# Pass the user's drafting request as input; the reviewer's output is the
# final response from the sequential workflow.
```

The evaluation tests verify the structure directly:

```bash
uv run pytest tests/evaluation/test_drafting.py -v
```

These tests assert that `root_agent` is a `SequentialAgent` named `drafting_agent`, that it has exactly two sub-agents named `drafter` and `reviewer` in that order, and that the drafter is bound to the SharePoint tools while the reviewer has none.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `SequentialAgent`, `FunctionTool`), `google-cloud-aiplatform`
- **Tools**: `uv` (workspace package manager), `pytest` (for evaluation tests)
- **Env vars**: None required for structural tests. Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`) and configured access to the SharePoint MCP backend used by `mcp_fetch_document` and `mcp_list_files`.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); requires a principal with `roles/aiplatform.user`.
- **Model**: Both sub-agents use `gemini-3.8-flash`.

## Related Folders

- Parent: [`src/archetypes`](../) — catalogue of archetype agents (drafting, research, foundational, conversational, verification).
- [`src/workflows/core`](../../workflows/core/) — provides the shared `mcp_fetch_document` and `mcp_list_files` helpers wrapped by this archetype.
- [`src/connectors/sharepoint`](../../connectors/sharepoint/) — SharePoint MCP connector that backs the document-retrieval tools.
- [`tests/evaluation`](../../../tests/evaluation/) — `test_drafting.py` validates this module's structure.

## Conventions & Gotchas

- The drafter and reviewer share the same model string (`gemini-3.8-flash`); update both together if the approved model changes.
- The SharePoint tools are wrapped as `FunctionTool` instances at import time, so importing `agent.py` will pull in `src.workflows.core.tools` — keep that module importable in any environment that loads this archetype.
