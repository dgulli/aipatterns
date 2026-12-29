# Quickstart: Verify Sessions + Memory Bank

**Time**: ~3 minutes  
**Prerequisites**: Repo checked out, on branch `016-sessions-memory-bank`, `uv sync` run

---

## 1. Confirm in-memory fallback (no GCP credentials needed)

```bash
python3 -c "
import os
os.environ.pop('AGENT_ENGINE_ID', None)
from src.archetypes.conversational.agent import session_service, memory_service, root_agent
from google.adk.sessions import InMemorySessionService
assert isinstance(session_service, InMemorySessionService), f'Expected InMemorySessionService, got {type(session_service)}'
assert memory_service is None, f'Expected None, got {type(memory_service)}'
print('OK: in-memory fallback works')
"
```

Expected: `OK: in-memory fallback works`

---

## 2. Confirm VertexAiSessionService when AGENT_ENGINE_ID is set

```bash
AGENT_ENGINE_ID=test-id-123 GOOGLE_CLOUD_PROJECT=my-project python3 -c "
from src.archetypes.conversational.agent import session_service, memory_service
from google.adk.sessions import VertexAiSessionService
from google.adk.memory import VertexAiMemoryBankService
assert isinstance(session_service, VertexAiSessionService), f'Expected VertexAiSessionService, got {type(session_service)}'
assert isinstance(memory_service, VertexAiMemoryBankService), f'Expected VertexAiMemoryBankService, got {type(memory_service)}'
print('OK: managed services configured')
"
```

Expected: `OK: managed services configured`

---

## 3. Confirm deploy_agent.py --agent-engine-id flag exists

```bash
uv run python scripts/deploy_agent.py --help | grep agent-engine-id
```

Expected: shows `--agent-engine-id` in the help output.

---

## 4. Confirm deploy.yml exports resource_id from deploy-agent

```bash
grep -A3 "resource_id" .github/workflows/deploy.yml | head -10
```

Expected: shows `resource_id` as an output in the `deploy-agent` job and usage in a downstream
conditional `--agent-engine-id` argument.

---

## 5. Run evaluation tests (no GCP credentials)

```bash
uv run pytest tests/evaluation/test_conversational.py -v
```

Expected: all tests pass, including new `test_session_service_*` and `test_memory_service_*`
methods.

---

## 6. Run full CI checks

```bash
uv run ruff check . && \
uv run ruff format --check . && \
terraform fmt -check -recursive terraform/ && \
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))" && \
echo "All clean"
```

Expected: `All clean`

---

## 7. Live session test (requires GCP credentials + deployed agent)

```bash
AGENT_ENGINE_ID=<your-reasoning-engine-id> \
GOOGLE_CLOUD_PROJECT=my-gcp-project \
uv run pytest tests/integration/test_conversational_session_service.py -v -m live
```

Expected: passes or skips if `AGENT_ENGINE_ID` not set.
