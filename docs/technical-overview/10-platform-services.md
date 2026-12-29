# Platform services

## What you'll learn

- The four platform governance services added in branches 013–021 and what gap each one fills
- How Agent Identity, Agent Registry, Agent Gateway, and Agent Observability compose into a coherent governance stack
- The architecture and integration points of each service
- Where to find the GCP documentation for each one

---

## Overview

Four platform services were introduced across branches 013–021. Together they form a governance stack that answers four questions about every agent interaction:

```mermaid
flowchart LR
    AI["Agent Identity\n(who is the agent?)"]
    AR["Agent Registry\n(what agents and tools exist?)"]
    AGW["Agent Gateway\n(is this call allowed?)"]
    AO["Agent Observability\n(what happened?)"]

    AI --> AR --> AGW --> AO
```

Three of the four services are GA and required in any production deployment. Agent Gateway is the exception:

- Without **Agent Identity**, Agent Gateway has no principal to authenticate.
- Without **Agent Registry** Bindings, Agent Gateway cannot enforce egress governance.
- Without **Agent Gateway**, Model Armor and IAP only apply if the developer implements them in code — and can be bypassed.
- Without **Agent Observability**, you have no cross-boundary visibility into what agents actually do at runtime.

> **Agent Gateway is GA (June 2026) and optional to enable.** All four platform services — Agent Identity, Agent Registry (`v1` GA), Agent Observability, and Agent Gateway (GA, with VPC-SC support via VPC connectivity templates since September 2026) — are supported for production use. Agent Gateway is managed declaratively via `terraform/modules/agent-gateway/` (gated by `enable_agent_gateway = false` in `sandbox` until opted in) and also supports Semantic Governance Policies (GA December 2026) and Token Management Policies (Preview December 2026). See the [Agent Gateway section](#agent-gateway) below for details.

The sections below cover each service in full. For shorter "what/why/gap" summaries, see [Introduction](00-introduction.md#key-platform-services).

---

## Agent Identity

### What it is

Agent Identity is the platform-managed per-agent IAM principal provisioned automatically by Vertex AI Agent Runtime. Each deployed agent receives a unique SPIFFE identity and X.509 certificates rotated automatically every 24 hours. It reached GA in November 2025 and replaced the custom `agent-engine-sa` service account pattern.

SPIFFE (Secure Production Identity Framework for Everyone) is an open standard for workload identity — strongly attested, tied to the agent lifecycle, mapped directly to the resource URI. The principal format is:

```
spiffe://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}
```

When used in IAM allow policies:

```
principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}
```

### What it does

```mermaid
graph LR
    DEP["deploy_agent.py\nidentity_type=AGENT_IDENTITY"]
    AR["Agent Runtime\n(managed runtime)"]
    SPIFFE["SPIFFE Identity\nX.509 cert, rotated 24h"]
    IAP["IAP / IAM\nper-agent allow policy"]

    DEP -->|deploy config| AR
    AR -->|provisions| SPIFFE
    SPIFFE -->|used by| IAP
```

Set `identity_type` once in the deploy config:

```python
config = {
    # ...
    "identity_type": types.IdentityType.AGENT_IDENTITY,
}
```

The platform provisions the SPIFFE credential, rotates it every 24 hours, and presents it automatically at every network hop — to Cloud Run IAM checks (`run.invoker`), to Agent Gateway's IAP, and in VPC-SC principal allowlists. No credential management in agent code.

### Gap it filled

Before Agent Identity (branch `013-agent-identity`), all agents shared a single `agent-engine-sa` custom service account. Consequences:

- No per-agent isolation — compromising one agent's path could expose every agent's IAM grants.
- No automatic rotation — the long-lived credential required manual key management.
- Extra Terraform complexity — the SA had to be created, granted roles, and threaded through multiple modules.

Agent Identity gives each agent a cryptographic identity scoped to its own lifecycle, eliminating all three problems.

### See also

- [Security architecture — Agent Identity](08-security.md#layer-2-identity----service-accounts-iam-and-workload-identity-federation)
- [Infrastructure foundations — IAM module](01-infrastructure.md#iam-two-service-accounts-least-privilege)
- [Branch docs: 013-agent-identity](../013-agent-identity.md)
- [GCP: Agent Identity](https://cloud.google.com/agent-builder/agent-engine/agent-identity)

---

## Agent Registry

### What it is

Agent Registry (`agentregistry.googleapis.com`) is a GCP catalog service (Preview) that acts as the platform's source of truth for agents, MCP servers, endpoints, and the relationships between them. It manages four resource types:

```mermaid
graph TD
    AGENT["Agent\nauto-ingested from\nReasoning Engine"]
    MCP["McpServer\nexplicitly registered\nvia register_mcp_server.py"]
    BIND["Binding\nagent → MCP server\nvia register_binding.py"]
    EP["Endpoint\nREST API targets"]

    AGENT -->|source| BIND
    MCP -->|target| BIND
```

**Agents** are auto-ingested when `agentregistry.googleapis.com` is enabled in the project — no extra SDK call. **MCP servers** and **Endpoints** are registered explicitly. **Bindings** are created by `scripts/register_binding.py` and connect a source agent to a target resource.

### What it does

Agent Registry serves two consumers simultaneously:

1. **Agent Gateway** looks up Bindings to determine whether an agent's egress call to a specific MCP server is authorized. No Binding → no egress.
2. **Agent Observability** reads the Binding graph to render the topology view — which agents call which tools, and their health.

Creating a Binding (`create-binding` job in `deploy.yml`):

```bash
POST https://agentregistry.googleapis.com/v1/projects/{project}/locations/{location}/bindings

{
  "sourceIdentifier": "urn:agent:projects-PROJECT_NUMBER:...",
  "targetIdentifier": "urn:mcp:..."
}
```

The CI pipeline creates this automatically after both `deploy-agent` and `register-mcp-server` succeed (gated on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`).

### Gap it filled

Before Agent Registry (branch `020-agent-registry`), the relationship between an agent and the MCP server it called was implicit — visible only to the developer who wrote the code. Consequences:

- No platform-level governance: any agent could call any MCP server; authorization depended entirely on Cloud Run IAM bindings.
- No topology visibility: the Agent Observability topology view was empty.
- No Agent Gateway egress enforcement: the gateway had no allowlist to check.

### See also

- [Pattern C: MCP registration](03-pattern-c-mcp.md#agent-registry-registration)
- [Branch docs: 020-agent-registry](../020-agent-registry.md)
- [GCP: Agent Registry overview](https://cloud.google.com/agent-builder/agent-registry/overview)

---

## Agent Gateway

### What it is

Agent Gateway is the network governance layer for Gemini Enterprise Agent Platform (GA since June 2026). It sits between all agentic actors — clients, agents, and tools — and enforces authentication, authorization, semantic governance, and content safety at the network layer. You don't change agent code; the gateway intercepts traffic uniformly for all agents.

It operates in two modes:

```mermaid
flowchart TD
    subgraph "Ingress: Client → Agent"
        C["Client\n(Gemini Enterprise, Claude Code, UI)"]
        AGW_IN["Agent Gateway\ningress endpoint"]
        MA_IN["Model Armor\nprompt screening"]
        ART["Agent Runtime\nReasoningEngine"]
    end

    subgraph "Egress: Agent → MCP"
        ART2["Agent Runtime\nReasoningEngine"]
        AGW_EG["Agent Gateway\negress endpoint"]
        IAP["IAP + Context-Aware Access\nmTLS + DPoP SPIFFE validation"]
        REG_CHK["Agent Registry\nBinding lookup"]
        MA_EG["Model Armor\nresponse screening"]
        MCP["MCP Server\nCloud Run"]
    end

    C --> AGW_IN --> MA_IN --> ART
    ART2 --> AGW_EG --> IAP --> REG_CHK --> MA_EG --> MCP
```

### What it does

**Ingress (Client-to-Agent):** All inbound traffic from clients passes through Agent Gateway before reaching Agent Runtime. Model Armor screens every prompt for jailbreaks, harmful content, PII, and malicious URIs.

**Egress (Agent-to-Anywhere):** When an agent calls a MCP server, Agent Gateway:

1. Validates the agent's SPIFFE identity using **IAP + Context-Aware Access** (mTLS for transport, DPoP for proof-of-possession).
2. Checks the **Agent Registry Binding** — is this agent declared as allowed to call this MCP server? No Binding → blocked.
3. Runs **Model Armor** on the MCP response before returning it to the agent.

**IAP starts in DRY_RUN.** The initial deployment sets `iamEnforcementMode: DRY_RUN` — IAP logs every authorization decision but does not block traffic. Review the logs, confirm identity resolution is working, then activate enforcement by removing that flag from `scripts/agent-gateway/iap-request-authz-extension.yaml` and re-running `bash scripts/agent-gateway/deploy.sh`.

**Terraform-first deployment (GA):** `terraform/modules/agent-gateway/` provisions `google_network_services_agent_gateway` (ingress and egress, with optional `network_config` for private VPC connectivity and VPC-SC enforcement), `google_network_services_authz_extension`, and `google_network_security_authz_policy` using `hashicorp/google ~> 7.0`. The YAML files and `gcloud network-services agent-gateways import` script in `scripts/agent-gateway/` remain available as a CLI fallback.

**Optional adoption:** Agent Gateway can be enabled incrementally (`enable_agent_gateway = true`). No source code changes in `src/` are required whether the gateway is enabled or omitted. When running without the gateway, rely on Model Armor project floor settings (`terraform/modules/model-armor/`) and Cloud Run IAM for MCP access control.

### Gap it filled

Before Agent Gateway (branch `019-agent-gateway`):

- **Model Armor** was a developer concern — only applied if the developer implemented it in agent code. A misconfigured agent could bypass it entirely.
- **Agent-to-MCP authorization** was enforced only by Cloud Run IAM bindings, with no network-layer interception and no content screening on responses.
- **Identity enforcement** was implicit — agents were authenticated by SA roles, not by per-agent cryptographic identity.

Agent Gateway moves all three controls out of agent code into platform infrastructure. They apply uniformly regardless of how an agent is implemented, and they cannot be bypassed by agent code.

### See also

- [Security architecture — Layer 1b](08-security.md#layer-1b-network-governance----agent-gateway)
- [Branch docs: 019-agent-gateway](../019-agent-gateway.md)
- [GCP: Agent Gateway overview](https://cloud.google.com/agent-builder/agent-gateway/overview)

---

## Agent Observability

### What it is

Agent Observability is the Gemini Enterprise Agent Platform's suite of dashboards, distributed trace explorer, topology maps, and AI-specific metrics. It ingests OpenTelemetry (OTLP) data via the Telemetry API (`telemetry.googleapis.com`) — not from Cloud Logging — which gives it cross-boundary trace data that logging cannot provide.

### What it does

```mermaid
flowchart TD
    AR["Agent Runtime\nADK agent"]
    MCP["SharePoint MCP Server\nCloud Run"]
    TA["Telemetry API\ntelemetry.googleapis.com:443\nOTLP ingest"]
    CT["Cloud Trace\nTrace UI + read API"]
    CM["Cloud Monitoring\nOTel metrics"]
    AO["Agent Observability UI\nTopology · Traces · Models · Tools · Eval"]

    AR -->|"OTLP spans\n(3 env vars, no code change)"| TA
    MCP -->|"OTLP spans\notel_setup.py"| TA
    TA --> CT & CM & AO
```

**Distributed traces** cross the agent→MCP boundary: a single trace shows the full path from user prompt → agent reasoning → MCP tool call → response → agent reply. Latency, errors, and token usage are visible at every hop.

**Topology view** renders the agent graph using Agent Registry Binding data. Nodes are agents and MCP servers; edges are Bindings. Health and latency are overlaid on the graph.

**AI-specific metrics** derived from trace data: model call counts, total token usage per session, error rates by archetype, MCP server latency.

**No agent source code changes required.** Agent Runtime activates its built-in OTel exporter via three environment variables injected at deploy time by `deploy_agent.py --enable-telemetry`:

| Variable | Value | Purpose |
|----------|-------|---------|
| `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY` | `true` | Activates the built-in OTel exporter |
| `OTEL_SEMCONV_STABILITY_OPT_IN` | `gen_ai_latest_experimental` | Latest GenAI semantic conventions |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | `EVENT_ONLY` | Captures LLM content as OTel events |

The SharePoint MCP server additionally exports its own spans via `src/connectors/sharepoint/otel_setup.py`, enabling end-to-end distributed traces across the agent→MCP boundary.

### Gap it filled

Before Agent Observability (branch `021-agent-observability`):

- **Cloud Logging** captured raw log events per service — no cross-boundary traces.
- Debugging an agent failure required correlating logs from Agent Runtime, Cloud Run (MCP), and Discovery Engine in separate queries.
- No AI-specific metrics (token usage, model call counts) were available without custom instrumentation.
- The Agent Observability topology and traces views were empty.

Agent Observability synthesizes all of this from OTLP data, giving operators a platform-native picture rather than a generic log query interface.

### See also

- [Pattern B: deploying agents — telemetry flag](02-pattern-b-agent-engine.md#step-2-build-the-config)
- [Branch docs: 021-agent-observability](../021-agent-observability.md)
- [GCP: Agent Observability overview](https://cloud.google.com/agent-builder/agent-engine/observability)
- [GCP: Telemetry API (OTLP ingest)](https://cloud.google.com/monitoring/api/ref_v3/rest/v3/projects.timeSeries)

---

## How the four compose

A governed request flows through all four services in sequence:

```mermaid
sequenceDiagram
    participant C as Client
    participant AGW as Agent Gateway
    participant AI as Agent Identity
    participant ART as Agent Runtime
    participant AR as Agent Registry
    participant MCP as MCP Server
    participant AO as Agent Observability

    C->>AGW: prompt (ingress)
    AGW->>AGW: Model Armor screens prompt
    AGW->>ART: forward (validated)
    ART->>ART: reason (OTLP span emitted)
    ART->>AI: present SPIFFE credential
    ART->>AGW: MCP tool call (egress)
    AGW->>AI: validate SPIFFE via IAP/mTLS+DPoP
    AGW->>AR: check Binding (agent → MCP server)
    AGW->>MCP: forward (authorized)
    MCP->>AGW: tool response
    AGW->>AGW: Model Armor screens response
    AGW->>ART: return (screened)
    ART->>AGW: agent response (egress)
    AGW->>C: response (screened)
    ART->>AO: OTLP spans (async)
    MCP->>AO: OTLP spans (async)
```

Each service plays a distinct role:

| Service | Role | What it checks |
|---------|------|---------------|
| Agent Identity | Who | Cryptographic proof of agent identity (SPIFFE + mTLS + DPoP) |
| Agent Registry | What | Declared relationships — is this agent bound to this MCP server? |
| Agent Gateway | Allow? | Enforces Identity + Registry + Model Armor at the network layer |
| Agent Observability | Did what? | Records the full trace, metrics, and topology after the fact |

---

## Google Cloud references

- [Agent Identity](https://cloud.google.com/agent-builder/agent-engine/agent-identity) — per-agent SPIFFE identity, X.509 cert rotation
- [Agent Registry overview](https://cloud.google.com/agent-builder/agent-registry/overview) — catalog, Bindings, auto-ingestion
- [Agent Gateway overview](https://cloud.google.com/agent-builder/agent-gateway/overview) — ingress + egress modes, IAP, Model Armor
- [Agent Observability overview](https://cloud.google.com/agent-builder/agent-engine/observability) — topology view, traces, metrics
- [Telemetry API](https://cloud.google.com/monitoring/docs/telemetry-api-overview) — OTLP ingest endpoint
- [OpenTelemetry GenAI semantic conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/) — `gen_ai_latest_experimental` conventions used by ADK
