# Glossary

Key terms used throughout this guide, in alphabetical order.

---

**ADK (Agent Development Kit)**
Google's Python framework for building agentic AI applications. Provides agent types (`LlmAgent`, `SequentialAgent`, `LoopAgent`, `ParallelAgent`), tool abstractions, session management, and deployment to Agent Engine. The core dependency of every agent in this project.

**Agent Gateway**
The networking and governance layer for Gemini Enterprise Agent Platform (GA since June 2026). Sits between all agentic actors — clients, agents, and tools — and enforces authentication, authorization, semantic governance, and AI content safety at the network layer. Two deployment modes: Client-to-Agent (ingress, with Model Armor) and Agent-to-Anywhere (egress, with IAP SPIFFE identity enforcement, Model Armor, and private VPC connectivity). Supports VPC Service Controls via VPC connectivity templates (since September 2026) and declarative Terraform (`terraform/modules/agent-gateway/` using `hashicorp/google ~> 7.0`). See `docs/019-agent-gateway.md`.

**Agent Registry**
A GCP service (`v1` GA since June 2026) that acts as a centralized catalog for agents, MCP servers, and endpoints (including `australia-southeast1` and `australia-southeast2`). When `agentregistry.googleapis.com` is enabled, Agent Runtime deployments are automatically ingested without any SDK call, and Cloud Run MCP servers can auto-register via `--functional-type=mcp-server`. Supports explicit relationships between resources via Binding resources, Terraform management, and cross-project management boundaries (Preview). The GA REST API is at `agentregistry.googleapis.com/v1`. See `docs/020-agent-registry.md`.

**Agent Registry Binding**
A resource in Agent Registry that declares an explicit relationship between a source agent and a target resource (MCP server or endpoint). Bindings are created via `scripts/register_binding.py` in the `create-binding` deploy job. They enable Agent Gateway to enforce which tools an agent may call, and populate the multi-agent topology view in Agent Observability. Requires `roles/agentregistry.admin` to create or delete. See `docs/020-agent-registry.md`.

**Agent Engine**
The former name for the managed Vertex AI runtime that hosts ADK agents. Google rebranded this as **Agent Runtime** in 2025. The underlying GCP resource is still called `ReasoningEngine` in REST APIs and SDKs. You may see all three names used interchangeably in GCP documentation. This project uses "Agent Runtime" in all new documentation. See [Pattern B: deploying agents](02-pattern-b-agent-engine.md).

**Agent Identity**
A platform-managed per-agent SPIFFE identity provisioned automatically by Vertex AI Agent Runtime when `identity_type = AGENT_IDENTITY` is set in the deploy config. Each deployed agent receives a unique identity of the form `spiffe://agents.global.org-{ORG_ID}.system.id.goog/...` with X.509 certificates rotated every 24 hours. Introduced as GA in November 2025. Replaces the need for a custom `agent-engine-sa` service account. See [Security architecture](08-security.md) and [Infrastructure foundations](01-infrastructure.md).

**Agent Runtime**
The current name for the managed Vertex AI runtime that hosts ADK agents. Formerly called Agent Engine. You deploy agent source code to it via `client.agent_engines.create()`, and it handles serving, scaling, session state, and Agent Identity provisioning. See [Pattern B: deploying agents](02-pattern-b-agent-engine.md).

**A2A (Agent-to-Agent)**
A protocol for agents to discover and communicate with each other over HTTP. Each agent publishes an "agent card" describing its capabilities, and other agents can invoke it as a tool. Used in the multi-agent workflow template. See [Workflow templates](04-workflow-templates.md).

**Archetype**
A reusable agent blueprint designed for a specific class of task. AIPatterns defines five: foundational (general Q&A), drafting (document generation), research (information gathering), conversational (multi-turn dialogue), and verification (fact-checking). See [AI archetypes](05-archetypes.md).

**Cloud Run**
Google's serverless container platform. In this project, Cloud Run hosts MCP servers that connect agents to external systems like SharePoint. Configured with internal-only ingress so it is not reachable from the internet. See [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

**Cloud Trace**
GCP's distributed tracing service. Receives trace spans exported by Agent Runtime's built-in OTel exporter (via the Telemetry API, not directly) and by the SharePoint MCP server. Provides the Trace UI for viewing latency and call graphs. The read/UI API is `cloudtrace.googleapis.com`; the OTLP ingest endpoint is `telemetry.googleapis.com`. See **OpenTelemetry** and **Telemetry API**.

**Discovery Engine API**
The GCP API used to register agents with Gemini Enterprise. Agents are registered under an "engine" (the Gemini app) as entries in the `/assistants/default_assistant/agents` collection. See [Pattern B: deploying agents](02-pattern-b-agent-engine.md).

**FastMCP**
A Python library for building MCP servers with minimal boilerplate. You decorate functions with `@mcp.tool()` and FastMCP handles the protocol serialization. Used in the SharePoint connector. See [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

**Gemini Enterprise**
Google's enterprise AI assistant platform (part of Google Workspace). End users interact with agents through the Gemini Enterprise chat interface. Agents are registered via the Discovery Engine API. This is the "front door" for all agents in this project.

**Gemini model**
Google's family of large language models. This project uses `gemini-3.8-flash` as the default model. The pattern verifier enforces an approved model list to maintain model currency. See [CI/CD and guardrails](07-cicd-guardrails.md).

**Google Search (grounding)**
A built-in ADK tool (`google_search`) that lets agents issue live web searches via the Gemini grounding API. Used in the research archetype to retrieve current information alongside Vertex AI Search results. No API key required when used with ADK on Agent Runtime — the tool is injected as a grounding tool in the model request.

**IAM (Identity and Access Management)**
GCP's authorization system. Every API call is checked against IAM policies that bind identities (users, service accounts) to roles (sets of permissions) on resources (projects, services). This project uses least-privilege service accounts for Agent Engine, MCP servers, and CI. See [Security architecture](08-security.md).

**IAP (Identity-Aware Proxy)**
A GCP service that provides authentication and authorization at the application layer, in front of Cloud Run services or backend resources. In this project, IAP is used by Agent Gateway's egress path to enforce that only agents with valid SPIFFE identities can call out to registered MCP tools. Agent Gateway validates the SPIFFE identity against the Agent Registry Binding before allowing the call. See **Agent Gateway** and [Security architecture](08-security.md).

**LoopAgent**
An ADK agent type that repeatedly executes its sub-agents until an exit condition is met or `max_iterations` is reached. Sub-agents can call the `exit_loop` tool to break early. Used in the loop workflow template. See [Workflow templates](04-workflow-templates.md).

**MCP (Model Context Protocol)**
An open protocol that lets LLM-based applications connect to external data sources and tools. Defines a standard for tool discovery (`list_tools`), tool invocation, and transport (stdio, SSE, streamable HTTP). See [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

**Model Armor**
A GCP service that sanitizes LLM prompts and responses. Filters include RAI (responsible AI), prompt injection / jailbreak detection, malicious URI detection, and sensitive data protection (SDP). Configured via Terraform templates. See [Security architecture](08-security.md).

**Model Context Protocol**
See **MCP**.

**OpenTelemetry (OTel)**
A vendor-neutral observability framework providing APIs, SDKs, and tools for collecting distributed traces, metrics, and logs. ADK agents on Agent Runtime emit OTel data automatically via three environment variables (`GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY`, `OTEL_SEMCONV_STABILITY_OPT_IN`, `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`). The SharePoint MCP server emits OTel spans via `src/connectors/sharepoint/otel_setup.py`. See `docs/021-agent-observability.md`.

**OTLP (OpenTelemetry Protocol)**
The wire protocol for OpenTelemetry data. This project uses OTLP/gRPC over HTTPS port 443 to export trace spans to the GCP Telemetry API endpoint (`https://telemetry.googleapis.com:443/v1/traces`).

**output_key**
An ADK agent parameter that tells the agent to store its response in the session state under a specific key. This is how sequential and parallel workflows pass data between stages -- the first agent writes to `{summary}`, and the second agent reads it from its instruction template. See [Workflow templates](04-workflow-templates.md).

**ParallelAgent**
An ADK agent type that executes all its sub-agents concurrently. Each sub-agent writes to a distinct `output_key`, and an aggregator agent downstream reads all the keys. Used in the parallel workflow template. See [Workflow templates](04-workflow-templates.md).

**Pattern B**
The deployment pattern for agents running on Vertex AI Agent Engine. Includes PSC networking, DNS peering, and deploy-from-source via the Python SDK. See [Pattern B: deploying agents](02-pattern-b-agent-engine.md).

**Pattern C**
The deployment pattern for external interactions via MCP servers on Cloud Run. Includes authenticated invocation, internal-only ingress, and Workload Identity Federation for third-party auth. See [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

**Private Service Connect (PSC)**
A GCP networking feature that creates private endpoints for Google services inside your VPC. In this project, PSC provides a private network path between Agent Engine and the customer's VPC, so agent traffic never traverses the public internet. See [Infrastructure foundations](01-infrastructure.md).

**RAG (Retrieval-Augmented Generation)**
A technique where an LLM retrieves relevant documents from an external source before generating a response. In this project, RAG is implemented via MCP tools that fetch content from SharePoint or other data sources.

**ReasoningEngine**
The GCP API resource name for an Agent Engine deployment. When you deploy an agent, you get back a resource like `projects/my-project/locations/australia-southeast1/reasoningEngines/12345`. This is the handle used for invocation and registration.

**ruff**
A fast Python linter and formatter written in Rust. Used in CI for both linting (`ruff check`) and format checking (`ruff format --check`). Replaces flake8, isort, and black in a single tool.

**SequentialAgent**
An ADK agent type that executes its sub-agents one after another, in order. Each sub-agent can reference the output of earlier agents via `output_key` placeholders in its instruction. The most common workflow pattern. See [Workflow templates](04-workflow-templates.md).

**Service account**
A GCP identity used by applications (not humans). This project defines two: `mcp-server-sa` (runs MCP servers on Cloud Run) and `ci-pipeline-sa` (CI/CD operations). A former third account (`agent-engine-sa`) was removed in branch `013-agent-identity` and replaced by Agent Identity. None have JSON key files -- all authenticate via Workload Identity Federation. See [Security architecture](08-security.md).

**SPIFFE (Secure Production Identity Framework for Everyone)**
An open standard for cryptographic workload identity. Each workload receives a SPIFFE Verifiable Identity Document (SVID) containing a URI of the form `spiffe://{trust-domain}/{path}`. In this project, Agent Identity uses SPIFFE URIs (`spiffe://agents.global.org-{ORG_ID}.system.id.goog/...`) and Agent Gateway's egress path enforces identity by requiring a valid SPIFFE SVID. VPC-SC perimeters can allowlist agents by SPIFFE principal instead of project number. See **Agent Identity** and [Security architecture](08-security.md).

**Streamable HTTP**
An MCP transport that uses standard HTTP requests with streaming responses. The successor to SSE-based transport. Allows MCP servers to be deployed behind standard load balancers and proxies.

**Telemetry API**
GCP's OTLP ingest endpoint (`telemetry.googleapis.com`). Agent Runtime's built-in OTel exporter sends traces here via OTLP/gRPC. This is distinct from the Cloud Trace API (`cloudtrace.googleapis.com`), which provides the Trace UI and read API but does not accept OTLP directly. Both APIs are enabled in `terraform/modules/observability/main.tf`. See `docs/021-agent-observability.md`.

**Terraform**
HashiCorp's infrastructure-as-code tool. This project uses Terraform to provision all GCP resources: networking, IAM, Cloud Run, Model Armor, DNS, and API enablement. Organized into 11 reusable modules under `terraform/modules/`. See [Infrastructure foundations](01-infrastructure.md).

**uv**
A fast Python package manager and project tool written in Rust (by Astral, the same team behind ruff). Used throughout this project for dependency management (`uv sync`), running scripts (`uv run`), and exporting requirements (`uv export`). Replaces pip, pip-tools, and virtualenv.

**Vertex AI**
Google's managed ML platform. Agent Engine runs on Vertex AI. The `aiplatform.googleapis.com` API is the entry point for deploying and managing agents.

**Vertex AI Search**
A managed enterprise search service within Vertex AI. Used in the research archetype alongside Google Search to retrieve information from indexed internal data stores. Accessed via `create_vertex_ai_search_tool()` from `src/rag/vertex_ai_search`.

**VPC-SC (VPC Service Controls)**
A GCP security control that creates a perimeter around GCP services to prevent data exfiltration. API calls that cross the perimeter (e.g., from outside your project to BigQuery or Cloud Storage) are blocked unless explicitly allowed. In this project, VPC-SC perimeters can allowlist agents by SPIFFE principal (Agent Identity) rather than by project number, enabling fine-grained per-agent access control. Managed via `terraform/modules/vpc-sc/`. See [Security architecture](08-security.md).

**WIF (Workload Identity Federation)**
A GCP feature that lets external identities (GitHub Actions, Azure AD, AWS) authenticate to GCP without service account keys. The external identity provider issues a token, GCP validates it against a configured provider, and maps it to a GCP service account. Used for CI/CD (GitHub OIDC) and external API access (Microsoft Entra ID for SharePoint). See [Security architecture](08-security.md).

**Workload Identity Federation**
See **WIF**.
