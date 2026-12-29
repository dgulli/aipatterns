# Security architecture

## What you'll learn

- The four-layer defence-in-depth model: network, identity, runtime, and CI
- How each layer maps to specific GCP services and Terraform modules
- The end-to-end authentication chain from user browser to SharePoint
- Which threats each control mitigates and where gaps might appear

---

## Defence in depth

Security in AIPatterns is not one thing. It is four concentric layers, each catching what the layers outside it miss:

```mermaid
graph TD
    subgraph "Layer 1: Network"
        PSC[Private Service Connect]
        INGRESS[Cloud Run internal-only ingress]
        DNS[Private DNS zones]
    end

    subgraph "Layer 1b: Network governance"
        GW[Agent Gateway<br/>ingress + egress]
        CAA[Context-Aware Access<br/>mTLS + DPoP]
    end

    subgraph "Layer 2: Identity"
        WIF[Workload Identity Federation]
        SA[Service Accounts]
        IAM[IAM Role Bindings]
    end

    subgraph "Layer 3: Runtime"
        MA[Model Armor]
        RAI[RAI Filters]
        JAIL[Jailbreak Detection]
        SDP[Sensitive Data Protection]
    end

    subgraph "Layer 4: CI"
        PV[Pattern Verifier]
        SEC[Secret Detection]
        EVAL[Evaluation Framework]
    end

    PSC --> GW
    GW --> CAA
    CAA --> WIF
    WIF --> MA
    MA --> PV
```

If an attacker gets past the network layer, they still need valid identity credentials. If they somehow forge credentials, Model Armor still sanitizes their prompts. And if someone tries to sneak a backdoor into the codebase, the CI guardrails catch it before it merges.

## Layer 1: Network -- Private Service Connect and internal routing

The network layer ensures that agent traffic never touches the public internet. Two Terraform modules handle this:

**`terraform/modules/networking/`** creates a dedicated PSC subnet and network attachment:

```hcl
resource "google_compute_subnetwork" "psc_agent_engine" {
  name          = "psc-agent-engine-subnet"
  ip_cidr_range = var.subnet_ip_cidr_range
  purpose       = "PRIVATE_SERVICE_CONNECT"
}

resource "google_compute_network_attachment" "agent_engine" {
  name                  = "agent-engine-network-attachment"
  connection_preference = "ACCEPT_MANUAL"
  subnetworks           = [google_compute_subnetwork.psc_agent_engine.self_link]
}
```

The `connection_preference = "ACCEPT_MANUAL"` is important -- it means you have to explicitly approve each PSC connection. No service can silently attach to this network.

**`terraform/modules/pattern-c-external/`** deploys MCP servers on Cloud Run with internal-only ingress:

```hcl
resource "google_cloud_run_v2_service" "mcp_server" {
  ingress  = "INGRESS_TRAFFIC_INTERNAL_ONLY"
  # ...
}
```

This means the MCP server (which talks to SharePoint) is not reachable from the internet at all. Only services within the same VPC -- specifically, the Agent Engine via the PSC interface -- can call it.

The `cloud-dns` module adds private DNS zones so that agents resolve service names internally rather than going through public DNS.

## Layer 1b: Network governance — Agent Gateway

> **GA since June 2026 (optional toggle).** Agent Gateway is Generally Available with native Terraform resources (`terraform/modules/agent-gateway/`), Model Armor integration (GA June 2026), IAM Unified Access Policies (GA August 2026), and VPC Service Controls support via VPC connectivity templates (September 2026). See [Platform services](10-platform-services.md#agent-gateway).

Agent Gateway intercepts all agent communication at the network layer and enforces three controls without requiring any changes to agent code.

**Ingress (Client-to-Agent):** All traffic from clients (Gemini Enterprise, Generic UI, Claude Code) passes through Agent Gateway before reaching Agent Runtime. Model Armor screens every prompt for jailbreaks, harmful content, PII, and malicious URIs.

**Egress (Agent-to-Anywhere):** When an agent calls an MCP server, Agent Gateway:

1. Validates the agent's SPIFFE identity using **Context-Aware Access** — mTLS for transport authentication, DPoP (Demonstrating Proof of Possession) as cryptographic proof that the caller holds the certificate.
2. Checks the **Agent Registry Binding** for the call. No Binding → blocked.
3. Runs **Model Armor** on the MCP response before returning it to the agent.

**DRY_RUN → enforcement upgrade:** IAP starts in `DRY_RUN` mode — it logs every authorization decision but does not block traffic. Once you have reviewed the logs and confirmed SPIFFE identity resolution is working, activate enforcement by removing `iamEnforcementMode: DRY_RUN` from `scripts/agent-gateway/iap-request-authz-extension.yaml` and re-running `bash scripts/agent-gateway/deploy.sh`. See [docs/019-agent-gateway.md](../019-agent-gateway.md) for the full procedure.

**Why this matters:** Before Agent Gateway, content safety and identity enforcement happened at the application layer — only if the developer implemented them. Agent Gateway makes both controls uniform and non-bypassable.

## Layer 2: Identity -- service accounts, IAM, and Workload Identity Federation

The `terraform/modules/iam/` module creates two service accounts, each with the minimum permissions it needs:

| Service Account | ID | Roles | Why |
|----------------|-----|-------|-----|
| MCP Server | `mcp-server-sa` | `run.invoker` | Invoke Cloud Run services |
| CI Pipeline | `ci-pipeline-sa` | `aiplatform.user`, `discoveryengine.admin`, `modelarmor.user`, `run.admin` | Deploy agents, register, run armor checks |

A former third service account (`agent-engine-sa`) was removed in branch `013-agent-identity`. Agents now receive a platform-managed **Agent Identity** — a per-agent SPIFFE identity (`spiffe://agents.global.org-{ORG_ID}.system.id.goog/...`) with X.509 certificates rotated every 24 hours. This eliminates a long-lived credential and reduces IAM surface area. The identity type is set in the deploy config: `"identity_type": types.IdentityType.AGENT_IDENTITY`.

Notice the CI pipeline SA has more roles than `mcp-server-sa` -- it needs to deploy and register agents. But even it does not have `owner` or `editor`. Every role is specifically chosen for the operations CI performs.

The Vertex AI service agent also gets `compute.networkUser` and `compute.networkAdmin` on the project -- these are required for PSC interface creation, and they are granted to Google's managed service agent, not to any human or application SA.

**Workload Identity Federation** eliminates service account keys entirely. The CI pipeline authenticates to GCP via GitHub's OIDC token:

```yaml
- uses: google-github-actions/auth@v2
  with:
    workload_identity_provider: ${{ secrets.WIF_PROVIDER }}
    service_account: ${{ secrets.CI_SERVICE_ACCOUNT }}
```

No JSON key files. No secrets to rotate. GitHub proves its identity to GCP via a signed JWT, and GCP maps that to the `ci-pipeline-sa` service account. If the WIF provider is not configured, the pipeline gracefully skips steps that need GCP access rather than failing.

**MCP server invocation** is locked down with explicit IAM bindings:

```hcl
resource "google_cloud_run_v2_service_iam_member" "invokers" {
  for_each = toset(var.invoker_sa_emails)
  role     = "roles/run.invoker"
  member   = "serviceAccount:${each.value}"
}
```

Only the service accounts you list in `invoker_sa_emails` can call the MCP server. Everything else gets a 403.

**Agent Gateway IAM** (sandbox only, added in branch `019-agent-gateway`):

Agent Gateway introduces two additional IAM principals:

| Principal | Type | Roles | Why |
|-----------|------|-------|-----|
| `ci-pipeline-sa` | Service account (existing) | `agentGatewayDeployer` (custom) | Deploy gateway resources via Terraform or `gcloud` |
| `service-PROJECT_NUMBER@gcp-sa-dep.iam.gserviceaccount.com` | Google-managed gateway SA | `roles/modelarmor.calloutUser`, `roles/serviceusage.serviceUsageConsumer`, `roles/modelarmor.user` | Invoke Model Armor on gateway traffic |

The `agentGatewayDeployer` custom role grants 21 fine-grained permissions scoped to `networkservices.*`, `networksecurity.*`, and related operations. This is the minimum set needed to import gateway, authz extension, and authz policy resources — no broad `roles/editor` or `roles/owner` is used.

See [Layer 1b: Network governance — Agent Gateway](#layer-1b-network-governance----agent-gateway) for the enforcement model and DRY_RUN upgrade procedure.

## Layer 3: Runtime -- Model Armor

Model Armor sits between the user's prompt and the LLM. The `terraform/modules/model-armor/` module creates a sanitization template with four filter types:

```hcl
filter_config {
  rai_settings {
    rai_filters {
      filter_type      = "HATE_SPEECH"
      confidence_level = "MEDIUM_AND_ABOVE"
    }
    # ... HARASSMENT, DANGEROUS, SEXUALLY_EXPLICIT
  }

  pi_and_jailbreak_filter_settings {
    filter_enforcement = "ENABLED"
    confidence_level   = "LOW_AND_ABOVE"
  }

  malicious_uri_filter_settings {
    filter_enforcement = "ENABLED"
  }

  sdp_settings {
    basic_config {
      filter_enforcement = "ENABLED"
    }
  }
}
```

| Filter | What it catches | Confidence threshold |
|--------|----------------|---------------------|
| RAI (hate, harassment, dangerous) | Harmful content generation | Medium and above |
| RAI (sexually explicit) | Sexual content | High only |
| PI and jailbreak | Prompt injection, system prompt extraction | Low and above (most aggressive) |
| Malicious URI | Links to phishing, malware sites | N/A (binary) |
| SDP (basic) | PII leakage (SSN, credit cards, etc.) | N/A (binary) |

The jailbreak filter is set to `LOW_AND_ABOVE` -- the most aggressive setting. For regulated financial services (APRA-aligned) workloads, false positives on jailbreak detection are preferable to false negatives.

## Layer 4: CI guardrails

The CI layer catches problems before they reach production. Two tools do this:

**Pattern verifier** (`pattern_verifier.py`) uses AST parsing to find unapproved model IDs and hardcoded secrets in Python source. See [CI/CD and guardrails](07-cicd-guardrails.md) for the full walkthrough.

**Model Armor check** (`model_armor_check.py`) sends test prompts to the live Model Armor template and verifies the template is correctly configured. If someone accidentally loosens the jailbreak filter, this check fails in CI.

## The end-to-end auth chain

Let's trace how a request flows from a user in Gemini Enterprise all the way to a SharePoint document, and what authenticates each hop:

```mermaid
sequenceDiagram
    participant U as User (browser)
    participant GE as Gemini Enterprise
    participant AE as Agent Engine
    participant CR as Cloud Run (MCP)
    participant SP as SharePoint

    U->>GE: Chat message (bearer token via Google Identity)
    GE->>AE: Invoke agent (Gemini Enterprise SA)
    AE->>AE: Model Armor sanitize prompt
    AE->>CR: MCP tool call (Agent Identity → run.invoker)
    CR->>CR: Validate invoker identity (IAM check)
    CR->>SP: Graph API call (WIF → Entra ID token)
    SP->>SP: Check SharePoint ACL for user
    SP-->>CR: Document content
    CR-->>AE: MCP tool response
    AE->>AE: Model Armor sanitize response
    AE-->>GE: Agent response
    GE-->>U: Chat response
```

Here is what happens at each boundary:

1. **User to Gemini Enterprise**: The user authenticates via Google Identity (their corporate Google Workspace account). Gemini Enterprise receives a bearer token that identifies the user.

2. **Gemini Enterprise to Agent Engine**: Gemini Enterprise invokes the registered agent. The Gemini Enterprise service account calls the Agent Engine API. The agent was registered via the Discovery Engine API with a `reasoning_engine` resource path.

3. **Agent Engine to Model Armor**: Before the prompt reaches the LLM, Model Armor sanitizes it against the template. Jailbreak attempts, harmful content, and PII are filtered here. The same happens for the response on the way back.

4. **Agent Runtime to Cloud Run (MCP)**: When the agent needs external data, it calls the MCP server on Cloud Run. The agent's Agent Identity must be granted `roles/run.invoker` on that Cloud Run service. The call goes over the internal VPC via PSC -- never over the public internet.

5. **Cloud Run to SharePoint**: The MCP server uses Workload Identity Federation to exchange its GCP identity for a Microsoft Entra ID (Azure AD) token. This token is scoped to the Microsoft Graph API. SharePoint then checks its own ACLs to determine what content the user can access.

The critical property: no long-lived secrets cross any boundary. WIF handles GCP-to-GitHub auth. WIF handles GCP-to-Entra ID auth. Service account keys do not exist anywhere in this system.

## Threat-to-control mapping

| Threat | Layer | Control | How it helps |
|--------|-------|---------|-------------|
| Prompt injection / jailbreak | Runtime | Model Armor PI filter (LOW_AND_ABOVE) | Detects and blocks manipulation attempts before they reach the LLM |
| Data exfiltration via prompts | Runtime | Model Armor SDP filter | Blocks responses containing PII patterns |
| Harmful content generation | Runtime | Model Armor RAI filters | Blocks hate speech, harassment, dangerous, sexually explicit content |
| Malicious links in responses | Runtime | Model Armor URI filter | Blocks known phishing and malware URLs |
| Lateral movement from MCP server | Network | PSC + internal-only ingress | MCP servers are unreachable from the internet |
| Unauthorized agent invocation | Identity | IAM `run.invoker` binding | Only listed identities (Agent Identity or explicit SAs) can call MCP servers |
| Stolen service account keys | Identity | WIF (no keys exist) | There are no keys to steal |
| Unapproved model usage | CI | Pattern verifier AST scan | Catches deprecated or unauthorized model IDs at build time |
| Hardcoded secrets in source | CI | Pattern verifier secret scan | Flags potential secrets in Python string literals |
| Model Armor misconfiguration | CI | Model Armor check script | Verifies template catches known-bad prompts |
| Privilege escalation via CI | Identity | Least-privilege SA roles | CI SA has only the roles it needs, no `editor` or `owner` |
| Network snooping | Network | Private DNS zones | Internal service discovery stays off public DNS |
| Agent impersonation / SPIFFE credential forgery | Network | Agent Identity mTLS + DPoP via Agent Gateway | Cryptographic proof of identity at every hop; no shared secret that can be stolen |
| Unauthorized tool access (agent calling unapproved MCP server) | Network | Agent Gateway egress + Agent Registry Binding | Binding is the allowlist; gateway blocks any egress call not declared in a Binding |

## Agent Identity SPIFFE principals in VPC-SC

> **CRITICAL (Perimeter-First Order):** Place the project inside the VPC-SC perimeter **before** creating any Agent Runtime instance. An agent deployed before the project joins the perimeter will not be secured by VPC Service Controls and retains access to the public internet.

Use the perimeter-first bootstrap sequence:

1. Apply Terraform with `module "vpc_sc"` enabled and `agent_identity_principals = []`.
2. Create an identity-only Agent Runtime (`scripts/deploy_agent.py --identity-only`) to mint its SPIFFE principal without deploying code:

```
principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}
```

3. Allowlist the minted principal in `terraform.tfvars` (or use a coarser `principalSet://` scope if your policy permits all agents in the project/location) and re-apply Terraform:

```hcl
module "vpc_sc" {
  source                    = "../../modules/vpc-sc"
  # ... other vars ...
  agent_identity_principals = var.agent_identity_principals
}
```

```hcl
agent_identity_principals = [
  "principal://agents.global.org-123456789.system.id.goog/resources/aiplatform/projects/987654321/locations/us-central1/reasoningEngines/1234567890",
]
```

4. Push agent code into the existing runtime in place via `scripts/deploy_agent.py --update-resource-name <RESOURCE_NAME> --agent-dir ...` (`client.runtimes.update()`). Recreating (deleting and creating a new runtime) mints a new SPIFFE principal and invalidates the existing VPC-SC allowlist entry until Terraform is updated and re-applied.

When the list is empty (the default), no additional ingress rules are generated — the module
is backward compatible with environments that have not yet provisioned an Agent Identity runtime.

> **GA (June 2026):** VPC-SC support for Agent Identity SPIFFE principals reached General Availability on June 29, 2026.

## What has been addressed

The following security controls were added in the quality hardening pass:

- **Audit logging**: Security-specific log sink captures agent registration and IAM modification events.
- **VPC Service Controls**: Terraform module defined at `terraform/modules/vpc-sc/` (commented out in dev — requires org-level Access Context Manager policy). The module now supports Agent Identity SPIFFE principal allowlisting via `agent_identity_principals`.
- **Key Management (CMEK)**: Terraform module defined at `terraform/modules/kms/` with 90-day key rotation (commented out in dev — enable when ready for CMEK).
- **Rate limiting**: Cloud Armor security policy on MCP Cloud Run service limits to 100 requests/minute per IP.

## Remaining gaps for production

- VPC-SC perimeter needs to be applied (requires org admin to create Access Context Manager policy)
- CMEK keys need to be enabled on Agent Engine, logging buckets, and Artifact Registry
- Per-user rate limiting at the application layer (not just per-IP)
- Cloud Audit Logs alerting policies (log sink captures events but no alerts configured yet)

---

## Where to go next

- [CI/CD and guardrails](07-cicd-guardrails.md) covers the CI pipeline and guardrail scripts in detail
- [Infrastructure foundations](01-infrastructure.md) walks through each Terraform module, including the networking and IAM modules referenced here
- [Pattern C: external interactions via MCP](03-pattern-c-mcp.md) explains how the MCP server and Cloud Run deployment work

## Google Cloud references

- [Agent Engine PSC interface](https://cloud.google.com/agent-builder/agent-engine/private-service-connect-interface) — private networking architecture
- [VPC Service Controls with Vertex AI](https://cloud.google.com/vertex-ai/docs/general/vpc-service-controls) — perimeter security
- [Model Armor key concepts](https://cloud.google.com/security-command-center/docs/key-concepts-model-armor) — filter types and confidence levels
- [Agent Engine threat detection](https://cloud.google.com/security-command-center/docs/agent-engine-threat-detection-overview) — Security Command Center integration
- [Agent identity](https://cloud.google.com/agent-builder/agent-engine/agent-identity) — IAM for agent workloads
