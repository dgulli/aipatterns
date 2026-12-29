# Data Model: Sessions + Memory Bank

**Feature**: `016-sessions-memory-bank`  
**Date**: 2026-04-25

---

## SessionConfig (runtime, not persisted)

The session configuration is derived at module import time from environment variables.
There is no database table or Terraform resource — all session state is managed by Agent Platform.

| Field | Type | Source | Default | Notes |
|-------|------|--------|---------|-------|
| `AGENT_ENGINE_ID` | `str \| None` | `os.getenv("AGENT_ENGINE_ID")` | `None` | Reasoning engine ID (e.g. `"1234567890"`). Absent in local dev and CI. |
| `PROJECT_ID` | `str \| None` | `os.getenv("GOOGLE_CLOUD_PROJECT")` | `None` | GCP project. Always set in Agent Runtime environments. |
| `LOCATION` | `str` | `os.getenv("GOOGLE_CLOUD_LOCATION", "australia-southeast1")` | `"australia-southeast1"` | Defaults to Sydney per constitution §I. |

---

## Service selection state machine

```mermaid
flowchart TD
    A[agent.py imported] --> B{AGENT_ENGINE_ID set?}
    B -->|No| C[session_service = InMemorySessionService]
    B -->|No| D[memory_service = None]
    B -->|Yes| E{GOOGLE_CLOUD_PROJECT set?}
    E -->|No| F[VertexAiSessionService raises — misconfiguration]
    E -->|Yes| G[session_service = VertexAiSessionService\nproject, location, agent_engine_id]
    E -->|Yes| H[memory_service = VertexAiMemoryBankService\nproject, location, agent_engine_id]
    C --> I[root_agent exported\nIn-memory sessions only]
    D --> I
    G --> J[root_agent exported\nManaged sessions + memory]
    H --> J
```

---

## Module exports

After this feature, `src/archetypes/conversational/agent.py` exports:

| Export | Type (no AGENT_ENGINE_ID) | Type (AGENT_ENGINE_ID set) |
|--------|--------------------------|---------------------------|
| `root_agent` | `LlmAgent` | `LlmAgent` (unchanged) |
| `session_service` | `InMemorySessionService` | `VertexAiSessionService` |
| `memory_service` | `None` | `VertexAiMemoryBankService` |

---

## No new persistent state

- No new Terraform resources
- No new GCS buckets or databases
- No new Secret Manager secrets
- Session records are GCP-managed, scoped to the reasoning engine ID
- Memory Bank records are GCP-managed, scoped to the reasoning engine ID and user ID
