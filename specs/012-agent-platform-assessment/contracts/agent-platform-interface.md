# Contract: Gemini Enterprise Agent Platform SDK + API Surface

**Feature**: `012-agent-platform-assessment`
**Purpose**: Documents the SDK and API surface this repo consumes from Gemini Enterprise Agent Platform, so future re-assessments can check for changes systematically.

---

## SDK: Agent Platform Python SDK (`google-cloud-aiplatform`)

**Minimum version**: `>= 1.112.0` (client-based refactor)

### Client construction
```python
from google.cloud.aiplatform import vertexai
client = vertexai.Client(project=PROJECT_ID, location=REGION)
```

### Deploy (source-file path — current pattern in `scripts/deploy_agent.py`)
```python
remote_agent = client.agent_engines.create(
    config={
        "display_name": str,
        "description": str,
        "source_packages": list[str],       # local dirs/files
        "entrypoint_module": str,           # e.g. "archetype_name.agent"
        "entrypoint_object": str,           # e.g. "root_agent"
        "requirements_file": str,
        "agent_framework": str,             # "google-adk"
        "min_instances": int,
        "max_instances": int,
        # New (to adopt in R2):
        "identity_type": types.IdentityType.AGENT_IDENTITY,  # replaces service_account
        # Legacy (to remove in R2):
        # "service_account": str,
        # PSC:
        "psc_interface_config": {
            "network_attachment": str,
            "dns_peering_configs": [{"domain": str, "target_project": str, "target_network": str}],
        },
    }
)
resource_name: str = remote_agent.api_resource.name
```

### Get + query (current pattern in `scripts/run_evaluation.py`)
```python
remote_agent = client.agent_engines.get(agent_engine_id)
session = remote_agent.create_session(user_id=str)
chunks = remote_agent.stream_query(user_id=str, session_id=str, message=str)
```

### Eval SDK (new, to adopt in R8)
```python
from vertexai import types
agent_dataset = pd.DataFrame({"prompt": [...], "session_inputs": [...]})
dataset_with_inference = client.evals.run_inference(agent=resource_name, src=agent_dataset)
evaluation_run = client.evals.create_evaluation_run(
    dataset=dataset_with_inference,
    agent_info=types.evals.AgentInfo.load_from_agent(agent, resource_name),
    metrics=[types.RubricMetric.FINAL_RESPONSE_QUALITY, types.RubricMetric.TOOL_USE_QUALITY,
             types.RubricMetric.HALLUCINATION, types.RubricMetric.SAFETY],
    dest="gs://BUCKET/eval-results/",
)
```

---

## API: Agent Registry (`agentregistry.googleapis.com`)

**Status**: Public Preview
**Endpoint**: `https://agentregistry.googleapis.com`
**MCP endpoint**: `https://agentregistry.googleapis.com/mcp`

### Key operations (for Pattern C MCP server registration)
```
POST /v1/projects/{project}/locations/{location}/services
  body: { "agent_card_uri": str, "display_name": str, "description": str }

DELETE /v1/projects/{project}/locations/{location}/services/{service_id}
```

### IAM roles required
- `roles/agentregistry.editor` — for scripts registering/deregistering
- `roles/agentregistry.viewer` — for agents discovering tools

---

## API: Agent Identity (embedded in Agent Runtime)

**Status**: GA
**Mechanism**: Passed as `identity_type` in deploy config — no separate API call.

### SPIFFE principal format (for IAM + VPC-SC policies)
```
principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}
```

### IAM allow policy example (replaces service account grants)
```yaml
bindings:
  - role: roles/aiplatform.user
    members:
      - principal://agents.global.org-123456789.system.id.goog/resources/aiplatform/...
```

---

## API: Agent Platform Sessions (`agentengine://`)

**Status**: GA
**Integration**: ADK memory service URI or direct SDK calls.

### ADK integration
```python
# In deploy config or ADK runner:
memory_service_uri = f"agentengine://{AGENT_ENGINE_ID}"
```

### Direct SDK
```python
session = remote_agent.create_session(user_id=str, session_id=str)  # optional custom session_id
remote_agent.append_event(session_id=str, event=...)
events = remote_agent.list_events(session_id=str)
```

---

## Terraform: No new resources adopted yet

The following resources are documented here as candidates for future Terraform adoption:

| Resource | Provider | Status | Blocker |
|----------|----------|--------|---------|
| `google_network_services_agent_gateway` | hashicorp/google | Not yet in provider | Agent Gateway Private Preview |
| `google_agent_registry_service` | hashicorp/google | Not yet in provider | Agent Registry Public Preview |

These will be re-evaluated when the resources appear in `hashicorp/google >= 6.x`.
