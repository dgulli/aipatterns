# Research: Technical Overview Documentation Update (022)

## R1 — Agent Identity

**Decision**: Document Agent Identity as the replacement for custom `agent-engine-sa` SA.

**What it is** (sourced from Google developer docs):
Vertex AI Agent Identity is a platform-managed IAM principal assigned to each agent deployed
on Agent Runtime. It solves the problem of agents needing their own secure, auditable identity
without requiring operators to manage custom service accounts or long-lived credentials.

**How it works**:
- Each deployed agent automatically receives a SPIFFE identity:
  `spiffe://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_NAME}`
- SPIFFE (Secure Production Identity Framework for Everyone) is an open standard for
  workload identity — strongly attested, tied to the agent lifecycle, maps directly to the
  resource URI. X.509 certificates are rotated automatically (every 24 hours in practice).
- In IAM allow policies, the principal identifier follows the form:
  `principal://TRUST_DOMAIN/resources/SERVICE/RESOURCE_PATH`
- Enabled in deploy config: `"identity_type": types.IdentityType.AGENT_IDENTITY`

**Gap it fills**: Before Agent Identity, every agent shared a single `agent-engine-sa` custom
service account. This meant no per-agent isolation (compromise of one agent's credential
compromised all), no automatic rotation, and extra IAM/Terraform complexity. Agent Identity
gives each agent its own cryptographic identity scoped to its lifecycle.

**Rationale for this project**: Branch `013-agent-identity` removed `agent-engine-sa` from
Terraform and the deploy script. GA since November 2025.

---

## R2 — Agent Registry

**Decision**: Document Agent Registry as the centralized catalog and governance foundation.

**What it is** (sourced from Google developer docs):
A GCP service (Preview) that acts as a unified catalog for agents, MCP servers, tools, and
endpoints. Its purpose is to resolve fragmented tool access, isolated data, and redundant
services across complex AI deployments. It accelerates development by making existing agent
skills and MCP tools discoverable and reusable across an organisation.

**Resource types it manages**:
- **Agents**: Autonomous actors; when `agentregistry.googleapis.com` is enabled, Vertex AI
  Agent Runtime (Reasoning Engine) deployments are automatically ingested — no extra SDK calls.
- **MCP Servers**: Providers of standardized tools. Registered explicitly (e.g., via
  `scripts/register_mcp_server.py`).
- **Endpoints**: Target URLs (REST APIs) abstracted into manageable resources.
- **Bindings**: Connections and delegated access mappings between agents and targets
  (MCP servers or endpoints). Created via `scripts/register_binding.py`.

**Gap it fills**: Before Agent Registry, the relationship between an agent and the MCP server
it called was implicit — known only to the developer. There was no platform-level governance
of "which agent is allowed to call which tool." Agent Registry makes those relationships
explicit (via Bindings) and discoverable, which unlocks Agent Gateway enforcement and the
Agent Observability topology view.

**API**: `agentregistry.googleapis.com/v1alpha`. CLI: `gcloud alpha agent-registry`.

---

## R3 — Agent Gateway

**Decision**: Document Agent Gateway as the network governance and security enforcement layer.

**What it is** (sourced from Google developer docs):
A networking abstraction and central security component of the Gemini Enterprise Agent Platform.
It secures and governs all agent communication — user-to-agent, agent-to-tool, and agent-to-agent
— by enforcing auth, authz, and content safety at the network layer, without requiring complex
networking from the developer.

**Two governed access paths**:
1. **Client-to-Agent (ingress)**: Secures clients (Gemini CLI, Claude Code, browser) → agents.
   Controls which clients can access which agents. Applies Model Armor to inbound prompts.
2. **Agent-to-Anywhere (egress)**: Secures agents → MCP servers/APIs/tools anywhere (Google
   Cloud or third-party). Enforces which agents can call which tools (using Agent Registry
   Bindings as the allow list). Applies IAP SPIFFE identity enforcement.

**Security controls enforced at the gateway**:
- **mTLS + DPoP**: Context-Aware Access enforces mutual TLS for agent→gateway auth and
  Demonstrating Proof of Possession for gateway→resource auth. End-to-end cryptographic proof
  of identity without shared secrets.
- **IAP (Identity-Aware Proxy)**: Checks the agent's Agent Identity SPIFFE principal against
  IAM allow policies. Can run in audit-only DRY_RUN mode (logs decisions, no blocking) or full
  enforcement mode.
- **Model Armor integration**: Invokes a Model Armor template on all content passing through
  the gateway. Can block/redact or inspect/log.
- **Agent Registry lookup**: Uses Agent Registry Bindings to enforce which tools an agent is
  allowed to call (the Binding is the allowlist entry for egress governance).

**Gap it fills**: Before Agent Gateway, Model Armor and IAM checks happened at the application
layer (inside agent code, per-developer). There was no network-layer enforcement. A misconfigured
agent could call any MCP server and bypass content safety. Agent Gateway moves these controls
out of agent code and into the platform infrastructure — they apply uniformly to all agents
regardless of implementation.

**Private Preview caveat**: No `google_network_services_agent_gateway` Terraform resource in
`hashicorp/google ~> 6.0`. All gateway resources are deployed via YAML files imported with
`gcloud alpha/beta` commands. Terraform manages only prerequisite infrastructure (API
enablement, IAM grants, logging sink). See `scripts/agent-gateway/`.

---

## R4 — Agent Observability

**Decision**: Document Agent Observability as the OTel-powered visibility layer, not merely
enhanced logging.

**What it is** (sourced from Google developer docs):
A suite of dashboards, topology maps, trace explorer, and AI-specific metrics that give
operators a holistic view of deployed agent applications. Part of Google Cloud Observability
(Cloud Trace, Cloud Logging, Cloud Monitoring, Topology). It ingests data via the Telemetry API
— an OTLP-compatible endpoint — rather than pulling from Cloud Logging.

**What it provides**:
- **Topology view**: System-wide map of agents, MCP servers, and their connections (populated
  from Agent Registry Bindings). Shows health and performance at a glance.
- **Traces**: Execution path traces from user request through agent reasoning to tool call and
  back. Derived from OTLP spans. Allows diagnosing latency, errors, and unexpected paths.
- **Metrics**: AI-specific metrics derived from trace data — number of model calls, total
  token usage, error rates, latency. Includes MCP server metrics.
- **Evaluation data**: Prompt and response capture (`EVENT_ONLY` mode) for quality assessment
  using Gen AI evaluation service.

**How it ingests data**:
- ADK agents on Agent Runtime activate the built-in OTel exporter via three environment
  variables (set in deploy config via `--enable-telemetry`):
  - `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` — activates the exporter
  - `OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental` — latest GenAI conventions
  - `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=EVENT_ONLY` — captures LLM content
- The MCP server (SharePoint connector) exports spans via OTLP/gRPC from `otel_setup.py`,
  enabling end-to-end distributed traces across the agent→MCP boundary.
- Traces reach `telemetry.googleapis.com:443` (OTLP ingest). Cloud Trace UI reads via
  `cloudtrace.googleapis.com`. Metrics write to Cloud Monitoring via OTel exporter.

**Gap it fills**: Cloud Logging provides raw events and structured logs but no:
  - Distributed traces across agent→MCP boundaries
  - AI-specific metrics (token usage, model call counts)
  - Topology maps showing which agents call which tools
  - Connection to the platform's Agent Observability UI
Agent Observability synthesises all of this from OTel data, giving operators a platform-native
view rather than a generic log query interface.

---

## R5 — How the four services compose

The four services form a coherent platform governance stack, each layer depending on the one
below:

```
Agent Identity  →  Registry  →  Gateway  →  Observability
    (who)          (what)        (allow?)       (did what?)
```

1. **Agent Identity** establishes *who* the agent is — cryptographic, per-agent, no shared SA.
2. **Agent Registry** establishes *what* exists — agents, MCP servers, and which ones are
   explicitly bound (allowed to communicate).
3. **Agent Gateway** enforces *whether* a communication is allowed — uses Agent Identity as
   the principal and Agent Registry Bindings as the allow list.
4. **Agent Observability** records *what happened* — distributed traces across the gateway,
   topology from bindings, metrics from OTLP spans.

None of the four is optional in a production deployment:
- Without Identity, Gateway has nothing to authenticate.
- Without Registry Bindings, Gateway cannot enforce egress governance.
- Without Gateway, Model Armor and IAP only apply if the developer implements them in code.
- Without Observability, you have no visibility into what agents are actually doing.

---

## R6 — Documentation structure decision

**Decision**: Two-track update.

Track A — Update existing chapters (concise, cross-references):
- `00-introduction.md`: Update Mermaid diagram + expand "A few things to notice" into
  "Key platform services" with one sub-heading per service (what/why/gap, ~150 words each).
- `01-infrastructure.md`: No changes needed — already covers new IAM roles and OTel APIs
  inline. Cross-reference link to `10-platform-services.md` added.
- `08-security.md`: Add Agent Gateway to the defence-in-depth diagram and narrative.

Track B — New chapter for depth:
- `docs/technical-overview/10-platform-services.md`: Full chapter covering all four services
  with architecture diagrams, integration points, and GCP documentation links.
  Listed in `00-introduction.md` "How to read this guide" and the README.
