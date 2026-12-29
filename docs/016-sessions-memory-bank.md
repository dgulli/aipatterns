# Branch: 016-sessions-memory-bank

> **Update (2026-12):** Under `google-cloud-aiplatform >= 2.0` (`AdkApp.set_up()`), Agent Runtime automatically injects `GOOGLE_CLOUD_AGENT_ENGINE_ID` and `GOOGLE_CLOUD_AGENT_ENGINE_LOCATION`, and `AdkApp` auto-wires `VertexAiSessionService` and `VertexAiMemoryBankService` on first deploy (falling back to in-memory services locally). The manual module-level `session_service` / `memory_service` exports and custom builders were removed from `src/archetypes/conversational/` so `AdkApp` manages both services automatically without a two-phase `AGENT_ENGINE_ID` bootstrap. The historical branch notes below preserve the original April 2026 rollout context.

This branch adds managed session persistence and cross-session memory to the conversational
archetype. When deployed with `AGENT_ENGINE_ID` set, the archetype uses Agent Platform Sessions
(`VertexAiSessionService`) instead of in-memory state, and Agent Platform Memory Bank
(`VertexAiMemoryBankService`) for persistent user preferences across sessions. Local dev and CI
continue to work without any GCP credentials — the fallback to `InMemorySessionService` is
automatic.

## Why this change

The conversational archetype previously lost all context on session drop or reconnect. For an
APRA-regulated financial services workload, this means users repeat themselves after connection interruptions
and agents cannot recall preferences from prior conversations. Agent Platform Sessions and Memory
Bank reached GA in December 2025 (assessed in feature 012). This branch activates them.

## What changed

### Before

```mermaid
flowchart LR
    A[agent.py imported] --> B[root_agent: LlmAgent]
    B --> C[InMemorySessionService\nauto-selected by ADK]
    C --> D[Session lost on\nreconnect or restart]
```

### After

```mermaid
flowchart LR
    A[agent.py imported] --> B{AGENT_ENGINE_ID set?}
    B -->|No — local dev / CI| C[session_service =\nInMemorySessionService]
    B -->|No — local dev / CI| D[memory_service = None]
    B -->|Yes — production| E[session_service =\nVertexAiSessionService]
    B -->|Yes — production| F[memory_service =\nVertexAiMemoryBankService]
    C --> G[root_agent: LlmAgent]
    D --> G
    E --> G
    F --> G
```

## Files changed

| File | Change |
|------|--------|
| `src/archetypes/conversational/agent.py` | Added `session_service` and `memory_service` module-level exports. `VertexAiSessionService` / `VertexAiMemoryBankService` when `AGENT_ENGINE_ID` is set; `InMemorySessionService` / `None` otherwise. |
| `scripts/deploy_agent.py` | Added `--agent-engine-id` optional arg. When provided, writes `{"AGENT_ENGINE_ID": <id>}` to `env_variables` in the Agent Runtime deployment config. |
| `.github/workflows/deploy.yml` | `deploy-agent` job now outputs `resource_id` (bare reasoning engine ID). Deploy step passes `--agent-engine-id` via `AGENT_ENGINE_ID_FLAG` env binding when `vars.AGENT_ENGINE_ID` is set. |
| `tests/evaluation/test_conversational.py` | Added `test_session_service_is_in_memory_by_default` and `test_memory_service_is_none_by_default` to `TestConversationalArchetypeStructure`. |
| `tests/integration/test_conversational_session_service.py` | New file. Verifies `VertexAiSessionService` is selected when `AGENT_ENGINE_ID` is monkeypatched. Live GCP test is `skipif` when `AGENT_ENGINE_ID` absent. |

## Two-phase AGENT_ENGINE_ID bootstrap

There is a chicken-and-egg dependency: the agent needs its own reasoning engine ID to configure
managed sessions, but the ID only exists after first deploy.

```mermaid
sequenceDiagram
    participant CI as CI/CD
    participant AR as Agent Runtime
    participant Op as Operator
    participant GH as GitHub Actions vars

    rect rgb(230, 245, 255)
    note over CI,AR: First deploy — no AGENT_ENGINE_ID
    CI->>AR: deploy_agent.py (no --agent-engine-id)
    AR-->>CI: resource_id = "1234567890"
    CI->>CI: output resource_id in deploy-agent job
    end

    rect rgb(255, 245, 230)
    note over Op,GH: One-time operator action
    Op->>GH: Set vars.AGENT_ENGINE_ID = "1234567890"
    end

    rect rgb(230, 255, 230)
    note over CI,AR: Subsequent deploys — sessions wired
    CI->>AR: deploy_agent.py --agent-engine-id 1234567890
    AR->>AR: Sets AGENT_ENGINE_ID env var in deployment
    AR-->>CI: Agent starts with VertexAiSessionService
    end
```

## Verification steps

### 1. Confirm in-memory fallback (no GCP credentials needed)

```bash
python3 -c "
import os
os.environ.pop('AGENT_ENGINE_ID', None)
from src.archetypes.conversational.agent import session_service, memory_service, root_agent
from google.adk.sessions import InMemorySessionService
assert isinstance(session_service, InMemorySessionService)
assert memory_service is None
print('OK: in-memory fallback works')
"
```

### 2. Confirm managed services when AGENT_ENGINE_ID is set

```bash
AGENT_ENGINE_ID=test-id-123 GOOGLE_CLOUD_PROJECT=my-project python3 -c "
from src.archetypes.conversational.agent import session_service, memory_service
from google.adk.sessions import VertexAiSessionService
from google.adk.memory import VertexAiMemoryBankService
assert isinstance(session_service, VertexAiSessionService)
assert isinstance(memory_service, VertexAiMemoryBankService)
print('OK: managed services configured')
"
```

### 3. Confirm --agent-engine-id flag in deploy_agent.py

```bash
uv run python scripts/deploy_agent.py --help | grep agent-engine-id
```

Expected: `--agent-engine-id AGENT_ENGINE_ID`

### 4. Confirm deploy.yml wiring

```bash
grep -q "resource_id" .github/workflows/deploy.yml && echo "resource_id output present"
grep -q "agent-engine-id" .github/workflows/deploy.yml && echo "agent-engine-id wiring present"
```

### 5. Run full CI checks

```bash
uv run ruff check . && \
uv run ruff format --check . && \
terraform fmt -check -recursive terraform/ && \
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))" && \
uv run pytest tests/evaluation/test_conversational.py tests/integration/test_conversational_session_service.py -v && \
echo "All clean"
```

Expected: `All clean`, all tests pass (live GCP test skipped if `AGENT_ENGINE_ID` absent).
