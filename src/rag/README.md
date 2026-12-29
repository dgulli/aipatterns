---
path: src/rag
purpose: Shared Vertex AI Search grounding helper that builds a configured ADK VertexAiSearchTool from project, location, and data store IDs.
languages: [python]
entry_points:
  - kind: import
    name: src.rag.vertex_ai_search.create_vertex_ai_search_tool
    example: "from src.rag.vertex_ai_search import create_vertex_ai_search_tool"
depends_on:
  - google-adk
related:
  - src
  - src/archetypes/research
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# RAG Grounding Helpers

## Purpose

This folder holds shared retrieval-augmented generation (RAG) utilities used by ADK agents in this repository. Today it contains a single helper, `create_vertex_ai_search_tool`, that assembles the fully-qualified Vertex AI Search data store resource name and returns a configured `VertexAiSearchTool`. Centralising the helper here keeps grounding wiring out of individual agent modules and gives every archetype a consistent way to attach enterprise search grounding to a Gemini agent.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `vertex_ai_search.py` | module | Defines `create_vertex_ai_search_tool`, which wraps a Vertex AI Search data store as an ADK `VertexAiSearchTool`. |
| `__init__.py` | package init | Empty marker that makes the folder an importable Python package. |

## Usage

Call `create_vertex_ai_search_tool` with your GCP project ID and the Vertex AI Search data store ID, then attach the returned tool to any ADK agent's `tools` list. The helper handles the `projects/.../locations/.../collections/.../dataStores/...` resource string for you, and accepts optional `location` (default `global`) and `collection` (default `default_collection`) overrides.

```python
from google.adk.agents import LlmAgent
from src.rag.vertex_ai_search import create_vertex_ai_search_tool

search_tool = create_vertex_ai_search_tool(
    project_id="my-gcp-project",
    data_store_id="my-data-store",
)

grounded_agent = LlmAgent(
    name="grounded_researcher",
    model="gemini-3.8-flash",
    instruction="Answer questions using the provided search tool.",
    tools=[search_tool],
)
```

The research archetype (`src/archetypes/research/agent.py`) is the current consumer and shows the same wiring against environment-driven configuration.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `google.adk.tools.VertexAiSearchTool`)
- **Env vars**: None read directly by this module. Callers typically supply `project_id` and `data_store_id` from their own configuration (for example, the research archetype reads `GOOGLE_CLOUD_PROJECT` and `VERTEX_AI_SEARCH_DATA_STORE_ID`).
- **GCP APIs / IAM**: Vertex AI Search (Discovery Engine) API. The runtime principal needs read access to the target data store (e.g. `roles/discoveryengine.viewer`) plus standard Vertex AI permissions for the calling agent.

## Related Folders

- Parent: [`src`](../) — top-level package containing all AIPatterns building blocks.
- Consumer: [`src/archetypes/research`](../archetypes/research/) — research agent that grounds responses through this helper.
