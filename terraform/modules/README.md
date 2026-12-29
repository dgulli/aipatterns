---
path: terraform/modules
purpose: Reusable Terraform module library for the AIPatterns GCP deployment.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/iam
    example: 'module "iam" { source = "../../modules/iam" }'
  - kind: terraform_module
    name: terraform/modules/networking
    example: 'module "networking" { source = "../../modules/networking" }'
  - kind: terraform_module
    name: terraform/modules/pattern-b-agent-engine
    example: 'module "agent_engine" { source = "../../modules/pattern-b-agent-engine" }'
  - kind: terraform_module
    name: terraform/modules/vpc-sc
    example: 'module "vpc_sc" { source = "../../modules/vpc-sc" }'
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - terraform
  - terraform/environments
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Terraform Modules

## Purpose

This folder is the reusable Terraform module library for AIPatterns. Each subfolder is a self-contained module that encapsulates exactly one concern (IAM, networking, KMS, observability, a deployment pattern, etc.) and is composed by the environment roots under `terraform/environments/`. Modules here never reference an environment directly; environment-specific values flow in through input variables.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent-gateway/` | terraform module | GA Agent Gateway (ingress and egress), IAP SPIFFE request authz, optional Model Armor content authz, and private VPC connectivity. |
| `artifact-registry/` | terraform module | Docker repository (`ai-agents`) in Artifact Registry for container images. |
| `cloud-dns/` | terraform module | Private DNS zone and DNS peering for Agent Engine private service discovery. |
| `finops-guardrails/` | terraform module | Standardized resource labels, billing budget alerts, Vertex AI quota preferences, and quota utilization alerts. |
| `iam/` | terraform module | Service accounts (Cloud Run / MCP, CI) and least-privilege role bindings. |
| `kms/` | terraform module | KMS keyring and customer-managed encryption keys (CMEK) for platform resources. |
| `model-armor/` | terraform module | Regional Model Armor template plus declarative project-level floor settings (`AI_PLATFORM` and `GOOGLE_MCP_SERVER`). |
| `networking/` | terraform module | PSC subnet and network attachment for the Agent Engine Private Service Connect interface. |
| `observability/` | terraform module | Cloud Logging sinks, Telemetry API enablement, and monitoring configuration for Agent Runtime and Cloud Run workloads. |
| `pattern-b-agent-engine/` | terraform module | Pattern B infrastructure: Agent Runtime PSC network attachment, API enablement, and DNS peering. |
| `pattern-c-external/` | terraform module | Pattern C infrastructure: authenticated MCP server on Cloud Run with VPC connector, labels, and service account. |
| `secure-web-proxy/` | terraform module | Managed Secure Web Proxy for controlled outbound internet egress from PSC-attached agents. |
| `vpc-sc/` | terraform module | VPC Service Controls perimeter with GA Agent Identity SPIFFE ingress rules and Shared VPC egress policies. |

## Usage

Modules are consumed from an environment root under `terraform/environments/<env>/`. Use a relative `source` path and pass environment-specific values as inputs:

```hcl
module "iam" {
  source     = "../../modules/iam"
  project_id = var.project_id
}

module "networking" {
  source            = "../../modules/networking"
  project_id        = var.project_id
  region            = var.region
  network_self_link = var.shared_vpc_self_link
}

module "agent_engine" {
  source            = "../../modules/pattern-b-agent-engine"
  project_id        = var.project_id
  region            = var.region
  network_self_link = var.shared_vpc_self_link
}
```

Each module exposes its own `variables.tf` and `outputs.tf`; consult the module's own `README.md` (where present) and source for the exact input contract.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`), `hashicorp/google-beta` (`~> 7.0`) — pinned in modules that need beta resources (e.g. `pattern-b-agent-engine`, `finops-guardrails`).
- **Tools**: `terraform` (>= 1.5 recommended), `gcloud` for authentication.
- **Env vars**: `GOOGLE_APPLICATION_CREDENTIALS` or an active `gcloud auth application-default login` session; environment roots additionally read `TF_VAR_project_id`, `TF_VAR_region`.
- **GCP APIs / IAM**: APIs touched across the library include `aiplatform.googleapis.com`, `run.googleapis.com`, `artifactregistry.googleapis.com`, `cloudkms.googleapis.com`, `dns.googleapis.com`, `logging.googleapis.com`, `monitoring.googleapis.com`, `accesscontextmanager.googleapis.com`, and `modelarmor.googleapis.com`. The runner principal needs broad project-admin equivalents — typically `roles/owner` on the target project (or the equivalent set of `roles/iam.serviceAccountAdmin`, `roles/compute.networkAdmin`, `roles/cloudkms.admin`, `roles/artifactregistry.admin`, `roles/logging.admin`, `roles/run.admin`, `roles/aiplatform.admin`, and `roles/accesscontextmanager.policyAdmin`).

## Related Folders

- Parent: [`terraform`](../README.md) — Terraform root with backend configuration and top-level guidance.
- Sibling: [`terraform/environments`](../environments/README.md) — environment roots that compose these modules.
- Consumers:
  - [`terraform/environments/dev`](../environments/dev/) — development root.
  - [`terraform/environments/staging`](../environments/staging/) — staging root.

## Conventions & Gotchas

- Module folder names are kebab-case; module instance names in callers should be snake_case (e.g. `module "pattern_b_agent_engine"`).
- Modules MUST NOT hard-code environment values — pass everything via variables so the same module works across `dev` and `staging`.
- `pattern-b-agent-engine` and `model-armor` require the `google-beta` provider; ensure callers declare both providers in their `required_providers` block.
- `vpc-sc` operates on an Access Context Manager policy that lives at the org level; the runner needs `roles/accesscontextmanager.policyAdmin` on the parent organization, not just the project.
