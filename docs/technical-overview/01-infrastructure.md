# Infrastructure foundations

## What you'll learn

- What the 11 Terraform modules do and why each one exists
- How Private Service Connect (PSC) enables private networking between Agent Engine and your VPC
- How the 2 service accounts enforce least-privilege across the system
- How modules connect to each other through inputs and outputs
- Shared VPC considerations for enterprise deployments

## The module landscape

All infrastructure lives in `terraform/modules/`, with one directory per module. The dev environment root module (`terraform/environments/dev/main.tf`) wires them together. Every module targets `us-central1` by default and uses the Google provider `~> 7.0`.

Here's the dependency graph -- the arrows show which modules consume outputs from other modules:

```mermaid
graph TD
    subgraph "terraform/environments/dev/main.tf"
        ROOT[Root Module<br/>Provider config: google + google-beta ~> 7.0<br/>Required Terraform >= 1.5]
    end

    subgraph "Foundational Modules"
        NET["networking<br/><i>PSC subnet + network attachment</i>"]
        IAM_M["iam<br/><i>2 service accounts + role bindings</i>"]
        AR_M["artifact-registry<br/><i>Docker repo: ai-agents</i>"]
        DNS_M["cloud-dns<br/><i>Private zone: agents.internal.</i>"]
        OBS_M["observability<br/><i>Log sink + bucket (30d)</i>"]
    end

    subgraph "Pattern Modules"
        PB["pattern-b-agent-engine<br/><i>API enablement + PSC IAM</i>"]
        PC["pattern-c-external<br/><i>Cloud Run MCP server</i>"]
        MA_M["model-armor<br/><i>RAI + jailbreak + SDP template</i>"]
    end

    ROOT --> NET & IAM_M & AR_M & DNS_M & OBS_M & MA_M & PB
    ROOT -.->|commented out<br/>awaiting image push| PC

    PB -->|network_attachment_self_link| NET
    DNS_M -->|network_self_link| NET
    PC -.->|mcp_server_sa_email| IAM_M
    PC -.->|image_url| AR_M
```

Notice that Pattern C (the Cloud Run MCP server) is commented out in the dev environment. That's intentional -- you need to build and push a container image before Terraform can deploy the Cloud Run service. We'll cover that in [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

Let's walk through each module.

## Networking: the PSC foundation

**Module**: `terraform/modules/networking/`

This is where the magic starts. Agent Engine runs in a Google-managed network -- you don't control it, you can't SSH into it, and it can't see your VPC by default. Private Service Connect (PSC) bridges that gap.

The networking module creates two resources:

```hcl
resource "google_compute_subnetwork" "psc_agent_engine" {
  name          = "psc-agent-engine-subnet"
  project       = var.project_id
  region        = var.region
  network       = var.network_self_link
  ip_cidr_range = var.subnet_ip_cidr_range
  purpose       = "PRIVATE_SERVICE_CONNECT"

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5
  }
}

resource "google_compute_network_attachment" "agent_engine" {
  name                  = "agent-engine-network-attachment"
  project               = var.project_id
  region                = var.region
  connection_preference = "ACCEPT_MANUAL"
  subnetworks           = [google_compute_subnetwork.psc_agent_engine.self_link]
}
```

The **subnet** has `purpose = "PRIVATE_SERVICE_CONNECT"` -- this tells GCP that IPs from this range will be used for PSC interfaces, not regular VMs. The default CIDR is `10.0.1.0/28` (16 IPs). Plan for 2 IPs per `max_instances` on Agent Engine. Flow logging is enabled at 5-second intervals with 50% sampling, so you can debug connectivity issues without drowning in logs.

The **network attachment** uses `connection_preference = "ACCEPT_MANUAL"`. This means Vertex AI's Service Agent must be explicitly granted `compute.networkAdmin` to accept PSC connections -- which happens in the Pattern B module. This is a security feature: no one can attach to your VPC without explicit IAM authorization.

**Shared VPC consideration**: The `network_self_link` input comes from the Shared VPC host project. The network attachment is created in the service project (where your agents run). The Vertex AI Service Agent from the service project needs `roles/compute.networkUser` on the host project to use the shared network. This cross-project IAM grant is typically handled by the network team.

**Sizing**: Minimum `/28` subnet (16 IPs). The subnet only supports RFC 1918 addresses -- ranges like `100.64.0.0/20` and `240.0.0.0/4` are not supported by Agent Engine.

## IAM: two service accounts, least privilege

**Module**: `terraform/modules/iam/`

This module creates two service accounts, each scoped to a specific component. It also enables the `agentregistry.googleapis.com` API, which triggers automatic ingestion of Vertex AI Agent Runtime deployments into Agent Registry.

```mermaid
graph TD
    subgraph "Service Accounts"
        SA_MCP["mcp-server-sa<br/><i>Cloud Run MCP servers</i>"]
        SA_CI["ci-pipeline-sa<br/><i>CI/CD automation</i>"]
        SA_AI["Agent Identity SA<br/><i>service-PROJECT_NUMBER@gcp-sa-aiplatform-re</i>"]
    end

    subgraph "IAM Roles"
        R3["roles/run.invoker"]
        R4["roles/discoveryengine.admin"]
        R5["roles/modelarmor.user"]
        R6["roles/run.admin"]
        R1["roles/aiplatform.user"]
        R7["roles/agentregistry.admin"]
        R8["roles/telemetry.tracesWriter"]
        R9["roles/logging.logWriter"]
        R10["roles/monitoring.metricWriter"]
    end

    SA_MCP --> R3
    SA_CI --> R1 & R4 & R5 & R6 & R7
    SA_AI --> R8 & R9 & R10
```

**`mcp-server-sa`** is the identity for MCP servers running on Cloud Run. It gets `run.invoker` -- which sounds backwards until you realise this role lets the Agent Runtime invoke the Cloud Run service. The MCP server itself doesn't call other Cloud Run services; it's the *target* of invocations.

**`ci-pipeline-sa`** is the most privileged of the two, because CI/CD needs to do everything: deploy agents (`aiplatform.user`), register them with Gemini Enterprise (`discoveryengine.admin`), run Model Armor checks (`modelarmor.user`), deploy Cloud Run services (`run.admin`), and create Agent Registry Bindings (`agentregistry.admin`). The `agentregistry.admin` role is required specifically for Binding CRUD — `agentregistry.editor` only covers Service resource management. In production, you'd likely split this into separate deploy and register service accounts.

**Agent Identity** replaced the former `agent-engine-sa` service account (removed in branch `013-agent-identity`). Each deployed agent now receives a platform-managed SPIFFE identity (`spiffe://agents.global.org-{ORG_ID}.system.id.goog/...`) with X.509 certificates rotated automatically every 24 hours. No custom service account, no IAM bindings, no long-lived credential. The identity type is set in the Python SDK deploy config: `"identity_type": types.IdentityType.AGENT_IDENTITY`. For how Agent Identity integrates with Agent Registry, Agent Gateway, and Agent Observability as a unified governance stack, see [Platform services](10-platform-services.md).

The IAM module also grants three observability roles to the **Agent Identity service account** (`service-{PROJECT_NUMBER}@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) — the Google-managed runtime identity for Agent Runtime code. These roles allow the built-in OTel exporter to write traces (`telemetry.tracesWriter`), structured logs (`logging.logWriter`), and metrics (`monitoring.metricWriter`) to GCP. See [Agent observability](../021-agent-observability.md).

There's also a Google-managed identity that doesn't live in this module: the **Vertex AI Service Agent** (`service-{PROJECT_NUMBER}@gcp-sa-aiplatform.iam.gserviceaccount.com`). It gets `compute.networkUser` and `compute.networkAdmin` via the Pattern B module. It needs network access to provision PSC interfaces.

## Cloud DNS: private service discovery

**Module**: `terraform/modules/cloud-dns/`

When Agent Engine provisions a PSC interface into your VPC, the agent can reach services by IP. But IPs change as services scale up and down. DNS gives you stable, human-readable names.

The module creates a single private DNS zone:

```hcl
resource "google_dns_managed_zone" "agent_internal" {
  name        = var.dns_zone_name
  project     = var.project_id
  dns_name    = var.dns_domain
  description = "Private DNS zone for Agent Engine service discovery"
  visibility  = "private"

  private_visibility_config {
    networks {
      network_url = var.network_self_link
    }
  }
}
```

The domain is `agents.internal.` by default. It's scoped to your VPC via `private_visibility_config` -- nothing outside the VPC can see these records. Agent Engine uses DNS peering to resolve names in this zone, so an agent can call `mcp-sharepoint.agents.internal.` and get routed to the right Cloud Run service.

## Observability: centralized logging

**Module**: `terraform/modules/observability/`

This module creates a log sink and a regional log bucket. The sink captures logs from two resource types:

- `aiplatform.googleapis.com/ReasoningEngine` -- everything from deployed agents (reasoning chains, tool invocations, errors)
- `cloud_run_revision` -- everything from Cloud Run services (MCP servers, integration endpoints)

```hcl
resource "google_logging_project_sink" "agent_logs" {
  name        = "agent-engine-logs"
  project     = var.project_id
  destination = "logging.googleapis.com/projects/${var.project_id}/locations/${var.region}/buckets/agent-logs"
  filter      = "resource.type=\"aiplatform.googleapis.com/ReasoningEngine\" OR resource.type=\"cloud_run_revision\""
  unique_writer_identity = true
}
```

The bucket retains logs for 30 days in `us-central1` by default. The `unique_writer_identity = true` flag means the sink gets its own service account for writing to the bucket, rather than using the default logging identity. This is a best practice for audit trails.

The result: one place to look when debugging agent behavior across the entire system.

A second sink, `agent-gateway-logs`, captures Agent Gateway traffic (added in branch `019-agent-gateway`). It filters on `resource.type="networkservices.googleapis.com/Gateway"` and writes to the same `agent-logs` bucket. Gateway log entries include `agentGatewayInfo.mcpInfo` (the MCP method and tool name called) and `agentRegistryResource` (the registered resource the agent accessed) — useful for auditing which tools agents invoke and verifying Model Armor content decisions.

A third sink, `security-audit-logs`, captures control-plane audit events. It filters on `protoPayload.methodName` for `CreateReasoningEngine`, `DeleteReasoningEngine`, `SetIamPolicy`, and `CreateServiceAccount` — the four operations most likely to indicate a configuration change or a privilege escalation. These events write to the same `agent-logs` bucket and are the primary input for compliance reviews.

Additionally, branch `021-agent-observability` enabled three OTel-related APIs in the observability module: `telemetry.googleapis.com` (OTLP trace ingest), `cloudtrace.googleapis.com` (Trace UI and read API), and `monitoring.googleapis.com` (metrics). These allow Agent Runtime's built-in OTel exporter to emit distributed traces to Cloud Trace. For the full observability pipeline — from OTLP export through topology maps and distributed traces — see [Platform services](10-platform-services.md).

## Artifact Registry: container images

**Module**: `terraform/modules/artifact-registry/`

A straightforward Docker registry called `ai-agents`. Every containerized service in the system gets pushed here -- the SharePoint MCP server, the Generic UI, the Headless handler.

```hcl
resource "google_artifact_registry_repository" "agents" {
  repository_id = "ai-agents"
  project       = var.project_id
  location      = var.region
  format        = "DOCKER"
  description   = "Container images for MCP servers, integrations, and agent services"
  cleanup_policy_dry_run = false
}
```

The output `repository_url` follows the format `us-central1-docker.pkg.dev/{project_id}/ai-agents`. Pattern C's `image_url` input consumes this directly.

## Model Armor: prompt and response sanitization

**Module**: `terraform/modules/model-armor/`

Model Armor is a GCP service that sanitizes LLM inputs and outputs. Think of it as a firewall for prompts. This module creates a template called `agent-guardrails` with four categories of filters:

**RAI (Responsible AI) filters** catch harmful content. Hate speech, harassment, and dangerous content are blocked at `MEDIUM_AND_ABOVE` confidence. Sexually explicit content is set to `HIGH` only -- a pragmatic choice to avoid false positives in business contexts where documents might discuss sensitive topics clinically.

**Jailbreak detection** is set aggressively at `LOW_AND_ABOVE`. This catches prompt injection attempts -- when a user tries to trick the agent into ignoring its instructions. Better to have false positives here than let a jailbreak through.

**Malicious URI detection** blocks known-bad URLs from appearing in agent responses.

**Sensitive Data Protection (SDP)** catches credit card numbers, API keys, passwords, and similar secrets using basic DLP rules. This prevents the agent from accidentally leaking sensitive information it encounters.

The template is consumed in two places: at runtime (developers integrate `ModelArmorClient` into agent code) and in CI (the `model_armor_check.py` guardrail tests known prompts against the template).

## Pattern B: Agent Engine infrastructure

**Module**: `terraform/modules/pattern-b-agent-engine/`

This module doesn't create agents. It creates the infrastructure that makes agent deployment possible. The actual deployment happens via the Python SDK -- we cover that in [Pattern B: deploying agents](02-pattern-b-agent-engine.md).

What it does: enables three GCP APIs (`aiplatform`, `discoveryengine`, `storage`), and grants the Vertex AI Service Agent the network roles it needs to provision PSC interfaces. The Service Agent gets `compute.networkUser` (to use the VPC) and `compute.networkAdmin` (to accept PSC connections into the network attachment).

It takes `network_attachment_self_link` from the networking module and passes it through for the deploy scripts to consume. The former `agent_engine_sa_email` input was removed in branch `013-agent-identity` — agents now use Agent Identity instead.

## Pattern C: Cloud Run MCP infrastructure

**Module**: `terraform/modules/pattern-c-external/`

The MCP server module. Deploys a Cloud Run service with internal-only ingress, scales from 0 to 5 instances, and uses `for_each` to grant `roles/run.invoker` to a list of service accounts.

The key security properties: `ingress = INGRESS_TRAFFIC_INTERNAL_ONLY` means no public internet access. The `invoker_sa_emails` variable explicitly lists which service accounts can call the MCP server -- typically just the Agent Engine SA. Everything else gets a 403.

We cover this in detail in [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

## How the dev environment wires it all together

The root module at `terraform/environments/dev/main.tf` is deliberately thin. It instantiates each module and passes outputs between them:

```hcl
module "pattern_b" {
  source                       = "../../modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
}
```

Notice how `networking` feeds into `pattern_b` (the network attachment). The root module is glue -- it contains no resources of its own, just module calls and variable plumbing.

The providers require both `google` and `google-beta` at `~> 7.0`, and Terraform `>= 1.5`. State is stored remotely in GCS with locking enabled -- a requirement from the [constitution](../../.specify/memory/constitution.md).

## Where to go next

Now that you understand the infrastructure layer, read [Pattern B: deploying agents](02-pattern-b-agent-engine.md) to see how agents get deployed on top of it. The three-phase flow -- Terraform infrastructure, Python SDK deployment, Discovery Engine registration -- is the core deployment pattern for the entire system.

## Google Cloud references

- [Vertex AI Agent Engine overview](https://cloud.google.com/agent-builder/agent-engine/overview) — managed runtime for AI agents
- [Private Service Connect interfaces](https://cloud.google.com/vertex-ai/docs/general/psc-interfaces) — VPC networking for Vertex AI
- [Set up PSC interface](https://cloud.google.com/vertex-ai/docs/general/vpc-psc-i-setup) — subnet, network attachment, DNS peering
- [Model Armor overview](https://cloud.google.com/model-armor/overview) — prompt/response sanitization
- [Model Armor manage templates](https://cloud.google.com/model-armor/manage-templates) — Terraform and gcloud configuration
- [Cloud DNS private zones](https://cloud.google.com/dns/docs/zones/zones-overview) — internal service discovery
- [Artifact Registry](https://cloud.google.com/artifact-registry/docs/overview) — container image management
- [Cloud Logging](https://cloud.google.com/logging/docs/overview) — structured log collection and routing
