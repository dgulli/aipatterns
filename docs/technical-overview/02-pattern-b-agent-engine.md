# Pattern B: deploying agents

## What you'll learn

- The 3-phase deployment flow: Terraform, Python SDK, Discovery Engine registration
- How deploy-from-source works and why it's the right choice for CI/CD
- How Private Service Connect interfaces are provisioned during deployment
- How agents get registered with Gemini Enterprise
- How deregistration works

## The big picture

Getting an agent from source code to "users can talk to it in Gemini Enterprise" requires three phases, each using a different tool for good reason. Terraform handles infrastructure lifecycle. The Vertex AI Python SDK handles application lifecycle. The Discovery Engine REST API handles registration lifecycle. Mixing these concerns into a single tool would create brittle, hard-to-debug deployments.

Here's the full sequence:

```mermaid
sequenceDiagram
    participant Dev as Developer / CI
    participant TF as Terraform
    participant SDK as Vertex AI SDK
    participant AE as Agent Runtime
    participant PSC as PSC Interface
    participant VPC as Customer VPC
    participant DE as Discovery Engine API
    participant GE as Gemini Enterprise

    rect rgb(230, 245, 255)
    note right of Dev: Phase 1: Infrastructure (Terraform)
    Dev->>TF: terraform apply
    TF->>AE: Enable aiplatform, discoveryengine, storage APIs
    TF->>AE: Grant Vertex AI Service Agent network roles
    end

    rect rgb(230, 255, 230)
    note right of Dev: Phase 2: Agent Deploy (Python SDK)
    Dev->>SDK: deploy_agent.py --agent-dir src/archetypes/foundational
    SDK->>SDK: uv export → requirements.txt
    SDK->>AE: client.agent_engines.create(source_packages)
    AE->>AE: Build container, start HTTP server
    AE-->>SDK: reasoning_engine_id
    AE->>PSC: Provision PSC interface into network attachment
    PSC->>VPC: Private bridge (no public internet)
    end

    rect rgb(255, 245, 230)
    note right of Dev: Phase 3: Registration (Discovery Engine API)
    Dev->>DE: register_agent.py --reasoning-engine-id {id}
    DE->>DE: POST /assistants/default_assistant/agents
    DE-->>GE: Agent visible in Gemini Enterprise UI
    end
```

Let's walk through each phase.

## Phase 1: infrastructure (Terraform)

This is the work covered in [Infrastructure foundations](01-infrastructure.md). The Pattern B Terraform module (`terraform/modules/pattern-b-agent-engine/main.tf`) doesn't create agents. It creates the conditions for agents to exist:

1. **API enablement** -- activates `aiplatform.googleapis.com`, `discoveryengine.googleapis.com`, and `storage.googleapis.com`. Without these, the SDK calls in Phase 2 will fail with "API not enabled" errors.

2. **PSC IAM grants** -- the Vertex AI Service Agent needs two roles to set up the Private Service Connect interface:

```hcl
resource "google_project_iam_member" "vertex_ai_service_agent_network" {
  project = var.project_id
  role    = "roles/compute.networkUser"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
  depends_on = [google_project_service.aiplatform]
}

resource "google_project_iam_member" "vertex_ai_service_agent_network_attachment" {
  project = var.project_id
  role    = "roles/compute.networkAdmin"
  member  = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
  depends_on = [google_project_service.aiplatform]
}
```

That `service-{PROJECT_NUMBER}@gcp-sa-aiplatform.iam.gserviceaccount.com` identity is Google's internal service agent for Vertex AI. It's not a service account you create -- it exists automatically when you enable the AI Platform API. The `depends_on` ensures the API is enabled before we try to grant roles to an identity that wouldn't exist yet.

`compute.networkUser` lets the service agent use the Shared VPC network. `compute.networkAdmin` lets it accept PSC connections into the network attachment (which uses `ACCEPT_MANUAL` connection preference, as set up in the networking module). Without `networkAdmin`, the PSC interface provisioning in Phase 2 would silently fail.

Phase 1 runs once per environment. You `terraform apply`, verify the plan, and move on.

## Phase 2: agent deployment (Python SDK)

This is where agents come to life. The script is `scripts/deploy_agent.py`, and it uses the **deploy-from-source** method. Agent Runtime supports three deployment methods -- deploy from source files, deploy from a GCS bucket, or deploy from a container image. Deploy-from-source is ideal for CI/CD because it sends the source files directly to the API without requiring you to set up a staging bucket.

Here's what happens when you run:

```bash
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id my-gcp-project \
  --region us-central1 \
  --display-name "Foundational Agent"
```

### Step 1: export requirements

Agent Runtime doesn't understand `pyproject.toml` or `uv.lock`. It needs a plain `requirements.txt`. The script generates one on the fly:

```python
def export_requirements(agent_dir: Path) -> Path:
    """Export uv lockfile to requirements.txt for Agent Runtime."""
    req_file = agent_dir / "requirements.txt"
    result = subprocess.run(
        ["uv", "export", "--format", "requirements-txt", "--no-hashes"],
        cwd=agent_dir,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit(f"uv export failed for {agent_dir}: {result.stderr}")
    req_file.write_text(result.stdout)
    return req_file
```

The `--no-hashes` flag is important -- Agent Runtime's dependency installer chokes on hash-pinned requirements. The generated file is cleaned up after deployment.

### Step 2: build the config

The deployment config tells Agent Runtime everything it needs to know about your agent. Config building is handled by the pure helper `_build_deploy_config()` in `scripts/deploy_agent.py`:

```python
config = {
    "display_name": display_name,
    "description": description or f"ADK agent deployed from {agent_dir}",
    "source_packages": ["src"],
    "entrypoint_module": "src.archetypes.foundational.app",
    "entrypoint_object": "app",
    "requirements_file": str(req_file),
    "agent_framework": "google-adk",
    "class_methods": ADK_CLASS_METHODS,
    "min_instances": min_instances,
    "max_instances": max_instances,
    "identity_type": types.IdentityType.AGENT_IDENTITY,
}
```

For archetypes under `src/archetypes/<name>/`, `source_packages` bundles `["src"]`, `entrypoint_module` resolves to `src.archetypes.<name>.app`, and `entrypoint_object` is the `AdkApp(agent=root_agent)` wrapper (`app`). Leaving `AdkApp`'s session and memory builders unset lets Agent Runtime automatically wire `VertexAiSessionService` and `VertexAiMemoryBankService` via `GOOGLE_CLOUD_AGENT_ENGINE_ID` and `GOOGLE_CLOUD_AGENT_ENGINE_LOCATION` on first deploy.

`identity_type = AGENT_IDENTITY` tells the platform to provision a per-agent SPIFFE identity automatically. No custom service account is needed or passed -- the platform manages credential rotation every 24 hours.

If you pass `--network-attachment`, `_build_deploy_config()` adds PSC interface configuration:

```python
if network_attachment:
    config["psc_interface_config"] = {
        "network_attachment": network_attachment,
    }
```

This is what triggers Agent Runtime to provision the PSC interface into your VPC during deployment.

If you pass `--enable-telemetry` (which `deploy.yml` does unconditionally), three OpenTelemetry environment variables are injected:

```python
if enable_telemetry:
    config.setdefault("env_vars", {}).update({
        "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
        "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
        "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "EVENT_ONLY",
    })
```

`GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` activates Agent Runtime's built-in OTel exporter, which auto-instruments ADK tool calls, model invocations, and session events. Traces are sent to the Telemetry API (`telemetry.googleapis.com`) using the agent's Agent Identity credentials — no additional configuration in agent source code is required. See [Agent observability](../021-agent-observability.md).

### Step 3: deploy

One SDK call does all the heavy lifting:

```python
client = agentplatform.Client(project=project_id, location=region)
remote_agent = client.runtimes.create(config=config)
resource_name = remote_agent.api_resource.name
```

Behind the scenes, Agent Runtime uploads your source files, installs dependencies, builds a container, starts an HTTP server, and (if PSC is configured) provisions a network interface into your VPC. This takes a few minutes. The return value is a `reasoning_engine_id` -- you'll need this for Phase 3.

If `agentregistry.googleapis.com` is enabled in the project (which `deploy-infra` ensures), Agent Registry **automatically ingests** the new Reasoning Engine within minutes of deployment — no extra SDK call. The deployed agent appears in `gcloud agent-registry agents list` and is immediately available for Agent Gateway governance and Agent Observability topology.

### The PSC interface detail

When Agent Runtime sees `psc_interface_config` in the deployment config, it provisions a PSC interface into the network attachment you specified. This creates a private bridge between the Google-managed network (where your agent runs) and your VPC (where your MCP servers and internal services live):

```mermaid
graph LR
    subgraph "Google-Managed Network"
        AE["Agent Runtime<br/>ReasoningEngine<br/>(deployed agent)"]
    end

    subgraph "Customer VPC (Shared VPC)"
        NA["Network Attachment<br/>(from networking module)<br/>/28 PSC subnet"]
        SVC["Internal Services<br/>Cloud Run MCP servers<br/>Customer APIs"]
        CDNS["Cloud DNS<br/>agents.internal.<br/>(from cloud-dns module)"]
    end

    AE -->|"PSC Interface<br/>(provisioned by Agent Runtime<br/>using compute.networkAdmin)"| NA
    NA --> SVC
    AE -->|"DNS Peering<br/>(resolves private names)"| CDNS
    CDNS -->|"A/AAAA records"| SVC
```

Traffic between Agent Runtime and your VPC is entirely private -- it never traverses the public internet. DNS peering lets the agent resolve names like `mcp-sharepoint.agents.internal.` to the right internal IPs.

## Phase 3: registration with Gemini Enterprise

Your agent is deployed and running, but users can't see it yet. Registration links the deployed `ReasoningEngine` resource to a Gemini Enterprise application via the Discovery Engine REST API.

The script is `scripts/register_agent.py`. It uses shared auth helpers from `src/agent_registration/auth.py`:

```python
def get_auth_token() -> str:
    """Get a Bearer token via application default credentials."""
    credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
    credentials.refresh(Request())
    return credentials.token

def build_registration_url(
    project_id: str,
    app_id: str,
    endpoint_location: str = "global",
) -> str:
    """Build the Discovery Engine agent registration URL."""
    return (
        f"https://{endpoint_location}"
        f"-discoveryengine.googleapis.com"
        f"/v1alpha/projects/{project_id}/locations/global"
        f"/collections/default_collection"
        f"/engines/{app_id}"
        f"/assistants/default_assistant/agents"
    )
```

The URL structure is worth understanding. Discovery Engine organizes things hierarchically: project -> location -> collection -> engine (your Gemini app) -> assistant -> agents. The `v1alpha` version indicates this is a preview API -- it works, but the contract may change.

Registration sends a POST with the reasoning engine resource path:

```python
payload = {
    "displayName": display_name,
    "description": description,
    "adk_agent_definition": {
        "provisioned_reasoning_engine": {
            "reasoning_engine": (
                f"projects/{project_id}/locations/{reasoning_engine_location}"
                f"/reasoningEngines/{reasoning_engine_id}"
            ),
        },
    },
}
```

After this call succeeds, the agent appears in the Gemini Enterprise UI. Users can interact with it immediately.

## Deregistration

The inverse operation lives in `src/agent_registration/deregister.py`. It's a DELETE to the same URL with the agent ID appended:

```python
def deregister_agent(
    project_id: str,
    app_id: str,
    agent_id: str,
    endpoint_location: str = "global",
) -> bool:
    token = get_auth_token()
    base_url = build_registration_url(project_id, app_id, endpoint_location)
    url = f"{base_url}/{agent_id}"

    response = httpx.delete(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "X-Goog-User-Project": project_id,
        },
        timeout=30,
    )
    return response.status_code in (200, 204)
```

Deregistration removes the agent from Gemini Enterprise but does **not** destroy the underlying Agent Runtime instance. You'd need to delete the reasoning engine separately via the Vertex AI SDK. This is by design -- you might want to unregister an agent from one Gemini app and register it in another.

## Session persistence

By default, ADK uses in-memory session state. Each time a user reconnects, conversation history
is lost. For production deployments of the conversational archetype, Agent Platform Sessions
and Memory Bank provide managed persistence backed by GCP.

### How it works

`src/archetypes/conversational/agent.py` exports `session_service` and `memory_service` at
module level. Agent Runtime uses these exports when building the ADK runner:

```python
session_service = (
    VertexAiSessionService(project=PROJECT, location=LOCATION, agent_engine_id=AGENT_ENGINE_ID)
    if AGENT_ENGINE_ID
    else InMemorySessionService()          # local dev and CI
)

memory_service = (
    VertexAiMemoryBankService(project=PROJECT, location=LOCATION, agent_engine_id=AGENT_ENGINE_ID)
    if AGENT_ENGINE_ID
    else None                              # Memory Bank disabled locally
)
```

The toggle is the `AGENT_ENGINE_ID` environment variable — the reasoning engine's numeric ID
(e.g., `"1234567890"`). When absent, the archetype behaves exactly as before. When present,
every session turn is stored by Agent Platform and user memory persists across sessions.

### Wiring AGENT_ENGINE_ID at deploy time

`deploy.yml` passes `--agent-engine-id` to `scripts/deploy_agent.py` when
`vars.AGENT_ENGINE_ID` is set in the GitHub Actions environment:

```yaml
env:
  AGENT_ENGINE_ID_FLAG: ${{ vars.AGENT_ENGINE_ID != '' && format('--agent-engine-id {0}', vars.AGENT_ENGINE_ID) || '' }}
run: |
  uv run python scripts/deploy_agent.py ... $AGENT_ENGINE_ID_FLAG
```

`deploy_agent.py` writes this value as `AGENT_ENGINE_ID` in the Agent Runtime `env_variables`
config, making it available to `agent.py` at query time.

### Bootstrap

Because a new reasoning engine ID is required before managed sessions can be wired, the
first deployment runs without `AGENT_ENGINE_ID`. The `deploy-agent` job outputs `resource_id`
(the bare ID). After the first deploy, set `vars.AGENT_ENGINE_ID` in the GitHub Actions
environment to that value. All subsequent deploys automatically wire managed sessions.

---

## The full deploy pipeline

In CI/CD (`.github/workflows/deploy.yml`), all three phases run in sequence, followed by two additional jobs:

1. `terraform apply` -- infrastructure changes (if any), including enabling `agentregistry.googleapis.com`
2. `python scripts/deploy_agent.py --enable-telemetry` -- deploy the agent (with OTel env vars), capture the reasoning engine ID; Agent Registry auto-ingests the new Reasoning Engine
3. `python scripts/register_agent.py` -- register with Gemini Enterprise using the captured ID
4. `python scripts/register_binding.py` -- create an Agent Registry Binding connecting the agent to the Pattern C MCP server (gated on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`; runs after `deploy-agent` and `register-mcp-server`)
5. `bash scripts/agent-gateway/deploy.sh` -- deploy or refresh Agent Gateway resources (sandbox environment only, gated on `vars.SANDBOX_PROJECT_ID`)

The deploy script prints `RESOURCE_NAME={resource_name}` to stdout, which the CI pipeline captures and passes to the registration step. Simple, no shared state required.

## Where to go next

Now that you understand how agents get deployed, read [Pattern C: external interactions via MCP](03-pattern-c-mcp.md) to see how those agents connect to external data sources like SharePoint. Or skip ahead to [Workflow templates](04-workflow-templates.md) to learn about the ADK workflow patterns that agents are built from.

## Google Cloud references

- [Deploy an agent to Agent Runtime](https://cloud.google.com/agent-builder/agent-engine/deploy) — deploy from source files, agent object, or Developer Connect
- [Agent Runtime PSC interface](https://cloud.google.com/agent-builder/agent-engine/private-service-connect-interface) — private networking for deployed agents
- [Register ADK agents with Gemini Enterprise](https://cloud.google.com/gemini/enterprise/docs/register-and-manage-an-adk-agent) — Discovery Engine API registration
- [Agent Runtime manage overview](https://cloud.google.com/agent-builder/agent-engine/manage/overview) — list, get, delete deployed agents
- [ReasoningEngine REST API](https://cloud.google.com/vertex-ai/generative-ai/docs/reference/rest/v1/projects.locations.reasoningEngines) — underlying API resource
