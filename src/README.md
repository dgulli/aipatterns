---
path: src
purpose: Python source root for the AIPatterns repository — the catalogue of agent archetypes, workflow patterns, connectors, and integration layers that compose the AI Platform & Catalog reference.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.research.agent.root_agent
    example: "from src.archetypes.research.agent import root_agent"
  - kind: import
    name: src.workflows.parallel.agent.root_agent
    example: "from src.workflows.parallel.agent import root_agent"
  - kind: test
    name: tests/
    example: "uv run pytest"
depends_on:
  - google-adk
  - google-cloud-aiplatform
  - a2a-sdk
  - fastmcp
  - httpx
  - google-auth
related:
  - tests
  - terraform
  - scripts
  - docs/technical-overview
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Python Source Tree

## Purpose

This folder is the Python source root for the AIPatterns repository. It holds the building blocks — agent archetypes, reusable workflow patterns, connectors to external systems, and integration surfaces — that the repository assembles into deployable AI Platform & Catalog reference implementations. Most folders under `src/` are Python packages, several are `uv` workspace members with their own `pyproject.toml`, and every one of them has its own README explaining the specifics.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `__init__.py` | package init | Empty marker — makes `src` an importable Python package. |
| `agent_registration/` | package | Discovery Engine helpers that register and deregister ADK agents against a Gemini Enterprise app. |
| `agy_comparison/` | package | Google Antigravity (AGY) Python SDK replicas of the Core 4 ADK patterns for side-by-side benchmarking. |
| `archetypes/` | package | Catalogue of agent archetypes (conversational, drafting, foundational, research, verification). |
| `connectors/` | package | External-system connectors (currently `sharepoint/` — a FastMCP server over Microsoft Graph). |
| `evaluation/` | package | Agent evaluation runner + test-case fixtures used by `tests/evaluation/`. |
| `integrations/` | package | Integration layers exposing agents over HTTP (`generic_ui/`, `headless/`). |
| `rag/` | package | Retrieval / grounding helpers — currently a Vertex AI Search tool factory. |
| `workflows/` | package | ADK workflow pattern templates (`core/`, `loop/`, `mcp/`, `multi_agent/`, `parallel/`, `sequential/`). |

## Usage

Import any package from the repository root using the `src.` prefix; `uv run` configures the Python path automatically from `pyproject.toml`.

```python
# Archetypes — complete agent templates
from src.archetypes.research.agent import root_agent as research_agent

# Workflow patterns — composable ADK pipelines
from src.workflows.parallel.agent import root_agent as parallel_agent

# Shared helpers
from src.rag.vertex_ai_search import create_vertex_ai_search_tool
from src.workflows.core.tools import create_api_get_tool
```

Run the full test suite (which exercises contracts, integration, and evaluation layers) from the repo root:

```bash
uv run pytest
```

Several subfolders (`src/connectors/sharepoint`, `src/archetypes/*`, `src/integrations/*`) are `uv` workspace members with their own `pyproject.toml`. Those are listed under `[tool.uv.workspace]` in the root `pyproject.toml` and are picked up automatically by `uv sync`.

## Dependencies & Environment

- **External libraries**: `google-adk`, `google-cloud-aiplatform[agent_engines,adk]`, `google-genai`, `a2a-sdk`, `fastmcp`, `httpx`, `google-auth` (declared in the root `pyproject.toml`).
- **Tools**: `uv` (package manager — mandatory per the project constitution), `pytest`, `ruff`.
- **Env vars**: `GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`, and service-specific credentials when running against live Vertex AI.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) for agent runtime; additional APIs declared by individual subfolders (Discovery Engine, Model Armor, Secret Manager) are documented in those folders' READMEs.

## Related Folders

- Parent: [`../`](../README.md) — repository root.
- Siblings:
  - [`../tests/`](../tests/) — layered test suites that exercise everything under `src/`.
  - [`../terraform/`](../terraform/) — infrastructure that deploys the agents, connectors, and supporting GCP services.
  - [`../scripts/`](../scripts/) — Bash automation and CI reproduction scripts.
  - [`../docs/technical-overview/`](../docs/technical-overview/) — architectural narrative that explains how these packages fit together.
