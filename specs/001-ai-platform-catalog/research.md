# Research: AI Platform & Catalog

**Date**: 2026-03-27
**Status**: Complete

## Key Technology Decisions

### 1. Agent Engine Deployment Method

**Decision**: Deploy agents from source files via Python SDK + REST API,
integrated into GitLab CI/CD pipeline.

**Rationale**: Agent Engine does NOT have a direct Terraform resource
(`google_vertex_ai_reasoning_engine` does not exist in the provider).
Deployment is via the Vertex AI Python SDK
(`client.agent_engines.create`) or REST API
(`projects.locations.reasoningEngines`). The "deploy from source files"
method is explicitly designed for CI/CD pipelines and IaC workflows.

**Alternatives considered**:
- Deploy from agent object (pickle-based): Not suitable for CI/CD.
- Deploy from Developer Connect: Requires Git repo link setup; adds
  complexity for GitLab workflows.
- GKE deployment: More infrastructure to manage; Agent Engine is
  the managed, recommended approach.

**Update from research agents**: The Terraform resource
`google_vertex_ai_reasoning_engine` DOES exist in the google/
google-beta providers. It can deploy agents via the pickle/GCS
method. However, the "deploy from source files" method via Python
SDK is better suited for CI/CD as it doesn't require GCS staging.
Both approaches are valid — use Terraform for infrastructure-managed
agents and Python SDK for pipeline-driven deployments.

**Implication**: Terraform handles the surrounding infrastructure (VPC,
PSC, DNS, IAM, Cloud Storage). Agent deployment can use either
`google_vertex_ai_reasoning_engine` Terraform resource (pickle-based)
or Python SDK (source-file-based, better for CI/CD).

### 2. Private Service Connect (PSC) with Agent Engine

**Decision**: Use PSC Interface for private egress from Agent Engine
into customer VPC.

**Rationale**: Agent Engine runs in Google-managed network. PSC Interface
creates a private bridge to the customer VPC via a network attachment.
Required for accessing privately hosted services and for internet access
when using VPC Service Controls.

**Key details**:
- Minimum /28 subnet for the network attachment
- Allocate 2 IPs per `max_instances`
- Network attachment created in the service project (recommended for
  Shared VPC)
- Vertex AI Service Agent needs `roles/compute.networkUser` on host
  project
- DNS peering enables service discovery via Cloud DNS private zones

**Terraform resources**:
- `google_compute_subnetwork` (for PSC subnet)
- `google_compute_network_attachment` (for PSC interface)
- `google_dns_managed_zone` + `google_dns_record_set` (for DNS peering)
- IAM bindings for service agent

### 3. Agent Registration with Gemini Enterprise

**Decision**: Use Discovery Engine REST API to register ADK agents.

**Rationale**: Registration is via the Discovery Engine API endpoint:
```
POST https://{ENDPOINT_LOCATION}-discoveryengine.googleapis.com/
  v1alpha/projects/{PROJECT_ID}/locations/global/
  collections/default_collection/engines/{APP_ID}/
  assistants/default_assistant/agents
```

**Key details**:
- Requires `roles/discoveryengine.admin` IAM role
- Discovery Engine API must be enabled
- Gemini Enterprise app must exist
- Request body includes: displayName, description, icon,
  `adk_agent_definition.provisioned_reasoning_engine.reasoning_engine`
  (the Agent Engine resource path), and optional
  `authorization_config.tool_authorizations`
- List agents: GET on same path
- Delete: DELETE with agent ID

**Python implementation**: Use `requests` or `google-auth` +
`httpx` to call the REST API. No dedicated Python SDK method
for this — it's a REST call.

**OAuth authorization for external services**: Agents accessing
external services (e.g., SharePoint) need an authorization resource:
```
POST .../authorizations?authorizationId=AUTH_ID
{
  "serverSideOauth2": {
    "clientId": "...",
    "clientSecret": "...",
    "authorizationUri": "...",
    "tokenUri": "..."
  }
}
```

### 4. Model Armor

**Decision**: Use Model Armor templates for prompt/response sanitization.

**Rationale**: Model Armor is a separate GCP service with its own
regional API (`modelarmor.LOCATION.rep.googleapis.com`). Templates
define filters: RAI (hate speech, harassment, dangerous, sexually
explicit), jailbreak detection, malicious URI, and SDP (Sensitive
Data Protection).

**Key details**:
- Python SDK: `google-cloud-modelarmor` (`modelarmor_v1`)
- Template creation: `gcloud model-armor templates create` or REST API
- Sanitize prompt: `client.sanitize_user_prompt(request)`
- Sanitize response: `client.sanitize_model_response(request)`
- Terraform resource: `google_model_armor_template` (in google and
  google-beta providers, v6.x+)
- Must use regional endpoints
- Developers must configure Model Armor in agent code — Gemini
  Enterprise console settings do NOT auto-protect ADK agents

**CI integration**: Add a guardrail step that instantiates a Model
Armor client and sanitizes test prompts/responses before deploy.

### 5. MCP Server Deployment

**Decision**: Deploy MCP servers on Cloud Run with streamable HTTP
transport.

**Rationale**: Cloud Run natively supports hosting MCP servers with
streamable HTTP transport. Official tutorial available. Can deploy
from source or container image.

**Key details**:
- Use `fastmcp` or official MCP Python SDK
- Deploy: `gcloud run deploy --source .` or Terraform
  `google_cloud_run_v2_service`
- Auth: `--no-allow-unauthenticated` + Cloud Run Invoker role
- Client auth: Cloud Run proxy or service-to-service auth
- For agent-to-MCP: deploy as sidecar or separate service
- SharePoint connector: Use WIF with Microsoft Entra ID for OAuth

**SharePoint WIF pattern** (GCP → Azure direction):
1. Create Entra ID App Registration with federated credential
   trusting GCP service account (`issuer: accounts.google.com`)
2. Grant the Entra app `Sites.Read.All` on Microsoft Graph
3. Cloud Run MCP server exchanges GCP OIDC token for Azure
   token via `azure-identity.ClientAssertionCredential`
4. Key packages: `azure-identity`, `msgraph-sdk`, `fastmcp`

**Terraform resources**:
- `google_cloud_run_v2_service` (MCP server)
- `google_cloud_run_service_iam_member` (invoker binding)
- `google_artifact_registry_repository` (container images)
- `google_iam_workload_identity_pool` (WIF pool for Entra ID)
- `google_iam_workload_identity_pool_provider` (OIDC provider)

### 6. ADK Workflow Types

**Decision**: Implement all 5 workflow types using ADK's built-in
workflow agent classes.

**Rationale**: ADK provides native workflow agent types:
- **Sequential**: `SequentialAgent` — executes subagents in order
- **Parallel**: `ParallelAgent` — fans out to subagents concurrently,
  gathers results
- **Loop**: `LoopAgent` — repeats subagent sequence until exit
  condition met
- **Multi-Agent (A2A)**: Uses Agent2Agent protocol for inter-agent
  communication across runtimes
- **MCP Integration**: ADK agents can use MCP tools natively

**ADK agent classes** (from `google.adk.agents`):
- `SequentialAgent` — sub_agents execute in order, pass data via
  `output_key` in session state
- `ParallelAgent` — sub_agents run concurrently via `run_async()`,
  results aggregated via `output_key`
- `LoopAgent` — repeats sub_agents until `max_iterations` or
  `escalate=True` in tool context
- `LlmAgent` — standard model-driven agent
- `RemoteA2aAgent` — consumes remote A2A agent by card URL

**ADK MCP integration** (`google.adk.tools.mcp_tool`):
- `McpToolset` queries MCP server for available tools, converts
  to ADK `BaseTool` instances
- `SseConnectionParams` for remote SSE/HTTP servers
- `StdioConnectionParams` for local stdio servers
- Always call `await toolset.close()` to release connections

**A2A helper** (`google.adk.a2a.utils.agent_to_a2a`):
- `to_a2a(root_agent, port=8001)` — wraps an ADK agent as an
  A2A-compatible HTTP server with agent card

**Key packages**:
- `google-adk>=1.27.5` (ADK framework)
- `a2a-sdk>=0.3.4` (for A2A patterns)
- `google-cloud-aiplatform[agent_engines,adk]>=1.112` (for Agent Engine)
- `fastmcp>=2.13.1` (MCP server framework)

### 7. RAG / Grounding Patterns

**Decision**: Implement two grounding approaches — Vertex AI Search
Grounding and Google Search Grounding.

**Rationale**: Both are native Vertex AI features:
- **Vertex AI Search Grounding**: Connect model to enterprise docs
  stored in Vertex AI Search data stores. Supports up to 10 data
  sources.
- **Google Search Grounding**: Connect model to web knowledge.
  Supports dynamic retrieval (only grounds when needed).
- **Check Grounding API**: Validates response is grounded in facts.

**ADK tools**:
- `VertexAiSearchTool(data_store_id=...)` — Vertex AI Search
  grounding for enterprise docs
- `google_search` — Google Search grounding (built-in, no infra)
- `VertexAiRagRetrieval` — RAG Engine corpus-based retrieval
  (limitation: can only be sole tool in an agent)

**Terraform resources**:
- `google_discovery_engine_data_store` (for Vertex AI Search)
- `google_discovery_engine_search_engine`
- `google_vertex_ai_rag_corpus` (for RAG Engine)

**Architecture for Research archetype**: Use `ParallelAgent` with
one sub-agent using `VertexAiSearchTool` (enterprise data) and
another using `google_search` (web data), then aggregate results.

### 8. A2A Protocol

**Decision**: Use A2A protocol for multi-agent communication,
deployed on Agent Engine or Cloud Run.

**Rationale**: A2A is an open protocol for agent interoperability.
ADK has native support via `AgentExecutor` pattern. Can be deployed
to Agent Engine with `a2a-sdk`.

**Key details**:
- Agent card: describes agent capabilities (served at `/v1/card`)
- Task lifecycle: send message → task created → updates → complete
- Auth: Google Cloud IAM / Bearer tokens
- Can register A2A agents with Gemini Enterprise via Marketplace

### 9. Agent Evaluation Framework

**Decision**: Build a pytest-based evaluation framework that tests
agent outputs against expected responses for consistent inputs.

**Rationale**: The scope requires "testing expected output against
a consistent input" as part of CI. This is essentially a contract
test for agents.

**Approach**:
- Define test cases as JSON/YAML: input prompt → expected output
  (or output patterns/criteria)
- Use the Vertex AI SDK to query the deployed agent
- Assert response meets criteria (exact match, contains keywords,
  passes Model Armor sanitization, etc.)
- Integrate as pytest suite in CI pipeline

### 10. CI/CD Platform

**Decision**: GitHub Actions for primary CI, mirrored in GitLab CI via shared `scripts/ci/` scripts.

**Rationale**: Keeping CI steps inside platform-agnostic shell scripts allows both GitHub Actions and enterprise GitLab CI runners to execute the exact same pipeline stages:
1. Lint (ruff, shellcheck, terraform validate)
2. Test (pytest — unit, integration, evaluation)
3. Security (SAST/DAST integration hooks, Model Armor checks)
4. Infrastructure (terraform plan → terraform apply)
5. Deploy (agent deployment via Python SDK)
6. Register (agent registration with Gemini Enterprise)
7. Verify (smoke test deployed agent)

### 11. Agent Starter Pack

**Decision**: Reference the Agent Starter Pack as an accelerator
but build modular Terraform and catalog code tailored to regulated FSI reference patterns.

**Rationale**: The Agent Starter Pack
(github.com/GoogleCloudPlatform/agent-starter-pack) provides
production-ready templates with Terraform, Cloud Build CI/CD,
and observability. This reference catalog additionally demonstrates
GitLab CI portability, five reusable archetypes, and explicit
Pattern B/C networking/security separation. Use it as a reference, not a fork.
