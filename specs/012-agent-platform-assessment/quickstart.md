# Quickstart: Reproduce the Agent Platform Assessment

**Feature**: `012-agent-platform-assessment`
**Time to reproduce**: ~20 minutes
**Prerequisites**: `gcloud` CLI, `uv`, Python 3.11+, access to `my-gcp-project` GCP project

This guide lets a reader independently verify the key claims in `research.md` against the live Gemini Enterprise Agent Platform APIs.

---

## §1. Verify SDK version compliance

Confirm our scripts are on the new client-based API (research.md §R1):

```bash
# From repo root
uv run python -c "
import google.cloud.aiplatform as aip
print('SDK version:', aip.__version__)
# Should be >= 1.112.0

from google.cloud.aiplatform import vertexai
client = vertexai.Client(project='my-gcp-project', location='australia-southeast1')
print('Client-based API: OK —', type(client))
"
```

Expected: version >= 1.112.0, no import errors.

---

## §2. Verify Agent Identity is available (research.md §R2)

```bash
uv run python -c "
from google.cloud.aiplatform import vertexai
from vertexai import types
print('AGENT_IDENTITY available:', types.IdentityType.AGENT_IDENTITY)
"
```

Expected: prints `IdentityType.AGENT_IDENTITY` without error.

Confirm Agent Identity documentation exists:
```bash
# Verify the API reference is reachable (conceptual check)
# Full docs: https://docs.cloud.google.com/gemini-enterprise-agent-platform/govern/agent-identity-overview
python3 -c "print('Agent Identity: GA as of Nov 2025')"
```

---

## §3. Verify Agent Gateway VPC-SC limitation (research.md §R3)

The key claim: "Agent Gateway does not support VPC Service Controls."

```bash
# Fetch the limitations section from official docs
# Source: https://docs.cloud.google.com/gemini-enterprise-agent-platform/govern/gateways/agent-gateway-overview
# Ctrl+F "VPC Service Controls" → should show: "Agent Gateway doesn't support VPC Service Controls."
# No CLI check needed — verify in browser against the linked documentation.
echo "Manual check: https://docs.cloud.google.com/gemini-enterprise-agent-platform/govern/gateways/agent-gateway-overview#limitations"
```

---

## §4. Verify Agent Registry API availability (research.md §R4)

```bash
# Enable Agent Registry API (if not already)
gcloud services list --project my-gcp-project --filter="name:agentregistry.googleapis.com" --format="value(name)"
# If empty, it's not enabled yet (expected — we haven't enabled it)

# Confirm the API endpoint is accessible (unauthenticated tool list):
curl -s -X POST https://agentregistry.googleapis.com/mcp \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"tools/list"}' | python3 -m json.tool | head -20
# Expected: a list of MCP tools (search_agents, list_mcp_servers, etc.)
```

---

## §5. Verify Sessions + Memory Bank are GA (research.md §R5)

```bash
uv run python -c "
from google.cloud.aiplatform import vertexai
client = vertexai.Client(project='my-gcp-project', location='australia-southeast1')
# List any existing agent engines to get a resource ID for testing:
engines = list(client.agent_engines.list())
print(f'Found {len(engines)} deployed agents')
if engines:
    agent = engines[0]
    # Try creating a session (Sessions GA):
    session = agent.create_session(user_id='quickstart-test')
    print('Session created:', session.id)
    agent.delete_session(session_id=session.id)
    print('Session deleted: OK')
"
```

Expected: session created and deleted without error.

---

## §6. Verify Eval SDK availability (research.md §R8)

```bash
uv run python -c "
from google.cloud.aiplatform import vertexai
from vertexai import types
client = vertexai.Client(project='my-gcp-project', location='australia-southeast1')
# Confirm client.evals is available:
print('client.evals:', type(client.evals))
# Confirm RubricMetric enum:
print('FINAL_RESPONSE_QUALITY:', types.RubricMetric.FINAL_RESPONSE_QUALITY)
print('TOOL_USE_QUALITY:', types.RubricMetric.TOOL_USE_QUALITY)
print('HALLUCINATION:', types.RubricMetric.HALLUCINATION)
print('SAFETY:', types.RubricMetric.SAFETY)
"
```

Expected: all four metrics available without error.

---

## §7. Cross-check existing scripts still work (regression)

```bash
# Verify deploy script help surface is unchanged:
uv run python scripts/deploy_agent.py --help

# Verify register script help surface is unchanged:
uv run python scripts/register_agent.py --help

# Verify eval script help surface is unchanged:
uv run python scripts/run_evaluation.py --help
```

Expected: all three print help without error.

---

## Findings log

Record deviations from expected output here when running the above:

| Step | Expected | Actual | Action |
|------|----------|--------|--------|
| §1 SDK version | >= 1.112.0 | | |
| §2 Agent Identity | AGENT_IDENTITY enum exists | | |
| §3 Agent Gateway | VPC-SC limitation confirmed | | |
| §4 Agent Registry | MCP tools/list returns tool list | | |
| §5 Sessions GA | Session create/delete succeeds | | |
| §6 Eval SDK | 4 rubric metrics available | | |
| §7 Scripts | All 3 --help commands work | | |
