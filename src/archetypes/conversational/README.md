---
path: src/archetypes/conversational
purpose: Conversational front-door archetype that routes user intents to specialist ADK sub-agents over A2A and calls MCP data/action tools.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.conversational.agent.root_agent
    example: "from src.archetypes.conversational.agent import root_agent"
  - kind: import
    name: src.archetypes.conversational.prompt.ROUTER_PROMPT
    example: "from src.archetypes.conversational.prompt import ROUTER_PROMPT"
depends_on:
  - google-adk
  - google-cloud-aiplatform
  - a2a-sdk
related:
  - src/archetypes
  - src/archetypes/drafting
  - src/archetypes/research
  - src/archetypes/foundational
  - src/archetypes/verification
  - src/workflows/core
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Conversational Archetype

## Purpose

This folder implements the **conversational front-door** archetype: a root `LlmAgent` that greets users, clarifies intent, and delegates each request to one of two specialist `LlmAgent` sub-agents via ADK's `sub_agents` (A2A) routing. One specialist handles factual data lookups through an MCP query tool; the other executes actions through an MCP action tool. It is the reference pattern for any agent that needs to act as a single conversational entry point in front of multiple capability-specific agents.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines `data_query_tool`, `execute_action_tool`, the `data_lookup_agent` and `task_executor_agent` specialists, and the `root_agent` router that wires them together. |
| `prompt.py` | module | Holds the `ROUTER_PROMPT`, `DATA_LOOKUP_PROMPT`, and `TASK_EXECUTOR_PROMPT` instruction strings consumed by `agent.py`. |
| `pyproject.toml` | package manifest | Declares the `aipatterns-archetype-conversational` workspace member and its `google-adk`, `google-cloud-aiplatform`, and `a2a-sdk` dependencies. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

Import `root_agent` and run it through any ADK runner. The router classifies the user's intent against its two specialists and forwards the turn; specialist responses are summarized back through the router so the user sees a single conversational thread.

```python
from src.archetypes.conversational.agent import root_agent

# root_agent is a google.adk.agents.LlmAgent with:
#   sub_agents = [data_lookup_agent, task_executor_agent]
#
# - data_lookup_agent  → wraps mcp_query_data    (factual retrieval)
# - task_executor_agent → wraps mcp_execute_action (side-effecting actions)
#
# Pass user input through your preferred ADK runner; the router will
# delegate to whichever specialist matches the intent and surface the result.
```

To override or inspect the routing behaviour, edit the prompts in `prompt.py` (`ROUTER_PROMPT` controls delegation rules; `DATA_LOOKUP_PROMPT` and `TASK_EXECUTOR_PROMPT` control specialist behaviour).

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent` and `FunctionTool`), `google-cloud-aiplatform[agent_engines,adk]`, `a2a-sdk` (Agent-to-Agent protocol primitives).
- **Tools**: `uv` (workspace-aware package manager), `pytest` (for repo-level integration tests).
- **Env vars**: Running `root_agent` end-to-end against live Vertex AI requires standard ADK credentials and a configured GCP project (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) for Gemini inference; requires a principal with `roles/aiplatform.user`. The MCP tool stubs in `src/workflows/core/tools.py` will additionally need whatever data-store and action-target permissions the real backends demand.
- **Model**: All three agents (`conversational_agent`, `data_lookup_agent`, `task_executor_agent`) use `gemini-3.8-flash`.

## Related Folders

- Parent: [`src/archetypes`](../) — catalogue of agent archetypes.
- Siblings:
  - [`src/archetypes/drafting`](../drafting/) — long-form content drafting archetype.
  - [`src/archetypes/research`](../research/) — multi-source research archetype.
  - [`src/archetypes/foundational`](../foundational/) — minimal foundational agent.
  - [`src/archetypes/verification`](../verification/) — verification/QA archetype.
- Dependencies: [`src/workflows/core`](../../workflows/core/) — provides the `mcp_query_data` and `mcp_execute_action` tool stubs imported by `agent.py`.

## Conventions & Gotchas

- The MCP tool functions (`mcp_query_data`, `mcp_execute_action`) are **stubs** living in `src/workflows/core/tools.py`. Wire them to real MCP servers before relying on this archetype in production.
- Routing is driven entirely by `ROUTER_PROMPT` plus ADK's `sub_agents` mechanism — there is no hand-written dispatch logic. Add a new specialist by appending it to `sub_agents` AND naming it explicitly in `ROUTER_PROMPT`, otherwise the router will not learn to delegate to it.
