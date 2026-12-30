# AIPatterns

A reference architecture and reusable catalog of enterprise AI agent building blocks for **Google Cloud Platform** (**Gemini Enterprise Agent Platform**, **Agent Runtime / Vertex AI Agent Engine**, and **ADK 2.x**), engineered with regulated Financial Services (FSI — e.g., APRA-aligned security controls) in mind.

> **Disclaimer:** This is a personal reference architecture and non-production sample codebase demonstrating enterprise AI agent design, infrastructure-as-code, governance, and spec-driven engineering practices. It is not an official Google product. Adapt IAM policies, VPC Service Controls perimeters, Model Armor thresholds, and secret management to your organization's threat model before deploying to production.
>
> **Data residency is out of scope:** `us-central1` is chosen as the default region because it supports the full regional Agent Platform stack (Agent Runtime, Sessions, Memory Bank, Agent Gateway, Agent Registry, full Model Armor including Malicious URI filtering, and Secure Web Proxy), with the `global` endpoint used for `gemini-3.8-flash` inference (`--model-location global`) and explicit Context Caching. Override via Terraform and CLI variables if your risk assessment requires another region.

## Capabilities Matrix

### Layer 1: AI Platform (Infrastructure, Governance & Delivery)

| Capability | Status | Implementation |
|------------|--------|----------------|
| **Living Architecture Manual** | ✅ | `docs/technical-overview/` — 12-chapter technical overview + ADRs |
| **Pattern B: Agent Runtime + PSC + Cloud DNS** | ✅ | `terraform/modules/pattern-b-agent-engine/` + Shared VPC support |
| **Networking** (PSC subnet, network attachment) | ✅ | `terraform/modules/networking/` |
| **Agent Gateway (GA)** (ingress/egress, IAP SPIFFE, Model Armor, VPC connectivity) | ✅ | `terraform/modules/agent-gateway/` |
| **Model Armor** (templates + declarative floor settings for AI Platform & MCP) | ✅ | `terraform/modules/model-armor/` |
| **VPC Service Controls** (GA Agent Identity SPIFFE ingress + Shared VPC egress) | ✅ | `terraform/modules/vpc-sc/` |
| **KMS (CMEK)** & **Secure Web Proxy** | ✅ | `terraform/modules/kms/`, `terraform/modules/secure-web-proxy/` |
| **IAM & Agent Identity** (per-agent SPIFFE `AGENT_IDENTITY`, least-privilege SAs) | ✅ | `terraform/modules/iam/`, `scripts/deploy_agent.py` |
| **Agent Registry (v1 GA)** (MCP server registration + agent-to-tool bindings) | ✅ | `scripts/register_mcp_server.py`, `scripts/register_binding.py` |
| **Gemini Enterprise Registration** (Discovery Engine API) | ✅ | `src/agent_registration/`, `scripts/register_agent.py`, `scripts/deregister_agent.py` |
| **Observability** (Telemetry API, Cloud Logging, OpenTelemetry `gen_ai` metrics/traces) | ✅ | `terraform/modules/observability/`, `scripts/deploy_agent.py` |
| **FinOps Guardrails** (labels, billing budgets, quota preferences/alerts, `google-genai` context caching) | ✅ | `terraform/modules/finops-guardrails/`, `scripts/label_agent.py`, `src/finops/` |
| **CI/CD Guardrails** (ruff, shellcheck, terraform fmt/validate, AST model/secret verifier, Model Armor CI check) | ✅ | `.github/workflows/`, `.gitlab-ci.yml`, `.github/actions/guardrails/`, `scripts/ci/` |
| **Evaluation Framework** (local criteria runner + Vertex AI `client.evals` rubric metrics) | ✅ | `src/evaluation/`, `.github/workflows/evaluate.yml` |

### Layer 2: AI Catalog (Workflows, Archetypes, Connectors & Integrations)

| Capability | Status | Implementation |
|------------|--------|----------------|
| **Pattern C: External Interactions** (Cloud Run MCP + Cloud Armor + VPC) | ✅ | `terraform/modules/pattern-c-external/` |
| **SharePoint MCP Connector** (FastMCP + WIF token exchange + OTel) | ✅ | `src/connectors/sharepoint/` |
| **RAG Grounding** (Vertex AI Search + Google Search) | ✅ | `src/rag/vertex_ai_search.py`, `google.adk.tools.google_search` |
| **Workflow: Graph (ADK 2.0)** (`Workflow` + `Agent` + deterministic Python router) | ✅ | `src/workflows/graph/agent.py` |
| **Workflow: Sequential / Loop / Parallel** (`SequentialAgent`, `LoopAgent`, `ParallelAgent`) | ✅ | `src/workflows/{sequential,loop,parallel}/agent.py` |
| **Workflow: Multi-Agent A2A** (`RemoteA2aAgent` + `to_a2a()`) | ✅ | `src/workflows/multi_agent/` |
| **Workflow: MCP Integration** (`LlmAgent` + `McpToolset`) | ✅ | `src/workflows/mcp/agent.py` |
| **Sessions & Memory** (Agent Runtime `VertexAiSessionService` + `VertexAiMemoryBankService` with in-memory fallback) | ✅ | `src/workflows/core/`, `src/archetypes/conversational/` |
| **AI as Tools: Generic UI & Headless** (FastAPI sync + async task polling, OIDC auth) | ✅ | `src/integrations/generic_ui/`, `src/integrations/headless/` |
| **5 Reference AI Archetypes** (Foundational, Drafting, Research, Conversational, Verification) | ✅ | `src/archetypes/` |
| **ADK vs. Antigravity (AGY) SDK Comparison** (Core 4 replicas + live DeepEval benchmark) | ✅ | `src/agy_comparison/`, `scripts/compare_adk_vs_agy.py`, `docs/adk-vs-agy-sdk-comparison.md` |

---

## What This Builds

**AI Platform** (Layer 1) — declarative Terraform modules (`hashicorp/google ~> 7.0`), deployment pipelines, and operational guardrails for secure, regulated enterprise agent deployments on Google Cloud.

**AI Catalog** (Layer 2) — reusable ADK 2.x workflow templates, domain archetypes, external MCP connectors, and application integration patterns that compose into production agents.

### Deployment Patterns

| Pattern | What It Does | Infrastructure |
|---------|-------------|----------------|
| **Pattern B** | Deploy ADK agents to Agent Runtime (Vertex AI Agent Engine) with PSC networking and SPIFFE Agent Identity | Terraform + Python SDK |
| **Pattern C** | Deploy authenticated MCP servers to Cloud Run for external enterprise data access | Terraform + FastMCP |

### Workflow Templates

| Template | ADK Construct | Behavior |
|----------|---------------|----------|
| **Graph (ADK 2.0)** | `Workflow` + `Agent` + `Event` | Declarative node/edge graph with deterministic Python routing |
| Sequential | `SequentialAgent` | Sub-agents execute in order, passing state via `output_key` |
| Loop | `LoopAgent` | Repeats until `exit_loop` or `max_iterations` |
| Parallel | `ParallelAgent` | Sub-agents run concurrently, results aggregated |
| Multi-Agent (A2A) | `LlmAgent` + `RemoteA2aAgent` + `to_a2a()` | Agent-to-Agent protocol over HTTP |
| MCP Integration | `LlmAgent` + `McpToolset` | Connects to remote MCP tool servers |

### AI Archetypes

| Archetype | Workflow | Tools | Purpose |
|-----------|----------|-------|---------|
| Foundational | Sequential | API GET | Baseline API interaction building block |
| Drafting | Sequential | SharePoint MCP | Document synthesis and review from enterprise data |
| Research | Parallel + Loop | Vertex AI Search + Google Search | Deep multi-source analysis with iterative refinement |
| Conversational | Multi-Agent (A2A) + Sessions/Memory Bank | MCP tools | Interactive front-door routing orchestrator |
| Verification | Loop | OCR + API + validation | Iterative rule-based document/data verification |

### Interaction Patterns

| Pattern | Runtime | Use Case |
|---------|---------|----------|
| Generic UI | FastAPI on Cloud Run | User-present: OIDC auth, session/artifact management, sync + async |
| Headless | FastAPI on Cloud Run | Service-to-agent: programmatic invocation, async task polling |

---

## Prerequisites

- GCP project with Gemini Enterprise Agent Platform / Vertex AI enabled (default region: `us-central1`)
- Python >= 3.11
- [uv](https://docs.astral.sh/uv/) (package manager)
- Terraform >= 1.5 (`hashicorp/google ~> 7.0`)
- Docker
- `gcloud` CLI authenticated

## Quickstart

```bash
# Clone and install
git clone https://github.com/dgulli/aipatterns.git
cd AIPatterns
uv sync --dev

# Configure
export PROJECT_ID="my-gcp-project"
export REGION="us-central1"
cp terraform/environments/dev/terraform.tfvars.example \
   terraform/environments/dev/terraform.tfvars
# Edit terraform.tfvars with your project details

# Deploy infrastructure
cd terraform/environments/dev
terraform init && terraform plan && terraform apply
cd ../../..

# Deploy an agent (with SPIFFE Agent Identity & OpenTelemetry enabled)
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id "$PROJECT_ID" \
  --region "$REGION" \
  --display-name "Foundational Agent" \
  --enable-telemetry

# Register with Gemini Enterprise (optional)
uv run python scripts/register_agent.py \
  --project-id "$PROJECT_ID" \
  --app-id "$GEMINI_APP_ID" \
  --agent-name "Foundational Agent" \
  --reasoning-engine-id <id-from-deploy-output>
```

## Repository Structure

```
AIPatterns/
├── terraform/                     # Infrastructure as Code (hashicorp/google ~> 7.0)
│   ├── modules/
│   │   ├── agent-gateway/           # GA Agent Gateway (ingress/egress, IAP, Model Armor, VPC)
│   │   ├── pattern-b-agent-engine/  # Agent Runtime + PSC + DNS peering
│   │   ├── pattern-c-external/      # Cloud Run MCP servers + Cloud Armor
│   │   ├── finops-guardrails/       # Labels, billing budgets, quota preferences/alerts
│   │   ├── model-armor/             # Regional templates + declarative floor settings
│   │   ├── networking/              # PSC subnet + network attachment (Shared VPC ready)
│   │   ├── iam/                     # Service accounts + least-privilege roles
│   │   ├── artifact-registry/       # Container image repo
│   │   ├── cloud-dns/               # Private DNS zones
│   │   ├── observability/           # Telemetry API, Cloud Logging + monitoring
│   │   ├── vpc-sc/                  # VPC Service Controls (GA SPIFFE Agent Identity rules)
│   │   ├── kms/                     # Customer-managed encryption keys (CMEK)
│   │   └── secure-web-proxy/        # Controlled internet egress for PSC-attached agents
│   └── environments/
│       ├── dev/                     # Regulated FSI dev environment
│       ├── staging/                 # Regulated FSI staging (Shared VPC reference)
│       └── sandbox/                 # Lightweight non-VPC-SC sandbox + Agent Gateway
│
├── src/
│   ├── workflows/                 # ADK 2.x Workflow Templates
│   │   ├── graph/                   # ADK 2.0 Workflow graph + deterministic routing
│   │   ├── sequential/              # SequentialAgent template
│   │   ├── loop/                    # LoopAgent template
│   │   ├── parallel/                # ParallelAgent template
│   │   ├── multi_agent/             # A2A protocol template
│   │   ├── mcp/                     # MCP integration template
│   │   └── core/                    # Shared session + tool utilities
│   │
│   ├── archetypes/                # AI Archetypes (prompt + tools + workflow)
│   │   ├── foundational/            # Sequential + API tools
│   │   ├── drafting/                # Sequential + SharePoint MCP
│   │   ├── research/                # Parallel + Loop + Search grounding
│   │   ├── conversational/          # Multi-Agent A2A + Sessions/Memory Bank
│   │   └── verification/            # Loop + validation tools
│   │
│   ├── agy_comparison/            # Antigravity (AGY) SDK replicas of Core 4 patterns
│   │   ├── foundational.py          # policy.deny_all + BudgetConfig replica
│   │   ├── verification.py          # @hooks.stop loop guard replica
│   │   ├── conversational.py        # SubagentConfig + save_dir replica
│   │   └── graph.py                 # response_schema + Python match router replica
│   │
│   ├── connectors/                # External Data Connectors
│   │   └── sharepoint/              # SharePoint MCP server (FastMCP + WIF + OTel)
│   │
│   ├── integrations/              # Agent Interaction Patterns
│   │   ├── generic_ui/              # User-present FastAPI app
│   │   ├── headless/                # Service-to-agent handler
│   │   └── common.py                # Shared client utilities
│   │
│   ├── evaluation/                # Agent Evaluation Framework
│   │   ├── runner.py                # Test case runner
│   │   ├── criteria.py              # Evaluation criteria
│   │   ├── platform_eval.py         # Vertex AI client.evals rubric evaluation
│   │   └── test_cases/              # YAML test definitions
│   │
│   ├── agent_registration/        # Gemini Enterprise Registration
│   │   ├── auth.py                  # Shared auth + URL builder
│   │   ├── register.py              # Register agent with Gemini Enterprise
│   │   └── deregister.py            # Remove agent from Gemini Enterprise
│   │
│   ├── finops/                    # FinOps Utilities
│   │   └── context_cache.py         # google-genai Context Cache lifecycle manager
│   │
│   └── rag/                       # RAG Utilities
│       └── vertex_ai_search.py      # Vertex AI Search grounding wrapper
│
├── scripts/
│   ├── deploy_agent.py            # Deploy agent to Agent Runtime (SPIFFE + OTel + scaling)
│   ├── register_agent.py          # Register with Gemini Enterprise
│   ├── deregister_agent.py        # Remove agent from Gemini Enterprise
│   ├── register_mcp_server.py     # Register MCP server with Agent Registry (v1 GA)
│   ├── register_binding.py        # Bind agent to MCP server in Agent Registry (v1 GA)
│   ├── label_agent.py             # Apply FinOps labels to Reasoning Engine
│   ├── run_evaluation.py          # Run evaluation suite
│   ├── compare_adk_vs_agy.py      # Static AST + live DeepEval ADK vs. AGY benchmark
│   ├── agent-gateway/             # CLI YAML fallback for Agent Gateway
│   └── ci/                        # Platform-agnostic CI/CD scripts
│       ├── lint.sh                  # ruff + shellcheck + terraform fmt/validate
│       ├── test.sh                  # pytest runner
│       ├── security_scan.sh         # Pattern verification + Model Armor check
│       ├── deploy.sh                # Full deploy pipeline
│       ├── register.sh              # Standalone registration
│       └── verify_folder_readmes.sh # Verify all folders have schema-compliant READMEs
│
├── .github/
│   ├── workflows/                 # ci.yml, deploy.yml, evaluate.yml
│   └── actions/guardrails/        # pattern_verifier.py, model_armor_check.py
│
├── tests/                         # unit/, contract/, integration/, evaluation/
├── docs/                          # technical-overview/ (12 chapters) + branch ADRs
├── specs/                         # Spec-driven engineering specifications & research
├── .specify/                      # Engineering constitution & spec templates
├── LICENSE                        # Apache License 2.0
├── SECURITY.md                    # Security policy
├── CONTRIBUTING.md                # Contribution guidelines
├── pyproject.toml                 # Root dependencies + uv workspace
└── uv.lock                        # Reproducible lockfile
```

## Development

```bash
# Install dependencies (including dev tools)
uv sync --dev

# Run full local CI suite
bash scripts/ci/lint.sh
bash scripts/ci/security_scan.sh
bash scripts/ci/test.sh
bash scripts/ci/verify_folder_readmes.sh
```

## CI/CD Pipeline

Both **GitHub Actions** (`.github/workflows/`) and **GitLab CI** (`.gitlab-ci.yml`) are supported, sharing the platform-agnostic scripts in `scripts/ci/`.

### GitHub Actions Variables & Secrets

| Name | Type | Description |
|------|------|-------------|
| `GCP_PROJECT_ID` | Variable | Target GCP project ID |
| `WIF_PROVIDER` | Secret | Workload Identity Federation provider resource |
| `CI_SERVICE_ACCOUNT` | Secret | GCP service account impersonated via WIF |
| `GEMINI_APP_ID` | Variable (optional) | Gemini Enterprise app ID for registration |
| `AGENT_REGISTRY_LOCATION` | Variable (optional) | Agent Registry region (default: `us-central1`) |

### GitLab CI/CD Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `GCP_SERVICE_ACCOUNT_KEY` | For deploy/plan | Service account credentials (prefer WIF in production) |
| `PROJECT_ID` | Yes (default: `my-gcp-project`) | GCP project ID |
| `REGION` | No (default: `us-central1`) | GCP region |
| `GEMINI_APP_ID` | For registration | Gemini Enterprise app ID |

## Security & Regulated FSI Design

- **Model Armor** — Regional sanitization templates plus declarative project-level floor settings (`AI_PLATFORM` and `GOOGLE_MCP_SERVER`) enforced via Terraform and verified in CI.
- **Agent Gateway (GA)** — Governs Client-to-Agent ingress and Agent-to-Anywhere egress with IAP SPIFFE identity enforcement, Model Armor content inspection, and VPC connectivity for VPC-SC compliance.
- **Private Service Connect & Shared VPC** — Agent Runtime communicates privately over PSC interfaces and private Cloud DNS peering without public internet traversal.
- **VPC Service Controls** — Perimeter protection with GA Agent Identity SPIFFE principal ingress rules and Shared VPC cross-project egress policies.
- **Workload Identity Federation** — Keyless authentication for GitHub Actions and external SaaS connectors (Microsoft Entra ID / SharePoint).
- **CI Guardrails** — AST-based `pattern_verifier.py` enforces approved Gemini models (`gemini-3.8-flash` default; blocks retired models like `gemini-2.5-*`) and scans for hardcoded secrets.

## Architecture

```mermaid
graph TB
    subgraph "User layer"
        GE[Gemini Enterprise]
        UI[Generic UI]
        HL[Headless service]
    end

    subgraph "Governance layer — Agent Gateway & Model Armor"
        AG[Agent Gateway]
        MA[Model Armor]
        AR_REG[Agent Registry v1]
    end

    subgraph "Agent layer — Agent Runtime"
        AF[Foundational]
        AD[Drafting]
        AR[Research]
        AC[Conversational]
        AV[Verification]
    end

    subgraph "Tool layer"
        MCP[SharePoint MCP<br/>Cloud Run]
        VAS[Vertex AI Search]
        GS[Google Search]
        API[API tools]
    end

    subgraph "Infrastructure — Terraform"
        PSC[Private Service Connect]
        DNS[Cloud DNS]
        VPCSC[VPC Service Controls]
        IAM_S[IAM & Agent Identity]
    end

    GE & UI & HL --> AG
    AG --> AF & AD & AR & AC & AV
    AG -.->|inspect| MA
    AR_REG -.->|discover & bind| AG
    AD --> MCP
    AR --> VAS & GS
    AC --> MCP
    AV --> API
    AF --> API
    MCP -->|WIF| SP[SharePoint]
    AF & AD & AR & AC & AV --> PSC
    PSC --> VPCSC
```

For the full architecture deep-dive, see the [technical overview](docs/technical-overview/README.md).

## Constitution & Spec-Driven Workflow

This project follows the [AIPatterns Constitution](.specify/memory/constitution.md), which codifies core engineering standards (GCP-first, Terraform-first, meaningful TDD, model currency, Mermaid diagrams, and per-folder AI-readable READMEs), paired with feature specifications in [`specs/`](specs/) showing the full spec → research → plan → contract → implementation lifecycle.

## Documentation

The [technical overview](docs/technical-overview/README.md) is a 12-chapter guide covering the full system architecture:

| Chapter | Topic |
|---------|-------|
| [00 Introduction](docs/technical-overview/00-introduction.md) | Two-layer architecture and constitution |
| [01 Infrastructure](docs/technical-overview/01-infrastructure.md) | Reusable Terraform modules |
| [02 Pattern B](docs/technical-overview/02-pattern-b-agent-engine.md) | Agent Runtime deployment flow |
| [03 Pattern C](docs/technical-overview/03-pattern-c-mcp.md) | MCP servers and SharePoint connector |
| [04 Workflows](docs/technical-overview/04-workflow-templates.md) | ADK 2.x workflow templates (including Graph) |
| [05 Archetypes](docs/technical-overview/05-archetypes.md) | 5 reference agent archetypes |
| [06 Interactions](docs/technical-overview/06-interaction-patterns.md) | Generic UI and headless patterns |
| [07 CI/CD](docs/technical-overview/07-cicd-guardrails.md) | Pipelines, guardrails, and evaluation |
| [08 Security](docs/technical-overview/08-security.md) | Defence in depth for regulated FSI |
| [09 Testing](docs/technical-overview/09-testing.md) | Test pyramid and contracts |
| [10 Platform Services](docs/technical-overview/10-platform-services.md) | Agent Identity, Registry, Observability, Gateway |
| [11 FinOps](docs/technical-overview/11-finops.md) | Labels, quotas, budgets, and context caching |
| [ADK vs. AGY SDK Comparison](docs/adk-vs-agy-sdk-comparison.md) | Empirical Core 4 comparison, DeepEval scores, token trade-offs, and decision guide |
| [Glossary](docs/technical-overview/appendix-glossary.md) | Key terms |

## License

Licensed under the [Apache License 2.0](LICENSE).
