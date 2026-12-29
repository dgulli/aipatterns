---
path: src/archetypes/foundational
purpose: Foundational ADK archetype - a single-step SequentialAgent wrapping one LlmAgent with a basic API GET tool for simple data retrieval.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.foundational.agent.root_agent
    example: "from src.archetypes.foundational.agent import root_agent"
  - kind: import
    name: src.archetypes.foundational.prompt.FOUNDATIONAL_PROMPT
    example: "from src.archetypes.foundational.prompt import FOUNDATIONAL_PROMPT"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src/archetypes
  - src/workflows/core
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Foundational Archetype

## Purpose

This folder is the simplest agent archetype in the catalog: a `SequentialAgent` that wraps a single `LlmAgent` equipped with one HTTP GET tool. It exists as the minimum-viable reference shape for "make one API call, summarize the result" tasks and as a starting template for more elaborate archetypes (drafting, research, verification, conversational). There is no multi-step orchestration, no branching, and no multi-agent coordination here on purpose.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Builds `api_get_tool` via `create_api_get_tool`, defines `llm_agent` (`LlmAgent`, model `gemini-3.8-flash`), and exposes `root_agent` as a `SequentialAgent` named `foundational_agent`. |
| `prompt.py` | module | Defines `FOUNDATIONAL_PROMPT`, the system instruction that constrains the agent to single-call API retrieval and human-readable summarization. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |
| `pyproject.toml` | manifest | Workspace member declaring `google-adk` and `google-cloud-aiplatform[agent_engines,adk]` dependencies for this archetype. |

## Usage

Import `root_agent` and run it with any ADK runner. The agent expects a natural-language prompt that maps to a single API GET call against the configured `base_url` (`https://api.example.com` by default - edit `agent.py` to point at a real endpoint).

```python
from src.archetypes.foundational.agent import root_agent

# root_agent is a google.adk.agents.SequentialAgent containing one LlmAgent
# (foundational_llm) with a single tool created by
# src.workflows.core.tools.create_api_get_tool.
#
# Pass a user query that resolves to a single GET, e.g.
#   "Fetch /status and summarize it."
```

To customize the target API, edit the `create_api_get_tool(base_url=...)` call in `agent.py`. To change the agent's behavioral guardrails, edit `FOUNDATIONAL_PROMPT` in `prompt.py`.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `SequentialAgent`), `google-cloud-aiplatform[agent_engines,adk]`
- **Internal modules**: `src.workflows.core.tools.create_api_get_tool`
- **Tools**: `uv` (workspace package manager), `pytest` (test runner), `ruff` (linter)
- **Env vars**: Standard ADK / Vertex AI credentials when run live: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`); requires a principal with `roles/aiplatform.user`
- **Model**: `gemini-3.8-flash`

## Related Folders

- Parent: [`src/archetypes`](../) - catalog of agent archetypes (drafting, research, verification, conversational, foundational).
- [`src/workflows/core`](../../workflows/core/) - source of `create_api_get_tool` used by `agent.py`.

## Conventions & Gotchas

- The default `base_url` in `agent.py` is the placeholder `https://api.example.com`. Live calls will fail until this is replaced with a real endpoint.
- The prompt explicitly forbids multi-step reasoning. Tasks needing orchestration belong in a different archetype (e.g. `research`, `verification`) or a workflow under `src/workflows/`.
- `root_agent` is wrapped in a `SequentialAgent` even though there is only one sub-agent; this keeps the archetype shape consistent with the other archetypes in this directory.
