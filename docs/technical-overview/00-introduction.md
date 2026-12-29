# Introduction

## What you'll learn

- What AIPatterns is and the problem it solves
- The two-layer architecture: AI Platform and AI Catalog
- Who this guide is for and how to navigate it
- How all the pieces fit together, from Terraform to Gemini Enterprise

## The elevator pitch

AIPatterns is a catalog of agentic AI building blocks for Google Cloud Platform. You write an agent in Python using Google's Agent Development Kit (ADK), deploy it to Vertex AI Agent Runtime, and expose it to end users through Gemini Enterprise -- Google's "front door" for enterprise AI interactions. The infrastructure is Terraform. The glue is Python and Bash. The default region is `us-central1` (for full Agent Platform service parity), and the production patterns run on a Shared VPC with Private Service Connect so traffic stays private.

If that paragraph made sense to you, great -- you'll move fast through this guide. If some of those terms are new, don't worry. That's what the next nine chapters are for.

## Who this is for

This guide is written for competent programmers who are comfortable with Python, have seen Terraform before (even if they're not experts), and want to understand how to deploy agentic AI systems on GCP in a way that would survive a security review at a bank.

You don't need to be an ADK expert. You don't need to know what Private Service Connect is yet. You definitely don't need to have opinions about Model Armor filter thresholds. We'll explain all of it.

What you *do* need: Python 3.11+, a GCP project, Terraform 1.5+, and [uv](https://docs.astral.sh/uv/) for package management. See the [README](../../README.md) for the full prerequisites list and quickstart.

## The two layers

AIPatterns has a clean separation between infrastructure and application logic. We call these Layer 1 and Layer 2.

**AI Platform (Layer 1)** is everything below the waterline. Terraform modules for networking, IAM, DNS, observability, artifact registry, model armor. Two deployment patterns: Pattern B for deploying agents to Agent Runtime, Pattern C for deploying MCP servers to Cloud Run. CI/CD pipelines with guardrails that block unapproved models and hardcoded secrets before they reach main. Agent registration automation that wires deployed agents into Gemini Enterprise via the Discovery Engine API.

**AI Catalog (Layer 2)** is everything above the waterline. Five ADK workflow templates (sequential, loop, parallel, multi-agent A2A, MCP integration). Five AI archetypes that compose those workflows with specific tools and prompts (foundational, drafting, research, conversational, verification). A SharePoint MCP connector that uses Workload Identity Federation to access Office 365 without storing credentials. RAG patterns using Vertex AI Search and Google Search grounding. Two interaction patterns for exposing agents to users (generic UI) and to other services (headless).

The key insight: Layer 1 deploys once per environment. Layer 2 is where teams build and iterate on agents. The infrastructure doesn't change when you add a new archetype. The archetypes don't care how networking works. Clean separation.

## System architecture

Here's the full picture. Take a minute to trace a request from a user in Gemini Enterprise, through Agent Gateway, through an archetype, down to a tool, and back.

```mermaid
flowchart TB
    subgraph "User Layer"
        GE[Gemini Enterprise]
        UI[Generic UI<br/>FastAPI / Cloud Run]
        HL[Headless Service<br/>FastAPI / Cloud Run]
    end

    subgraph "Platform Governance"
        AGW[Agent Gateway<br/>ingress + egress]
        AR_REG[Agent Registry<br/>catalog + bindings]
        AO[Agent Observability<br/>Telemetry API + Cloud Trace]
    end

    subgraph "Agent Layer (Vertex AI Agent Runtime)"
        AE_F[Foundational<br/>Archetype]
        AE_D[Drafting<br/>Archetype]
        AE_R[Research<br/>Archetype]
        AE_C[Conversational<br/>Archetype]
        AE_V[Verification<br/>Archetype]
    end

    subgraph "Tool Layer"
        MCP_SP[SharePoint MCP<br/>Cloud Run]
        VAS[Vertex AI Search<br/>Grounding]
        GS[Google Search<br/>Grounding]
        API[API Tools]
    end

    subgraph "Infrastructure Layer (Terraform)"
        PSC[Private Service Connect]
        DNS[Cloud DNS]
        IAM[IAM / Agent Identity]
        MA[Model Armor]
        AR[Artifact Registry]
        OBS[Cloud Logging]
    end

    subgraph "External"
        SP[SharePoint<br/>Office 365]
        ENTRA[Microsoft<br/>Entra ID]
    end

    GE & UI & HL --> AGW
    AGW --> AE_F & AE_D & AE_R & AE_C & AE_V

    AE_D --> MCP_SP
    AE_R --> VAS & GS
    AE_C --> MCP_SP
    AE_C -.->|A2A| AE_F & AE_R
    AE_V --> API
    AE_F --> API
    AGW -.->|egress governs| MCP_SP

    MCP_SP -->|WIF Token Exchange| ENTRA
    ENTRA -->|Microsoft Graph| SP

    AE_F & AE_D & AE_R & AE_C & AE_V --> PSC
    PSC --> DNS
    MA -.->|sanitize| AGW
    AR_REG -.->|lookup| AGW
    AE_F & AE_D & AE_R & AE_C & AE_V -.->|OTLP| AO
```

## Key platform services

### Gemini Enterprise is the front door

End users never interact with Agent Runtime directly. They talk to Gemini Enterprise, which routes to the appropriate archetype. The Generic UI and Headless patterns are alternative entry points for developers and services that need direct agent access. All three entry points pass through Agent Gateway before reaching Agent Runtime.

### Agent Gateway enforces security policy at the network layer

> **Optional — GA since June 2026.** Agent Gateway reached General Availability in June 2026 (with VPC Service Controls support via VPC connectivity templates added in September 2026) and is managed declaratively via `terraform/modules/agent-gateway/`. It can still be toggled off (`enable_agent_gateway = false`) without affecting the rest of the platform. See [Platform services](10-platform-services.md#agent-gateway).

Agent Gateway is a networking and governance layer that intercepts all agent communication — client-to-agent (ingress) and agent-to-MCP-server (egress) — and enforces authentication, authorization, and content safety without requiring any changes to agent code.

**Ingress:** Every prompt from Gemini Enterprise, the Generic UI, or Claude Code passes through Agent Gateway before reaching Agent Runtime. Model Armor screens it for jailbreaks, harmful content, PII, and malicious URIs.

**Egress:** When an agent calls an MCP server, Agent Gateway validates the agent's SPIFFE identity via IAP, checks whether an Agent Registry Binding authorizes the call, then runs Model Armor on the response before returning it.

**Gap it filled:** Before Agent Gateway, content safety and identity enforcement happened at the application layer — only if the developer implemented them. A misconfigured agent could call any MCP server and bypass Model Armor entirely. The gateway moves these controls into platform infrastructure, where they apply uniformly and cannot be bypassed by agent code.

### Agent Identity gives every agent its own cryptographic identity

Agent Identity is a platform-managed per-agent SPIFFE identity provisioned automatically when an agent is deployed to Agent Runtime. Each agent gets a unique identity of the form `spiffe://agents.global.org-{ORG_ID}.system.id.goog/...` with X.509 certificates rotated every 24 hours. Reached GA in November 2025. Enabled with one line in the deploy config: `"identity_type": types.IdentityType.AGENT_IDENTITY`.

This identity is used everywhere: Agent Gateway's IAP validates it on every egress call; Cloud Run's IAM checks it on every MCP invocation; VPC-SC perimeters allowlist it by SPIFFE principal.

**Gap it filled:** All agents previously shared a single `agent-engine-sa` service account. No per-agent isolation, no automatic rotation, extra Terraform complexity. Agent Identity gives each agent its own cryptographic identity scoped to its lifecycle — one credential per agent, automatically rotated, no SA to manage.

### Agent Registry is the platform's source of truth for what exists

Agent Registry (`agentregistry.googleapis.com`) is a catalog that tracks agents, MCP servers, and the Binding resources that connect them. When the API is enabled, Vertex AI Agent Runtime deployments are automatically ingested — no SDK call required. MCP servers are registered explicitly via `scripts/register_mcp_server.py`. Bindings are created by `scripts/register_binding.py` after each deploy.

Agent Registry serves two consumers: Agent Gateway uses Bindings as an allowlist for egress calls, and Agent Observability uses them to render the topology view.

**Gap it filled:** The relationship between an agent and the MCP server it called was previously implicit — visible only to the developer who wrote the code. There was no platform-level governance of "which agent is authorized to call which tool," no topology graph, and no foundation for Agent Gateway egress enforcement.

### Agent Observability gives you distributed traces, not just logs

Agent Observability is the Gemini Enterprise Agent Platform's visibility layer: topology maps, distributed trace explorer, and AI-specific metrics (token usage, model call counts, error rates). It ingests OpenTelemetry (OTLP) data via the Telemetry API — not from Cloud Logging — giving it cross-boundary trace data that logs cannot provide.

No agent source code changes are required. Agent Runtime activates its built-in OTel exporter via three environment variables injected at deploy time by `deploy_agent.py --enable-telemetry`. The SharePoint MCP server also exports spans, enabling end-to-end distributed traces across the agent→MCP boundary.

**Gap it filled:** Cloud Logging captured raw events per service, but debugging required correlating logs from Agent Runtime, Cloud Run, and Discovery Engine across separate queries. Agent Observability synthesizes cross-boundary traces and a topology graph into a single view — no log correlation needed.

### The Conversational archetype is an orchestrator

It uses the A2A (Agent-to-Agent) protocol to delegate to other archetypes. It's agents calling agents, all the way down.

### The SharePoint MCP server is the bridge to the outside world

It runs on Cloud Run, speaks MCP (Model Context Protocol) so agents can discover and call its tools, and uses Workload Identity Federation to access Microsoft 365 without storing any Azure credentials. No secrets in the codebase.

### Everything goes through PSC

Agent Runtime runs in a Google-managed network. It reaches your VPC through a Private Service Connect interface. Traffic stays private. Cloud DNS provides service discovery so agents can find MCP servers by name instead of IP.

### Model Armor sits in front of every agent

Every prompt and response gets sanitized against a template that checks for hate speech, harassment, jailbreak attempts, malicious URIs, and sensitive data leakage. Since Agent Gateway now enforces Model Armor at the network layer, this protection is uniform across all agents regardless of implementation.

## The constitution

AIPatterns follows a [constitution](../../.specify/memory/constitution.md) -- a set of non-negotiable principles that govern all development:

1. **GCP-first** -- everything on Google Cloud, `us-central1` default for full Agent Platform parity
2. **Terraform best practices** -- all infra as code, remote state, pinned versions
3. **Simplicity over abstraction** -- YAGNI, no premature abstractions
4. **Meaningful TDD** -- tests must catch real failures, not chase coverage
5. **Deployability first** -- if it can't deploy easily, it's not done
6. **Python and Bash** -- uv for packages, ruff for linting, shellcheck for bash
7. **CI and testing strategy** -- GitHub Actions must be green, not just "works locally"

These aren't aspirational. They're enforced by CI guardrails and code review. The pattern verifier will reject your PR if you use a model that isn't on the approved list. Shellcheck will fail your build if you forget `set -euo pipefail`. The constitution keeps the codebase honest.

## How to read this guide

The chapters are ordered roughly bottom-up: infrastructure first, then deployment patterns, then the catalog of workflows and archetypes, then the operational concerns (CI/CD, security, testing).

If you're an **infrastructure engineer**, start with [Infrastructure foundations](01-infrastructure.md) and [Security architecture](08-security.md). For the four governance services (Agent Identity, Agent Registry, Agent Gateway, Agent Observability), read [Platform services](10-platform-services.md).

If you're a **developer building agents**, skip to [Pattern B: deploying agents](02-pattern-b-agent-engine.md), then read [Workflow templates](04-workflow-templates.md) and [AI archetypes](05-archetypes.md).

If you're **evaluating the project** for adoption, this introduction plus [CI/CD and guardrails](07-cicd-guardrails.md) and [Testing strategy](09-testing.md) will give you confidence in the operational maturity.

If you're **connecting to external systems**, [Pattern C: external interactions via MCP](03-pattern-c-mcp.md) walks through the SharePoint connector end to end.

Every chapter is self-contained but cross-references others. Read linearly or jump around -- either way works.

## Where to go next

Start with [Infrastructure foundations](01-infrastructure.md) to understand the Terraform modules that make everything else possible. Or, if you already have the infrastructure deployed, jump straight to [Pattern B: deploying agents](02-pattern-b-agent-engine.md) to get your first agent running.
