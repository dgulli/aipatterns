# Technical Briefing: Vertex AI Networking Patterns

**Date**: 2026-04-17 | **Author**: Dave Gulli | **Context**: Technical review — reusable architecture patterns for Vertex AI

---

## Executive Summary

This briefing covers two connectivity vectors for Vertex AI in a secured GCP environment:

1. **Outbound** — How agent workloads reach Gemini through Model Armor guardrails
2. **Inbound** — How external clients reach Agent Engine through VPC-SC perimeters and Private Service Connect (PSC)

The AIPatterns repo implements foundational Terraform modules for both vectors. Key gaps remain around VPC-SC policy enforcement, internet egress proxy infrastructure, Model Armor floor-settings configuration, and DNS peering IAM.

---

## 1. Outbound: Model Armor → Gemini

### 1.1 Architecture

```mermaid
flowchart LR
    subgraph CustomerVPC["Customer VPC"]
        Agent["Agent Engine<br/>(Google-managed)"]
    end

    subgraph VertexAI["Vertex AI Platform"]
        MA["Model Armor<br/>Floor Settings<br/>(INSPECT_AND_BLOCK)"]
        Gemini["Gemini API<br/>generateContent"]
    end

    Agent -->|"generateContent<br/>request"| MA
    MA -->|"Pass ✓"| Gemini
    MA -->|"Block ✗<br/>(blockReason: MODEL_ARMOR)"| Agent
    Gemini -->|"response"| MA
    MA -->|"Screen response"| Agent

    style MA fill:#ff9900,stroke:#333,color:#000
    style Gemini fill:#4285f4,stroke:#333,color:#fff
    style Agent fill:#34a853,stroke:#333,color:#fff
```

### 1.2 How Model Armor Works with Vertex AI

Model Armor integrates **inline** with Vertex AI — it is not a separate network hop or proxy. When floor settings are enabled at the project level, **all** `generateContent` API calls to Gemini endpoints are automatically screened before reaching the model and after the response is generated. Zero code changes required.

**Two integration mechanisms exist:**

| Mechanism | Scope | Use Case |
|-----------|-------|----------|
| **Floor settings** (project-level) | All `generateContent` calls in the project | Production inline enforcement — zero code change |
| **`modelArmorConfig`** (per-call) | Individual `generateContent` calls | Per-call template override — requires code change |
| **Standalone template** (CI) | Explicit `SanitizeUserPrompt` API calls | CI guardrail checks — what the repo currently implements |

**Important**: If `modelArmorConfig` is supplied on a `generateContent` call, `safetySettings` must NOT be supplied (mutually exclusive).

### 1.3 Configuration Steps

**Step 1 — Enable floor settings for inline enforcement:**
```bash
gcloud model-armor floorsettings update \
  --full-uri=projects/PROJECT_ID/locations/global/floorSetting \
  --vertex-ai-enforcement-type=INSPECT_AND_BLOCK
```

**Step 2 — Grant IAM to Vertex AI Service Agent:**
```bash
# Required for inline sanitization
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member='serviceAccount:service-PROJECT_NUMBER@gcp-sa-aiplatform.iam.gserviceaccount.com' \
  --role='roles/modelarmor.user'
```

**Step 3 — Enable Cloud Logging (recommended for audit trail):**
```bash
curl -X PATCH \
  -d '{"aiPlatformFloorSetting":{"enableCloudLogging": true}}' \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://modelarmor.googleapis.com/v1/projects/PROJECT_ID/locations/global/floorSetting?updateMask=aiPlatformFloorSetting.enableCloudLogging"
```

> **Data residency note**: If you have data residency requirements, configure a log sink to route logs to a compliant storage location **before** enabling Cloud Logging.

**Step 4 — Floor settings admin IAM (for managing settings):**
```bash
# Required to update floor settings
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member='user:admin@example.com' \
  --role='roles/modelarmor.floorSettingsAdmin'
```

### 1.4 Blocked Request Behavior

When a prompt or response violates floor settings:

```json
{
  "promptFeedback": {
    "blockReason": "MODEL_ARMOR",
    "blockReasonMessage": "Request blocked by Model Armor policy: jailbreak detected"
  }
}
```

No `generateContent` output is returned when blocked. Agent code must handle this gracefully.

### 1.5 What the Repo Implements

The repo's `terraform/modules/model-armor/main.tf` creates a **standalone template** (`agent-guardrails`) with 4 filter categories:

| Filter | Level | Purpose |
|--------|-------|---------|
| Hate speech | MEDIUM_AND_ABOVE | Block hateful content |
| Harassment | MEDIUM_AND_ABOVE | Block harassment |
| Dangerous | MEDIUM_AND_ABOVE | Block dangerous content |
| Sexually explicit | HIGH | Block explicit content (less aggressive) |
| Jailbreak detection | LOW_AND_ABOVE | Most aggressive — catches subtle prompt injection |
| Malicious URI | ENABLED | Block phishing/malware URLs |
| SDP (basic) | ENABLED | Block credit cards, API keys, SSNs |

This template is consumed by `.github/actions/guardrails/model_armor_check.py` for CI-time guardrail checks. It is **separate** from the inline floor-settings mechanism needed for production.

### 1.6 Key Takeaway

Model Armor is **not** a network-layer firewall. It operates at the Vertex AI API layer. There is no separate VPC route, firewall rule, or proxy needed for the Model Armor → Gemini path. The "outbound" story is: enable floor settings, grant IAM, and all Gemini calls in the project are automatically screened.

---

## 2. Inbound: Agent Engine via PSC

### 2.1 Architecture

```mermaid
flowchart TB
    subgraph External["External / On-Prem"]
        Client["Client Application"]
    end

    subgraph VPCSC["VPC-SC Perimeter"]
        subgraph CustomerVPC["Customer VPC"]
            PSCSub["PSC Subnet<br/>10.0.1.0/28<br/>purpose: PRIVATE_SERVICE_CONNECT"]
            NA["Network Attachment<br/>connection_preference: ACCEPT_MANUAL"]
            FW["Firewall Rule<br/>allow TCP/UDP/ICMP"]
            DNS["Cloud DNS Private Zone<br/>agents.internal."]
        end
    end

    subgraph GoogleManaged["Google-Managed Environment"]
        AE["Agent Engine<br/>Reasoning Engine"]
        PSCIface["PSC Interface<br/>provisioned at deploy time"]
    end

    Client -->|"API call"| AE
    AE --- PSCIface
    PSCIface -->|"Private traffic"| NA
    NA --- PSCSub
    FW -.->|"Controls access"| PSCSub
    DNS -.->|"Resolves names"| NA

    style VPCSC fill:#fce4ec,stroke:#c62828
    style PSCSub fill:#e3f2fd,stroke:#1565c0
    style NA fill:#e8f5e9,stroke:#2e7d32
    style AE fill:#34a853,stroke:#333,color:#fff
```

### 2.2 PSC Configuration — Step by Step

#### Step 1: Create PSC Subnet

**Repo**: `terraform/modules/networking/main.tf`

```hcl
resource "google_compute_subnetwork" "psc_agent_engine" {
  name          = "psc-agent-engine-subnet"
  purpose       = "PRIVATE_SERVICE_CONNECT"  # Dedicated to PSC — not for VMs
  ip_cidr_range = "10.0.1.0/28"             # Minimum /28 (16 IPs)
  region        = var.region                  # Must match Agent Engine region
  network       = var.network_self_link

  log_config {
    aggregation_interval = "INTERVAL_5_SEC"
    flow_sampling        = 0.5               # 50% sampling for debugging
  }
}
```

**Sizing rule**: Allocate **2 IPs per `max_instances`** on Agent Engine. A /28 gives 16 IPs = up to 8 concurrent instances.

**Address constraints**:
- RFC 1918 only
- Excluded ranges: `100.64.0.0/20`, `192.0.0.0/24`, `192.0.2.0/24`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `240.0.0.0/4`
- Dedicate the subnet exclusively to PSC — do not mix with VM workloads

#### Step 2: Create Network Attachment

**Repo**: `terraform/modules/networking/main.tf`

```hcl
resource "google_compute_network_attachment" "agent_engine" {
  name                  = "agent-engine-network-attachment"
  region                = var.region
  connection_preference = "ACCEPT_MANUAL"  # Explicit approval required
  subnetworks           = [google_compute_subnetwork.psc_agent_engine.self_link]
}
```

| Mode | Security | Operational Overhead |
|------|----------|---------------------|
| `ACCEPT_MANUAL` (repo default) | Higher — requires explicit IAM grant per producer | Higher — must grant before each new connection |
| `ACCEPT_AUTOMATIC` | Lower — any authorized producer can connect | Lower — connections auto-accepted |

#### Step 3: Grant IAM to Vertex AI Service Agent

**Repo**: `terraform/modules/pattern-b-agent-engine/main.tf`

```hcl
# Use the VPC network
resource "google_project_iam_member" "vertex_ai_network_user" {
  role   = "roles/compute.networkUser"
  member = "serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-aiplatform.iam.gserviceaccount.com"
}

# Accept PSC connections into the network attachment
resource "google_project_iam_member" "vertex_ai_network_admin" {
  role   = "roles/compute.networkAdmin"
  member = "serviceAccount:service-${PROJECT_NUMBER}@gcp-sa-aiplatform.iam.gserviceaccount.com"
}
```

**Least-privilege alternative** to `compute.networkAdmin`:
- `compute.networkAttachments.get`
- `compute.networkAttachments.update`
- `compute.regionOperations.get`

#### Step 4: Deploy Agent with PSC Interface

**Repo**: `scripts/deploy_agent.py`

```python
config = {}
if network_attachment:
    config["psc_interface_config"] = {
        "network_attachment": network_attachment,
        # Optional: DNS peering for private DNS resolution
        "dns_peering_configs": [
            {
                "domain": "agents.internal.",
                "target_project": "vpc-host-project",
                "target_network": "main-vpc",
            },
        ],
    }

remote_agent = client.agent_engines.create(agent=local_agent, config=config)
```

Agent Engine provisions the PSC interface during deployment. The interface bridges the Google-managed environment to the customer VPC via the network attachment. Multiple agents can share a single network attachment or use dedicated ones.

#### Step 5: DNS Peering

**Repo**: `terraform/modules/cloud-dns/main.tf` (private zone exists; IAM grant is **missing**)

```bash
# Grant DNS peer role to Vertex AI Service Agent (NOT in repo — gap)
gcloud projects add-iam-policy-binding VPC_HOST_PROJECT \
  --member='serviceAccount:service-PROJECT_NUMBER@gcp-sa-aiplatform.iam.gserviceaccount.com' \
  --role='roles/dns.peer'
```

DNS peering enables agents to resolve `mcp-sharepoint.agents.internal.` to the internal Cloud Run service URL. Without it, agents cannot discover internal MCP servers.

#### Step 6: Firewall Rules (Optional but Recommended)

**NOT in repo — gap**

```bash
gcloud compute firewall-rules create allow-psc-agent-engine \
  --network NETWORK \
  --allow tcp:0-65535,udp:0-65535,icmp \
  --source-ranges 10.0.0.0/8  # Adjust to actual compute/on-prem ranges
```

Required for on-prem or compute endpoints to communicate with PSC interfaces.

### 2.3 Shared VPC Topology

```mermaid
flowchart TB
    subgraph HostProject["Host Project"]
        VPC["Shared VPC Network"]
        PSCSub2["PSC Subnet<br/>(created in host project)"]
        DNSZone["Cloud DNS Private Zone<br/>agents.internal."]
    end

    subgraph ServiceProject["Service Project"]
        NA2["Network Attachment<br/>(recommended here)"]
        AE2["Agent Engine Deployment"]
        VAISA["Vertex AI Service Agent<br/>service-{NUM}@gcp-sa-aiplatform..."]
    end

    VAISA -->|"compute.networkUser"| HostProject
    VAISA -->|"compute.networkAdmin"| ServiceProject
    VAISA -->|"dns.peer"| HostProject
    NA2 -->|"references"| PSCSub2
    AE2 -->|"psc_interface_config"| NA2

    style HostProject fill:#e3f2fd,stroke:#1565c0
    style ServiceProject fill:#e8f5e9,stroke:#2e7d32
```

**Key rule**: Network attachment is recommended in the **service project** (simplifies permissions). PSC subnet is created in the **host project** (where the VPC lives). This topology is implemented by setting `host_project_id` on the `networking`, `cloud-dns`, and `pattern-b-agent-engine` modules — see feature [010-shared-vpc-support](../010-shared-vpc-support/quickstart.md) for the deployment walkthrough. The `terraform/environments/staging/` root module wires this through automatically via `local.effective_host_project_id`.

---

## 3. VPC-SC Perimeter Configuration

### 3.1 Architecture

```mermaid
flowchart TB
    subgraph ACM["Access Context Manager - Org Level"]
        AP["Access Policy"]
        AL["Access Levels<br/>corporate subnets, VPN, identity groups"]
    end

    subgraph Perimeter["VPC-SC Perimeter"]
        P1["Project: agent-platform"]

        subgraph Restricted["Restricted Services"]
            S1["aiplatform.googleapis.com"]
            S2["storage.googleapis.com"]
            S3["run.googleapis.com"]
            S4["discoveryengine.googleapis.com"]
            S5["compute.googleapis.com"]
        end

        subgraph Ingress["Ingress Policies"]
            I1["FROM: Corporate access levels<br/>TO: All projects, All services"]
            I2["FROM: Reasoning Engine SA<br/>gcp-sa-aiplatform-re<br/>TO: storage + artifactregistry"]
        end

        subgraph Egress["Egress Policies"]
            E1["FROM: Any identity<br/>TO: Host project, Compute Engine API"]
        end
    end

    AP --> P1
    AL --> I1

    style Perimeter fill:#fce4ec,stroke:#c62828
    style Restricted fill:#e8eaf6,stroke:#283593
    style I2 fill:#fff3e0,stroke:#e65100
```

### 3.2 Restricted Services

**Repo**: `terraform/modules/vpc-sc/main.tf` (module exists, **commented out** in dev)

```hcl
restricted_services = [
  "aiplatform.googleapis.com",        # Vertex AI — MANDATORY
  "storage.googleapis.com",           # GCS — model artifacts, agent source
  "run.googleapis.com",               # Cloud Run — Pattern C MCP servers
  "discoveryengine.googleapis.com",   # Discovery Engine — agent registration
]
```

**Best practice**: Restrict ALL services to mitigate data exfiltration risk. The repo restricts only the services it uses.

### 3.3 Required Ingress and Egress Policies (NOT in repo — gap)

**Ingress Policy 1** — Corporate access:
- FROM: Access level (allowed corporate subnets, VPN, identity groups)
- TO: All projects, all services

**Ingress Policy 2** — Agent Engine deployment (critical):
- FROM: Reasoning Engine Service Agent (`service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com`)
- TO: `storage.googleapis.com`, `artifactregistry.googleapis.com`
- **Without this, Agent Engine deployment will fail inside the perimeter**

**Egress Policy** — Cross-project communication:
- FROM: Any identity in perimeter
- TO: Host project, Compute Engine API (all methods)
- Required for PSC bidirectional traffic between host and service projects

### 3.4 Agent Engine Behavior Inside VPC-SC

When Agent Engine is deployed inside a perimeter:

1. **Default internet egress is blocked** — the Google-managed environment loses its fallback internet path
2. **All traffic routes through PSC** — into the customer VPC via the network attachment
3. **Retained access**: Google APIs within the perimeter (BigQuery, Cloud SQL, Vertex AI, etc.)
4. **Internet access requires explicit proxy** (see Section 4)

### 3.5 Recommended Org Policies for Cloud Run (Pattern C)

```
run.allowedIngress = "internal"           # or "internal-and-gclb"
```

Ensures Cloud Run services reject external traffic, complementing VPC-SC.

### 3.6 Activation Path

**Current status**: VPC-SC module exists in repo but is commented out — requires org-level Access Context Manager policy.

**Recommended rollout**:
1. Coordinate with org admin to create Access Context Manager policy
2. Deploy perimeter in **dry-run mode** first — logs violations without blocking
3. Monitor dry-run logs for false positives (especially the Reasoning Engine SA ingress)
4. Switch to **enforced mode** after validating no legitimate traffic is blocked

---

## 4. Internet Egress for Agent Engine

### 4.1 The Problem

Agent Engine workloads that need to reach external APIs (e.g., SharePoint via WIF, third-party REST APIs) **cannot** do so when:
- PSC routes all traffic into the customer VPC (always true when PSC is configured)
- VPC-SC blocks the Google-managed environment's fallback internet path (true when perimeter is enforced)

**Critical**: Even **without VPC-SC**, PSC-connected Agent Engine has no default internet path. The customer VPC must explicitly provide one.

### 4.2 Option A: Self-Managed Proxy VM + Cloud NAT

```mermaid
flowchart LR
    AE["Agent Engine"] -->|"PSC Interface"| VPC["Customer VPC"]
    VPC --> Proxy["Proxy VM<br/>Squid / Envoy<br/>RFC 1918"]
    Proxy --> NAT["Cloud NAT"]
    NAT --> Internet["Public Internet"]

    style AE fill:#34a853,stroke:#333,color:#fff
    style Proxy fill:#fff3e0,stroke:#e65100
    style NAT fill:#e3f2fd,stroke:#1565c0
    style Internet fill:#f5f5f5,stroke:#666
```

| Component | Purpose | Notes |
|-----------|---------|-------|
| Proxy VM | Routes HTTP(S) traffic from agents to internet | RFC 1918 address, any proxy (Squid, Envoy) |
| Cloud NAT | Provides outbound internet for the proxy VM (no external IP) | Must be manually provisioned |
| Agent config | Points agent runtime at the proxy | `HTTP_PROXY`/`HTTPS_PROXY` env vars |

This is the pattern explicitly documented by Google for Agent Engine PSC egress.

### 4.3 Option B: Secure Web Proxy (SWP) — Managed Alternative

```mermaid
flowchart LR
    AE2["Agent Engine"] -->|"PSC Interface"| VPC2["Customer VPC"]
    VPC2 --> SWP["Secure Web Proxy<br/>Managed service<br/>RFC 1918"]
    SWP --> NAT2["Cloud NAT<br/>auto-provisioned"]
    NAT2 --> Internet2["Public Internet"]

    style AE2 fill:#34a853,stroke:#333,color:#fff
    style SWP fill:#e8f5e9,stroke:#2e7d32
    style NAT2 fill:#e3f2fd,stroke:#1565c0
    style Internet2 fill:#f5f5f5,stroke:#666
```

Google Cloud **Secure Web Proxy (SWP)** is a managed service that fills the same role as a self-managed proxy VM but eliminates operational overhead. SWP sits in the customer VPC on an RFC 1918 address and inspects/routes outbound HTTP(S) traffic.

| Component | Purpose | Notes |
|-----------|---------|-------|
| Secure Web Proxy | Managed egress proxy with policy engine | No VM patching, no OS maintenance |
| Cloud NAT | Outbound internet for SWP | **Auto-provisioned** when SWP instance is created |
| Agent config | Points agent runtime at SWP | `HTTP_PROXY`/`HTTPS_PROXY` env vars (explicit mode) or VPC route (next-hop mode) |

**Key advantages over a proxy VM:**

- **Managed service** — no VM lifecycle, patching, or proxy software config
- **Auto-provisioned Cloud NAT** — created automatically with the SWP instance
- **URL-based policy rules** — allow/deny egress by domain using CEL expressions:
  ```yaml
  # Example: only allow SharePoint Graph API and Google APIs
  sessionMatcher: "host() == 'graph.microsoft.com' || host().endsWith('.googleapis.com')"
  ```
- **Optional TLS inspection** — decrypt and inspect HTTPS traffic via Certificate Authority Service
- **Two routing modes**:
  - **Explicit**: Agent sets `HTTP_PROXY` to SWP's RFC 1918 IP (same as proxy VM)
  - **Next-hop**: VPC route sends matching traffic through SWP transparently (no agent config needed)

**Caveat**: Google's Agent Engine documentation specifically mentions "proxy VM" for PSC egress. SWP is not explicitly documented as a tested path for this use case. Architecturally it should work — SWP has an RFC 1918 address in the VPC, which is exactly what the PSC interface can route to — but this should be validated in a non-prod environment before committing to it for production.

### 4.4 Comparison

| Factor | Proxy VM (Option A) | Secure Web Proxy (Option B) |
|--------|--------------------|-----------------------------|
| Documented for Agent Engine | Yes (explicitly) | No (architecturally compatible) |
| Operational overhead | High (VM patching, proxy config, scaling) | Low (managed service) |
| Cloud NAT | Manual provisioning | Auto-provisioned |
| URL-based egress policy | Manual proxy config (Squid ACLs, Envoy routes) | Built-in CEL-based rules |
| TLS inspection | Manual (mitmproxy, Squid SSL bump) | Built-in via CA Service |
| Routing modes | Explicit only (HTTP_PROXY) | Explicit or next-hop (transparent) |
| Cost | Compute Engine VM(s) + NAT | SWP per-GB pricing + NAT |
| HA / scaling | Manual (MIG, health checks) | Managed by Google |

**Recommendation**: Start with SWP in a non-prod environment to validate it works with Agent Engine PSC interfaces. If validated, use SWP for production — it significantly reduces operational burden and provides better policy controls. Fall back to proxy VM only if SWP doesn't work with the PSC interface routing.

### 4.5 Design Considerations (both options)

- **Domain allowlisting**: Restrict egress to approved external domains only (defense in depth). SWP makes this native; proxy VM requires manual ACL config.
- **Logging**: Enable access logs for audit trail. SWP logs to Cloud Logging natively; proxy VM requires syslog/stdout export.
- **Cloud NAT logging**: Enable to track NAT translations for debugging connectivity issues.
- **Proxy sizing** (Option A only): Scale based on agent egress volume. Consider a managed instance group for HA.

---

## 5. Consolidated Module Map

```mermaid
flowchart TB
    subgraph TFModules["Terraform Modules (terraform/modules/)"]
        Net["networking<br/>PSC subnet + attachment"]
        VPC["vpc-sc<br/>service perimeter"]
        MA["model-armor<br/>sanitization template"]
        PB["pattern-b-agent-engine<br/>APIs + IAM"]
        PC["pattern-c-external<br/>Cloud Run + Cloud Armor"]
        IAM["iam<br/>3 service accounts"]
        DNS["cloud-dns<br/>agents.internal. zone"]
        KMS["kms<br/>CMEK (commented out)"]
        OBS["observability<br/>log sinks + buckets"]
        AR["artifact-registry<br/>container images"]
    end

    subgraph Env["Environment (terraform/environments/dev/)"]
        Dev["dev/main.tf<br/>wires all modules"]
    end

    Dev --> Net
    Dev --> MA
    Dev --> PB
    Dev --> IAM
    Dev --> DNS
    Dev --> OBS
    Dev --> AR
    Dev -.->|"commented out"| VPC
    Dev -.->|"commented out"| KMS
    Dev -.->|"commented out"| PC

    Net -->|"network_attachment_self_link"| PB
    IAM -->|"agent_engine_sa_email"| PB
    IAM -->|"mcp_server_sa_email + agent_engine_sa_email"| PC

    style VPC fill:#fce4ec,stroke:#c62828
    style MA fill:#ff9900,stroke:#333,color:#000
    style Net fill:#e3f2fd,stroke:#1565c0
    style PB fill:#34a853,stroke:#333,color:#fff
```

---

## 6. Gaps and Recommendations

| # | Gap | Status | Implementation |
|---|-----|--------|----------------|
| 1 | Model Armor floor settings | DONE | `scripts/setup-model-armor-floor-settings.sh` (gcloud + curl provisioning script) |
| 2 | `roles/modelarmor.user` on Vertex AI SA | DONE | IAM binding added to `terraform/modules/pattern-b-agent-engine/main.tf` |
| 3 | VPC-SC ingress policy for Reasoning Engine SA | DONE | Ingress policy added to `terraform/modules/vpc-sc/main.tf` (RE SA → storage + artifactregistry) |
| 4 | VPC-SC egress policy | DONE | Dynamic egress policy added to `terraform/modules/vpc-sc/main.tf` (host project, Compute Engine API) |
| 5 | DNS peer role (`roles/dns.peer`) | DONE | IAM binding added to `terraform/modules/pattern-b-agent-engine/main.tf` |
| 6 | Internet egress | DONE | New `terraform/modules/secure-web-proxy/` module (SWP with URL-based policy, commented out in dev) |
| 7 | Firewall rules for PSC subnet | DONE | `google_compute_firewall` added to `terraform/modules/networking/main.tf` |
| 8 | DNS peering in deploy script | DONE | `--dns-domain`, `--dns-target-project`, `--dns-target-network` args added to `scripts/deploy_agent.py` |
| 9 | Cloud Logging for Model Armor | DONE | Included in `scripts/setup-model-armor-floor-settings.sh` (enables `enableCloudLogging`) |
| 10 | Full Shared VPC support (host-project subnet, firewall, DNS zone, cross-project Vertex AI SA IAM) | DONE | `host_project_id` input added to `networking`, `cloud-dns`, and `pattern-b-agent-engine` modules; wired through `terraform/environments/staging/main.tf`. See feature [010-shared-vpc-support](../010-shared-vpc-support/) (closes issue #28) |

---

## 7. Architecture Review Discussion Points

1. **Model Armor: template vs. floor settings** — The repo maintains standalone templates for CI checks and gateway policies, plus opt-in declarative floor settings for project-wide inline screening. Floor settings enforce a baseline; templates can apply stricter per-agent policies.

2. **VPC-SC activation path** — The module requires an org-level Access Context Manager policy. Start with a dry-run perimeter before enforcing, and verify the Reasoning Engine SA and Agent Identity SPIFFE ingress rules are populated.

3. **Internet egress design** — Proxy VM (documented path) vs. Secure Web Proxy (managed URL-based policy, TLS inspection, and auto-provisioned NAT). Define the external domain allowlist early and validate in non-prod first.

4. **PSC subnet sizing** — Current /28 supports 8 concurrent Agent Engine instances (2 IPs each). Size the subnet upfront for expected concurrency, as expanding later requires reprovisioning.

5. **Shared VPC topology** — Supported end-to-end via `host_project_id` on the `networking`, `cloud-dns`, and `pattern-b-agent-engine` modules (feature 010-shared-vpc-support). PSC subnet, PSC firewall, and private DNS zone land in the host project; network attachment stays in the service project; cross-project `compute.networkUser` + `dns.peer` bindings are added for the service-project Vertex AI Service Agent on the host project. Confirm host-project IAM prerequisites before applying.

6. **`compute.networkAdmin` scope** — Currently granted at project level. Consider a custom role with only the 3 required permissions (`compute.networkAttachments.{get,update}`, `compute.regionOperations.get`) for least-privilege in production.
