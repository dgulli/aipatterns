---
path: src/archetypes
purpose: Catalogue of reusable ADK agent archetypes — opinionated reference templates that compose LlmAgent, SequentialAgent, ParallelAgent, and LoopAgent.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.foundational.agent.root_agent
    example: "from src.archetypes.foundational.agent import root_agent"
  - kind: import
    name: src.archetypes.conversational.agent.root_agent
    example: "from src.archetypes.conversational.agent import root_agent"
  - kind: test
    name: tests/evaluation
    example: "uv run pytest tests/evaluation -v"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src
  - src/workflows
  - tests/evaluation
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Agent Archetypes

## Purpose

This folder is the catalogue of **agent archetypes** — opinionated, runnable reference templates that show how to assemble Google ADK primitives (`LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`) into common production-shaped agents. Each subfolder is a self-contained archetype with its own `agent.py`, `prompt.py`, and `pyproject.toml`, exposing a `root_agent` symbol that can be imported and run by an ADK runner. Archetypes are starting points to fork and adapt — not abstractions to subclass.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `conversational/` | archetype | Multi-agent router: an `LlmAgent` delegates to specialist sub-agents (data lookup, task executor) over MCP tools. |
| `drafting/` | archetype | `SequentialAgent` pairing a drafter sub-agent with a reviewer sub-agent over a SharePoint MCP connector. |
| `foundational/` | archetype | Minimal single-step `SequentialAgent` wrapping one `LlmAgent` with a basic API GET tool. |
| `research/` | archetype | `ParallelAgent` fans out Vertex AI Search and Google Search grounding, then a `LoopAgent` iteratively refines the synthesis. |
| `verification/` | archetype | `LoopAgent` that iteratively validates a document against rule checks and exits when all rules pass. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Every archetype exposes a top-level `root_agent` from its `agent.py`. Import it and hand it to your preferred ADK runner.

```python
from src.archetypes.foundational.agent import root_agent as foundational_agent
from src.archetypes.conversational.agent import root_agent as conversational_agent
from src.archetypes.drafting.agent import root_agent as drafting_agent
from src.archetypes.research.agent import root_agent as research_agent
from src.archetypes.verification.agent import root_agent as verification_agent
```

To run the archetype evaluation suite:

```bash
uv run pytest tests/evaluation -v
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent`, `FunctionTool`, `google_search`), `google-cloud-aiplatform[agent_engines,adk]`.
- **Tools**: `uv` (package manager), `pytest` (for archetype evaluations).
- **Env vars**: Running an archetype end-to-end against live Vertex AI requires `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION`.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); requires a principal with `roles/aiplatform.user`. The `research` archetype additionally requires a configured Vertex AI Search data store.
- **Model**: All archetypes use `gemini-3.8-flash` (approved per the project constitution).

## Related Folders

- Parent: [`src`](../README.md) — root of the AIPatterns reference implementation.
- Sibling: [`src/workflows`](../workflows/) — pure ADK workflow patterns (parallel, sequential, loop, multi-agent) that the archetypes compose.
- Consumers: [`tests/evaluation`](../../tests/evaluation/) — archetype evaluation harness that exercises each `root_agent`.
