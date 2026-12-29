---
path: src/workflows/multi_agent
purpose: Two-sided ADK A2A pattern with an orchestrator that routes between a remote expert agent and a local helper agent.
languages: [python]
entry_points:
  - kind: import
    name: src.workflows.multi_agent.agent.root_agent
    example: "from src.workflows.multi_agent.agent import root_agent"
  - kind: import
    name: src.workflows.multi_agent.server_agent.a2a_app
    example: "from src.workflows.multi_agent.server_agent import a2a_app"
  - kind: cli
    name: uvicorn
    example: "uvicorn src.workflows.multi_agent.server_agent:a2a_app --port 8001"
  - kind: test
    name: tests/integration/test_workflows.py::TestMultiAgentA2AOrchestrator
    example: "uv run pytest tests/integration/test_workflows.py::TestMultiAgentA2AOrchestrator"
depends_on:
  - google-adk
  - a2a-sdk
related:
  - src/workflows
  - src/workflows/parallel
  - src/workflows/sequential
  - src/workflows/loop
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Multi-Agent A2A Workflow

## Purpose

This folder demonstrates the complete two-sided **Agent-to-Agent (A2A)** pattern for Google ADK. One module exposes an expert `LlmAgent` (with real `FunctionTool` capabilities) as an A2A server via `to_a2a()`. The other module is an orchestrator that consumes that server through `RemoteA2aAgent` and routes user queries between the remote expert and a local helper agent. Use this pattern for cross-team agent collaboration, microservice-style decomposition, or language-agnostic agent interop over the A2A protocol.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines `remote_expert` (a `RemoteA2aAgent` pointing at `http://localhost:8001`), `local_helper` (a simple `LlmAgent`), and the `root_agent` orchestrator that routes between them via `sub_agents`. |
| `server_agent.py` | module | Defines `lookup_knowledge` and `summarize_text` `FunctionTool`s, the `expert_agent` that wields them, and `a2a_app` — the ASGI application produced by `to_a2a()` that serves the expert over A2A. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |

## Usage

The pattern requires two processes: the A2A server and the orchestrator that consumes it.

```bash
# Terminal 1: start the A2A server (binds port 8001)
uvicorn src.workflows.multi_agent.server_agent:a2a_app --port 8001

# Terminal 2: run the orchestrator (must run after the server is up)
adk web src.workflows.multi_agent.agent
```

The server publishes its agent card at `http://localhost:8001/.well-known/agent-card.json`, which `remote_expert` fetches at startup. The orchestrator's instruction tells it to delegate factual or research questions to `remote_expert` and conversational queries to `local_helper` — it never answers directly.

To import the orchestrator programmatically:

```python
from src.workflows.multi_agent.agent import root_agent

# root_agent is a google.adk.agents.LlmAgent with two sub_agents:
#   - remote_expert  (RemoteA2aAgent, talks to server_agent.py via A2A)
#   - local_helper   (LlmAgent, handles greetings and simple Q&A)
```

The integration tests exercise both halves independently:

```bash
uv run pytest tests/integration/test_workflows.py::TestMultiAgentA2AServerAgent -v
uv run pytest tests/integration/test_workflows.py::TestMultiAgentA2AOrchestrator -v
```

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `RemoteA2aAgent`, `FunctionTool`, and `google.adk.a2a.utils.agent_to_a2a.to_a2a`), `a2a-sdk` (A2A protocol implementation).
- **Tools**: `uv` (package manager), `uvicorn` (ASGI server for `a2a_app`), `pytest` (integration tests), `adk` CLI (for `adk web`).
- **Env vars**: None required for structural tests. Running the orchestrator end-to-end against live Vertex AI requires standard ADK credentials (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Model**: Both `local_helper`, `expert_agent`, and the orchestrator use `gemini-3.8-flash`.

## Related Folders

- Parent: [`src/workflows`](../) — catalogue of ADK workflow patterns.
- Siblings:
  - [`src/workflows/parallel`](../parallel/) — parallel fan-out pattern.
  - [`src/workflows/sequential`](../sequential/) — linear pipeline pattern.
  - [`src/workflows/loop`](../loop/) — iterative refinement pattern.
- Consumers: [`tests/integration`](../../../tests/integration/) — `test_workflows.py` contains `TestMultiAgentA2AServerAgent` and `TestMultiAgentA2AOrchestrator`.

## Conventions & Gotchas

- The `port=8001` argument passed to `to_a2a()` is **metadata embedded in the agent card** — it tells clients where the server lives. It does not bind a socket. You must still run `uvicorn ... --port 8001` to actually serve.
- `server_agent.py` imports `to_a2a` inside a `try/except ImportError` and sets `a2a_app = None` on failure, so the module can still be imported in environments without the A2A utilities (the structural tests rely on this).
- The orchestrator's instruction explicitly says **"Always delegate — do not answer directly"**; loosening that rule will silently break the routing pattern this folder is meant to demonstrate.
- Production A2A deployments need authentication. The current `to_a2a()` call is unauthenticated; wrap `a2a_app` with ASGI auth middleware before exposing it beyond `localhost`.
