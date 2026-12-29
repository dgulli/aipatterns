# Research: Vertex AI Networking Patterns

**Branch**: `009-vertex-ai-networking-briefing` | **Date**: 2026-04-17

## R-1: Outbound Connectivity — Model Armor Integration with Vertex AI

### Decision
Model Armor integrates **inline** with Vertex AI via project-level "floor settings" — it is NOT a separate network hop or proxy. When floor settings are configured with `INSPECT_AND_BLOCK` enforcement, all `generateContent` API calls to Gemini endpoints in the project are automatically screened on both request and response. No explicit routing or proxy is needed.

### Rationale
- Floor settings are the **project-level inline enforcement** mechanism — they screen all Gemini `generateContent` calls transparently
- Standalone templates (what the repo implements) serve a different purpose: **template conformance** (org/folder level) and **CI guardrail checks**
- Floor settings and templates coexist: if floor settings are enabled, any template in the project must conform to the floor settings
- The `generateContent` method also supports an optional `modelArmorConfig` object for per-call template-based sanitization (alternative to floor settings)

### Key Findings
- **IAM**: Vertex AI Service Agent needs `roles/modelarmor.user` to invoke sanitization; floor settings admin needs `roles/modelarmor.floorSettingsAdmin`
- **Enforcement modes**: `INSPECT_AND_BLOCK` (active blocking) is the production mode
- **Blocking behavior**: Returns `promptFeedback.blockReason: "MODEL_ARMOR"` with `blockReasonMessage` detailing the violation
- **Cloud Logging**: Enabled by default in console for Vertex AI floor settings; logs include prompt, response, evaluation results, and metadata. Data residency: must configure log sink to compliant location before enabling
- **Interaction with safetySettings**: If `modelArmorConfig` is supplied on a `generateContent` call, `safetySettings` must NOT be supplied (mutually exclusive)

### Alternatives Considered
- **Standalone template per-call**: More granular but requires code changes to pass `modelArmorConfig` on every call. Floor settings are zero-code-change.
- **Service Extensions integration**: Uses templates (not floor settings) for inline enforcement. More complex, suited for custom proxy deployments.
- **Gemini Enterprise integration**: Also uses templates only. Separate integration path.

### Source
Google developer knowledge (Model Armor + Vertex AI integration docs), repo `terraform/modules/model-armor/main.tf`

---

## R-2: Inbound Connectivity — PSC for Agent Engine

### Decision
Agent Engine uses Private Service Connect (PSC) interfaces provisioned during agent deployment. The network attachment in the customer VPC is the bridge. Traffic is entirely private — no public internet traversal.

### Rationale
PSC is the only supported private networking mechanism for Agent Engine. The PSC interface is provisioned at deploy time via the SDK `psc_interface_config` parameter, not through Terraform. Terraform provides the underlying infrastructure (subnet, network attachment, IAM).

### Key Findings
- **PSC subnet**: Minimum /28, purpose `PRIVATE_SERVICE_CONNECT`, RFC 1918 only (excludes `100.64.0.0/20`, `192.0.0.0/24`, `192.0.2.0/24`, `198.18.0.0/15`, `198.51.100.0/24`, `203.0.113.0/24`, `240.0.0.0/4`)
- **IP sizing**: 2 IPs per `max_instances` on Agent Engine
- **Network attachment**: `ACCEPT_MANUAL` (more secure, explicit approval) or `ACCEPT_AUTOMATIC` (simpler)
- **Vertex AI Service Agent IAM**:
  - `roles/compute.networkAdmin` — accept PSC connections into network attachment (or custom role: `compute.networkAttachments.get`, `.update`, `compute.regionOperations.get`)
  - `roles/compute.networkUser` — use the VPC network (required for Shared VPC)
- **Deploy-time config**: `psc_interface_config.network_attachment` passed to `client.agent_engines.create()`
- **Firewall rules**: Optional but recommended — allow TCP/UDP/ICMP from compute and on-prem endpoints to PSC subnet
- **Multiple agents**: Can share a single network attachment or use dedicated ones

### Shared VPC Considerations
- Subnet: created in **host project**
- Network attachment: recommended in **service project** (simplifies permissions)
- Vertex AI SA in service project needs `compute.networkUser` on host project
- Vertex AI SA in service project needs `compute.networkAdmin` on service project (where attachment lives)
- If attachment is in host project instead: enable Vertex AI API in host project, create SA with `gcloud beta services identity create`, grant `compute.networkAdmin` on host project

### Source
Google developer knowledge (PSC for Agent Engine docs), repo `terraform/modules/networking/main.tf`, `terraform/modules/pattern-b-agent-engine/main.tf`, `scripts/deploy_agent.py`

---

## R-3: VPC-SC Perimeter Configuration for Agent Engine

### Decision
VPC-SC perimeter restricts `aiplatform.googleapis.com` (mandatory) plus recommended services (`storage.googleapis.com`, `run.googleapis.com`, `discoveryengine.googleapis.com`). Best practice: restrict all services.

### Rationale
VPC-SC prevents data exfiltration from Google-managed environments. When Agent Engine is inside a perimeter, it retains access to allowed Google APIs (BigQuery, Cloud SQL, Vertex AI) but loses default internet egress.

### Key Findings
- **Mandatory restricted service**: `aiplatform.googleapis.com`
- **Recommended additions**: `storage.googleapis.com` (model artifacts, agent source), `compute.googleapis.com` (PSC/networking), `run.googleapis.com` (Pattern C MCP), `discoveryengine.googleapis.com` (agent registration)
- **Best practice**: Restrict ALL services to mitigate exfiltration risk
- **Dry-run mode**: Recommended before enforcement — logs violations without blocking
- **Ingress policy required for Agent Engine**: Must allow ingress from **Reasoning Engine Service Agent** (`service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) to `storage.googleapis.com` and `artifactregistry.googleapis.com` services
- **Egress policy**: Required for bidirectional communication between service projects and host project (Compute Engine API)
- **Org policy for Cloud Run**: Set `run.allowedIngress` to `internal` or `internal-and-gclb`
- **Internet egress**: Blocked when inside perimeter — requires explicit proxy + Cloud NAT

### Source
Google developer knowledge (VPC-SC for Vertex AI docs), repo `terraform/modules/vpc-sc/main.tf`

---

## R-4: Internet Egress for Agent Engine

### Decision
Agent Engine **never** has default internet egress when PSC is configured (with or without VPC-SC). Internet access requires an explicit proxy VM + Cloud NAT in the customer VPC.

### Rationale
When PSC routes Agent Engine traffic into the customer VPC, the VPC's routing rules apply. By default, VPCs do not provide outbound internet for PSC interface traffic. VPC-SC makes this stricter by also blocking the Google-managed fallback path.

### Key Findings
- **Without VPC-SC + with PSC**: No default internet path — VPC must explicitly provide one
- **With VPC-SC + with PSC**: Even stricter — Google-managed fallback also blocked
- **Solution**: Proxy VM (RFC 1918 address) + Cloud NAT gateway
- **No prescribed proxy**: Squid, Envoy, or any HTTP proxy works
- **Agent configuration**: Set proxy address in runtime environment (e.g., `HTTP_PROXY`/`HTTPS_PROXY` env vars, or pass to `pip install` for package installation)
- **Cloud NAT**: Only used when VPC-SC perimeter blocks default internet; without VPC-SC, standard VPC routing can provide egress via other means

### Alternatives Considered
- **Direct NAT without proxy**: Not possible — PSC interface traffic needs to be routed through a VM that can reach Cloud NAT
- **VPC connector**: Not applicable to Agent Engine (Cloud Run feature only)

### Source
Google developer knowledge (Agent Engine egress docs)

---

## R-5: DNS Peering for Agent Engine

### Decision
DNS peering allows deployed agents to resolve private DNS names using Cloud DNS private zones in the customer VPC. Required for agents that call internal services (e.g., MCP servers on Cloud Run via `agents.internal.` domain).

### Key Findings
- **IAM**: Vertex AI Service Agent needs `roles/dns.peer` on the VPC host project
- **Configuration**: Passed at deploy time via `psc_interface_config.dns_peering_configs` with `domain`, `target_project`, `target_network`
- **Shared VPC**: Grant `dns.peer` to the service project's Vertex AI SA on the host project
- **Repo status**: `terraform/modules/cloud-dns/main.tf` creates the private DNS zone (`agents.internal.`) but `roles/dns.peer` is NOT granted in any module

### Source
Google developer knowledge (PSC DNS peering docs), repo `terraform/modules/cloud-dns/main.tf`

---

## R-6: Repo Implementation Gap Analysis

| Area | Repo Status | Gap | Priority |
|------|-------------|-----|----------|
| Model Armor template (standalone) | Implemented — 4 filters, CI guardrail checks | None | N/A |
| Model Armor floor settings (inline) | Not configured | No Terraform resource or gcloud script for `INSPECT_AND_BLOCK` enforcement | High |
| `roles/modelarmor.user` on Vertex AI SA | Not granted | Required for floor settings to work | High |
| PSC subnet + network attachment | Implemented — /28, ACCEPT_MANUAL, flow logs | None | N/A |
| Firewall rules for PSC subnet | Not implemented | Optional but recommended for on-prem/compute connectivity | Medium |
| Vertex AI SA IAM (network) | Implemented — `networkUser` + `networkAdmin` | None | N/A |
| DNS peer role (`roles/dns.peer`) | Not granted | Required for private DNS resolution from agents | High |
| DNS peering in deploy script | Not in `deploy_agent.py` | `dns_peering_configs` not passed at deploy time | Medium |
| VPC-SC perimeter | Module exists, commented out in dev | Needs org-level Access Context Manager policy | High (customer-dependent) |
| VPC-SC ingress policy | Not defined | Must allow Reasoning Engine SA → `storage` + `artifactregistry` | High |
| VPC-SC egress policy | Not defined | Must allow host/service project bidirectional Compute Engine comms | High |
| Internet egress proxy + Cloud NAT | Not implemented | No proxy VM, NAT, or routing config | High (if agents need internet) |
| Cloud Armor for Agent Engine | Not implemented (only for Pattern C) | No rate limiting on Agent Engine endpoint | Medium |
| Cloud Logging for Model Armor | Not configured | No audit trail for blocked/allowed prompts | Medium |
