# Implementation Plan: Complete multi-agent A2A workflow template

**Branch**: `003-multi-agent-a2a-complete` | **Date**: 2026-04-01 | **Spec**: [spec.md](spec.md)
**Input**: GitHub issue #14 — Multi-Agent A2A workflow template is incomplete

## Summary

Restructure `src/workflows/multi_agent/` from a single-file
server-only skeleton into a two-file template demonstrating both
sides of the A2A protocol:

1. `server_agent.py` — LlmAgent with tools, exposed via `to_a2a()`
2. `agent.py` — Orchestrator using `RemoteA2aAgent` + local agent

Update tests and documentation to match.

## Technical Context

**Language/Version**: Python >= 3.11
**Primary Dependencies**: google-adk (RemoteA2aAgent, to_a2a),
  a2a-sdk (AgentCard, AgentSkill types)
**Testing**: pytest (structural tests, no live A2A server needed)
**Model**: gemini-3-flash-preview (per constitution Model Currency)

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| III. Simplicity | ✅ PASS | Two files, no abstraction layers |
| IV. Meaningful TDD | ✅ PASS | Tests verify structure, not mocks |
| V. Deployability | ✅ PASS | uvicorn command documented |
| VI. Python and Bash | ✅ PASS | Python, uv |
| VII. CI & Testing | ✅ PASS | Tests + CI must stay green |
| Model Currency | ✅ PASS | gemini-3-flash-preview |

## Research

### RemoteA2aAgent API

From ADK source and Google Cloud docs:

```python
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent

remote = RemoteA2aAgent(
    name="remote_expert",
    description="Expert agent via A2A",
    agent_card="http://localhost:8001/.well-known/agent-card.json",
)
```

- `RemoteA2aAgent` is used as a sub-agent of an `LlmAgent`
- The orchestrator LLM decides when to delegate based on
  the agent's `description`
- Requires `a2a-sdk>=0.3.4` in dependencies
- The `agent_card` parameter is a URL string pointing to the
  remote server's card endpoint

### to_a2a API

```python
from google.adk.a2a.utils.agent_to_a2a import to_a2a

a2a_app = to_a2a(agent=expert_agent, port=8001)
```

- Returns an ASGI app (Starlette-based)
- Auto-generates AgentCard from the agent's name, description,
  and tools
- `port` is metadata for the card, not a server binding
- Serve with: `uvicorn module:a2a_app --port 8001`

### FunctionTool API

Per ADK, `FunctionTool` only accepts `func=` parameter. Name and
description come from the function's `__name__` and docstring.

## Project Structure

```text
src/workflows/multi_agent/
├── __init__.py            # existing
├── agent.py               # REWRITE: orchestrator with RemoteA2aAgent
└── server_agent.py        # NEW: expert agent with tools + to_a2a

tests/integration/
└── test_workflows.py      # UPDATE: add orchestrator tests

docs/technical-overview/
└── 04-workflow-templates.md  # UPDATE: expand multi-agent section
```

## Files Changed

| File | Action | Description |
|------|--------|-------------|
| `src/workflows/multi_agent/agent.py` | Rewrite | Orchestrator with RemoteA2aAgent + local agent |
| `src/workflows/multi_agent/server_agent.py` | Create | Expert agent with FunctionTool + to_a2a |
| `tests/integration/test_workflows.py` | Update | Add orchestrator structure tests |
| `docs/technical-overview/04-workflow-templates.md` | Update | Expand multi-agent section with sequence diagram |
