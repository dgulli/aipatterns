# Feature Specification: Sessions + Memory Bank for Conversational Archetype

**Feature Branch**: `016-sessions-memory-bank`  
**Created**: 2026-04-25  
**Status**: Implemented  
**Input**: GitHub issue #36 — add Agent Platform Sessions + Memory Bank to conversational archetype

## Context

The conversational archetype (`src/archetypes/conversational/agent.py`) currently uses in-memory
state only. Each conversation starts fresh — no turn history across reconnects, no cross-session
user memory. Agent Platform Sessions and Memory Bank reached GA in December 2025 (confirmed in
`specs/012-agent-platform-assessment/research.md §R5`).

The archetype needs an opt-in toggle: when `AGENT_ENGINE_ID` is set (production deployment),
use managed sessions via `VertexAiSessionService`. When absent (local dev, CI), fall back to
`InMemorySessionService`. This keeps CI green and developer workflows unchanged.

---

## User Scenarios & Testing

### User Story 1 — Managed sessions in production (Priority: P1)

A banking operator deploys the conversational archetype. Subsequent turns in the same conversation
are stored by Agent Platform Sessions so the agent retains context across reconnects. The
`AGENT_ENGINE_ID` env var is set in the deployment config by `deploy.yml`.

**Why this priority**: The primary value of this feature is production-grade conversation
persistence. Without it, a session drop loses all context.

**Independent Test**: Import `src.archetypes.conversational.agent`; confirm `session_service`
export is a `VertexAiSessionService` when `AGENT_ENGINE_ID` env var is set.

**Acceptance Scenarios**:

1. **Given** `AGENT_ENGINE_ID` is set and `GOOGLE_CLOUD_PROJECT` is set, **When** `agent.py` is
   imported, **Then** `session_service` is a `VertexAiSessionService` instance referencing that
   agent engine.
2. **Given** `AGENT_ENGINE_ID` is absent, **When** `agent.py` is imported, **Then**
   `session_service` is an `InMemorySessionService` (local dev / CI compatibility).
3. **Given** the `deploy.yml` workflow, **When** `deploy-agent` completes, **Then**
   `AGENT_ENGINE_ID` is written to the job output for downstream use.

---

### User Story 2 — Cross-session memory (Priority: P2)

A banking operator enables Memory Bank. User preferences captured in one session (e.g., preferred
summary style, frequent queries) are recalled in future sessions without the user repeating them.

**Why this priority**: Memory Bank multiplies the value of managed sessions. Secondary to basic
session persistence.

**Independent Test**: Import `src.archetypes.conversational.agent`; confirm `memory_service`
export is a `VertexAiMemoryBankService` when `AGENT_ENGINE_ID` env var is set.

**Acceptance Scenarios**:

1. **Given** `AGENT_ENGINE_ID` is set, **When** `agent.py` is imported, **Then** `memory_service`
   is a `VertexAiMemoryBankService` instance.
2. **Given** `AGENT_ENGINE_ID` is absent, **When** `agent.py` is imported, **Then**
   `memory_service` is `None` (Memory Bank disabled in local dev).

---

### User Story 3 — deploy.yml wires AGENT_ENGINE_ID after deploy (Priority: P1)

The `deploy.yml` workflow extracts the reasoning engine ID from the deploy output and makes it
available for subsequent workflow runs via GitHub Actions variables.

**Why this priority**: Without this, the production agent never receives `AGENT_ENGINE_ID` and
falls back to in-memory sessions permanently.

**Independent Test**: Read `deploy.yml` and confirm the `deploy-agent` job outputs `resource_id`
(the bare reasoning engine ID, not the full resource name).

**Acceptance Scenarios**:

1. **Given** `deploy-agent` completes, **When** the `register-agent` or downstream job runs,
   **Then** the reasoning engine ID is available as a step output.
2. **Given** `vars.AGENT_ENGINE_ID` is set in the GitHub Actions environment, **When**
   `deploy-agent` runs, **Then** `--agent-engine-id` is passed to `deploy_agent.py`.

---

### Edge Cases

- What if `AGENT_ENGINE_ID` is set but `GOOGLE_CLOUD_PROJECT` is absent? The
  `VertexAiSessionService` constructor will raise — this is acceptable (misconfiguration).
  `GOOGLE_CLOUD_PROJECT` is always set in Agent Runtime environments.
- What about the first deploy (chicken-and-egg)? First deploy uses `InMemorySessionService`.
  Operator sets `vars.AGENT_ENGINE_ID` after first deploy; subsequent deploys wire sessions.
- What about other archetypes? Per the assessment (R5), only `conversational` is in scope.
  `drafting` and `research` are deferred.

---

## Requirements

### Functional Requirements

- **FR-001**: `src/archetypes/conversational/agent.py` MUST export `session_service` as
  `VertexAiSessionService` when `AGENT_ENGINE_ID` env var is set, `InMemorySessionService`
  when absent.
- **FR-002**: `agent.py` MUST export `memory_service` as `VertexAiMemoryBankService` when
  `AGENT_ENGINE_ID` is set, `None` when absent.
- **FR-003**: `scripts/deploy_agent.py` MUST accept `--agent-engine-id` and write it as an
  env var (`AGENT_ENGINE_ID`) in the Agent Runtime deployment config when provided.
- **FR-004**: `deploy.yml` MUST output the bare reasoning engine ID (`resource_id`) from the
  `deploy-agent` job and pass `--agent-engine-id` when `vars.AGENT_ENGINE_ID` is set.
- **FR-005**: CI MUST pass with no GCP credentials (`AGENT_ENGINE_ID` absent = in-memory
  sessions = no external calls).

---

## Success Criteria

- **SC-001**: `tests/evaluation/test_conversational.py` passes — `session_service` export
  verified for both in-memory and managed cases.
- **SC-002**: `tests/integration/test_conversational_session_service.py` passes (or is skipped
  with `pytest.mark.skip` when `AGENT_ENGINE_ID` absent).
- **SC-003**: `uv run ruff check .` and `uv run ruff format --check .` pass.
- **SC-004**: `deploy.yml` YAML parses clean after changes.
- **SC-005**: `deploy.yml` diff shows `resource_id` output in `deploy-agent` job and
  `--agent-engine-id` conditional pass in deploy step.

## Assumptions

- `google.adk.sessions.VertexAiSessionService` and `google.adk.memory.VertexAiMemoryBankService`
  are available in the currently installed `google-adk` version.
- Agent Runtime uses `session_service` and `memory_service` module-level exports when present.
- No additional IAM changes are required — Agent Identity (feature 013) handles auth to
  Agent Platform Sessions and Memory Bank automatically.
- `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` are available as env vars in all Agent
  Runtime execution environments.
