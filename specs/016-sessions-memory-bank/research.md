# Research: Sessions + Memory Bank

**Branch**: `016-sessions-memory-bank`  
**Date**: 2026-04-25  
**Status**: Complete — no unknowns remain

---

## R1 — ADK VertexAiSessionService API

**Decision**: Use `google.adk.sessions.VertexAiSessionService(project, location, agent_engine_id)`.  
**Rationale**: GA since December 2025 (confirmed in `specs/012-agent-platform-assessment/research.md §R5`).
The `agentengine://` URI form is a CLI shorthand; the constructor form is used for programmatic
config from `agent.py`.  
**Source**: google-dev-knowledge query; issue #36 description

```python
from google.adk.sessions import VertexAiSessionService

session_service = VertexAiSessionService(
    project=PROJECT_ID,
    location=LOCATION,
    agent_engine_id=AGENT_ENGINE_ID,
)
```

**TDD note**: Contract test in `tests/evaluation/test_conversational.py` will verify the
`VertexAiSessionService` is importable and instantiatable with these args before implementation.

---

## R2 — ADK VertexAiMemoryBankService API

**Decision**: Use `google.adk.memory.VertexAiMemoryBankService(project, location, agent_engine_id)`.  
**Rationale**: Same GA status and same constructor signature as VertexAiSessionService.
Memory generation defaults to session-end (not per-turn) — no additional configuration needed.  
**Source**: google-dev-knowledge query; issue #36 design notes

```python
from google.adk.memory import VertexAiMemoryBankService

memory_service = VertexAiMemoryBankService(
    project=PROJECT_ID,
    location=LOCATION,
    agent_engine_id=AGENT_ENGINE_ID,
)
```

---

## R3 — Module-level exports from agent.py

**Decision**: Export `session_service` and `memory_service` at module level alongside `root_agent`.  
**Rationale**: Agent Runtime builds the ADK Runner from the agent module. It uses `session_service`
and `memory_service` module-level exports when present, passing them to `adk.Runner(...)`.
This is the documented pattern for configuring services in Agent Runtime deployments.  
**Alternatives considered**: Pass services to `root_agent` directly — rejected because
`LlmAgent` does not accept session/memory services as constructor args. Configure via env var
hints only — rejected because it does not produce a programmatically verifiable export.

---

## R4 — IAM for Sessions and Memory Bank

**Decision**: No additional IAM changes required.  
**Rationale**: The conversational archetype uses Agent Identity (feature 013). Agent Identity
principals are automatically granted access to Agent Platform Sessions and Memory Bank within
the same Agent Runtime deployment. The `terraform/modules/iam` changes from branch 013 are
sufficient.  
**Source**: GCP docs — Agent Identity permissions section (R2 of `specs/013-agent-identity/research.md`)

---

## R5 — Chicken-and-egg: AGENT_ENGINE_ID bootstrap

**Problem**: The deployed agent needs its own reasoning engine ID to configure `VertexAiSessionService`,
but the ID only exists after first deploy.  

**Decision**: Two-phase bootstrap:
1. **First deploy** (no `vars.AGENT_ENGINE_ID` set): agent deploys with `InMemorySessionService`.
   The `deploy-agent` job outputs `resource_id` (bare reasoning engine ID).
2. **Operator action**: After first deploy, CI operator sets `vars.AGENT_ENGINE_ID` in the
   GitHub Actions environment settings to the `resource_id` output value.
3. **Subsequent deploys** (`vars.AGENT_ENGINE_ID` set): `deploy.yml` passes
   `--agent-engine-id ${{ vars.AGENT_ENGINE_ID }}` to `deploy_agent.py`, which writes
   `AGENT_ENGINE_ID` as an env var in the Agent Runtime config. The deployed agent then
   uses `VertexAiSessionService`.

**Rationale**: Simplest approach. Self-referential IDs are a standard pattern in Agent Runtime
deployments. First-deploy in-memory fallback is acceptable — it uses the same code path as
local dev, so no regression risk.

---

## R6 — deploy_agent.py env_variables API

**Decision**: Add `config["env_variables"] = {"AGENT_ENGINE_ID": agent_engine_id}` in
`_build_deploy_config` when `agent_engine_id` is provided.  
**Rationale**: The Vertex AI SDK `ReasoningEngineConfig` accepts `env_variables` as a dict
of `str → str`. These are injected into the agent's Cloud Run execution environment, making
them available to `os.getenv("AGENT_ENGINE_ID")` in `agent.py` at runtime.  
**Source**: Vertex AI SDK reference — `google.cloud.aiplatform.vertexai.ReasoningEngineConfig`

**TDD note**: Contract test will verify `_build_deploy_config` includes `env_variables` key
when `--agent-engine-id` is provided and omits it when absent.

---

## R7 — Impact on existing test_conversational.py evaluation tests

**Finding**: `tests/evaluation/test_conversational.py` imports `root_agent` directly. The new
`session_service` and `memory_service` exports do not break any existing tests since they are
additive. New test methods will be added to `TestConversationalArchetypeStructure` to verify
the in-memory fallback (no `AGENT_ENGINE_ID` set in CI = `InMemorySessionService`).  
**Decision**: Extend existing evaluation test class rather than create a new file.
