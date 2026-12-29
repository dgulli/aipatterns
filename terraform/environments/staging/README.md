---
path: terraform/environments/staging
purpose: Staging root Terraform module — reference environment for deploying into an existing VPC, with full Shared VPC support (host-project subnet, firewall, DNS zone, and cross-project IAM).
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/environments/staging
    example: 'terraform -chdir=terraform/environments/staging apply'
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - terraform/environments
  - terraform/environments/dev
  - terraform/modules
generated_by: technical-writer:technical-writer
generated_at: 2026-04-17
---

# Staging Environment Root Module

## Purpose

This folder is the Terraform root module for the **staging** environment — the reference setup for deploying the AI Platform into an **existing VPC network**. This is the production-shaped topology.

**Key difference from `dev`**: staging does NOT create its own VPC. The network is passed in via `var.network_self_link` and must already exist. This matches how a real customer deployment works — a platform team provisions the VPC, and the AI Platform modules are consumed into it.

## When to use dev vs staging

| Environment | VPC | Use case |
|-------------|-----|----------|
| `dev` | Creates its own VPC (`ai-platform-dev`) | Quick iteration, self-contained testing, demos, throwaway infra |
| `staging` | Requires an existing VPC | Validating the deployment shape a real customer will use; testing against a pre-provisioned network; Shared VPC dry-runs |

Use `dev` when you want a single `terraform apply` to bring up everything. Use `staging` when you want to verify the deployment works against a VPC you don't control.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Root module wiring `iam`, `artifact_registry`, `networking`, `cloud_dns`, `observability`, `model_armor`, and `pattern_b`. VPC-SC, KMS, Secure Web Proxy, and Pattern C modules included commented out. |
| `variables.tf` | terraform | Input variables: required (`project_id`, `network_self_link`), optional (`region`, `host_project_id`, `psc_subnet_cidr`, `gemini_app_id`), and VPC-SC-only (`project_number`, `access_policy_id`, `access_level_name`, `reasoning_engine_sa_email`). |
| `outputs.tf` | terraform | Re-exports service account emails, Artifact Registry URL, network attachment ID, DNS zone name. |
| `terraform.tfvars.example` | example | Sample values showing single-project and Shared VPC variants. |

## Usage

### Single-project mode (network in same project as Agent Engine)

```bash
cd terraform/environments/staging
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars — set project_id and network_self_link
terraform init
terraform plan
terraform apply
```

### Shared VPC mode (network in a host project)

```hcl
# terraform.tfvars
project_id        = "my-service-project"
host_project_id   = "my-vpc-host-project"
network_self_link = "projects/my-vpc-host-project/global/networks/main-vpc"
```

```bash
terraform apply
```

## Shared VPC Considerations

This environment supports both single-project and full Shared VPC topologies. Set `host_project_id` in `terraform.tfvars` to flip modes:

### Implemented pattern

| Resource | Single-project mode (`host_project_id=""`) | Shared VPC mode (`host_project_id="<host>"`) |
|----------|-------------------------------------------|---------------------------------------------|
| PSC subnet (`google_compute_subnetwork.psc_agent_engine`) | Service project | **Host project** |
| PSC firewall (`google_compute_firewall.allow_psc_agent_engine`) | Service project | **Host project** (firewall follows VPC) |
| Private DNS zone (`google_dns_managed_zone.agent_internal`) | Service project | **Host project** |
| Network attachment (`google_compute_network_attachment.agent_engine`) | Service project | Service project (unchanged — Google-recommended Shared VPC pattern) |
| Vertex AI Service Agent IAM: `compute.networkUser`, `compute.networkAdmin`, `dns.peer`, `modelarmor.user` on service project | ✅ | ✅ (unchanged) |
| Vertex AI Service Agent IAM: `compute.networkUser`, `dns.peer` on host project | — | ✅ **added** (cross-project) |

### Prerequisites (Shared VPC mode)

The applying principal must hold the following roles on the **host project**:

**Host project** (`host_project_id`):

- `roles/compute.networkAdmin` — for PSC subnet creation (not firewalls — see below)
- `roles/compute.securityAdmin` — for PSC firewall creation; `networkAdmin` grants read-only on firewalls per Google's IAM docs
- `roles/dns.admin` — for the private DNS zone
- `roles/resourcemanager.projectIamAdmin` — for cross-project IAM bindings on the host
- `roles/serviceusage.serviceUsageAdmin` — to enable Compute and DNS APIs if not already on

**Service project** (`project_id`), for the standard AI Platform stack:

- `roles/compute.networkAdmin` — for network attachment creation
- `roles/dns.admin` — single-project mode only (not needed when DNS zone is on host)
- `roles/artifactregistry.admin` — for the `ai-agents` repository
- `roles/iam.serviceAccountAdmin` — for Agent Engine, MCP server, CI pipeline service accounts
- `roles/logging.configWriter` — for observability module log sinks and bucket configs
- `roles/resourcemanager.projectIamAdmin` — for the Vertex AI SA IAM bindings
- `roles/serviceusage.serviceUsageAdmin` — for API enablement
- `roles/storage.admin` — for Agent Engine staging bucket (when introduced)

No additional provider aliases are required — cross-project resources set `project = ...` explicitly.

### Single-project vs Shared VPC decision

| You want | Set `host_project_id` to |
|----------|---------------------------|
| Quick iteration; VPC is in the same project as Agent Engine | leave empty (default) or equal to `project_id` |
| Production Shared VPC; VPC is in a dedicated host project | the host project ID |

### End-to-end walkthrough

See [`specs/010-shared-vpc-support/quickstart.md`](../../../specs/010-shared-vpc-support/quickstart.md) for a step-by-step Shared VPC deployment and validation guide.

### Migration from single-project to Shared VPC

**Not supported in-place.** Flipping `host_project_id` on an existing deployment would destroy and recreate the subnet, breaking the in-use network attachment. Acceptable approaches:

1. **Clean re-deploy**: `terraform destroy`, then re-apply with `host_project_id` set. Fine for staging/non-prod.
2. **Manual state move**: Create the subnet + DNS zone in the host project out-of-band, `terraform state rm` the service-project resources, `terraform import` the host-project resources back in. Advanced; document the commands per-environment.

Prior limitations tracking moved under issue #28 (resolved via feature 010-shared-vpc-support).

## Dependencies & Environment

- **External libraries**: `hashicorp/google ~> 7.0`, `hashicorp/google-beta ~> 7.0`; `terraform >= 1.5`.
- **Tools**: `terraform` CLI.
- **Env vars**: standard Google provider authentication (e.g. `gcloud auth application-default login`).
- **GCP APIs / IAM**: APIs and roles required by the composed modules under `terraform/modules/`. The applying principal needs permission to create resources in `project_id` and (for Shared VPC) permission to create PSC resources against the host project's network.
- **Prerequisite**: VPC network referenced by `network_self_link` must already exist.

## Related Folders

- Parent: [`terraform/environments`](../) — environment root modules.
- Sibling: [`terraform/environments/dev`](../dev/) — development root module (creates its own VPC).
- Children: [`terraform/modules`](../../modules/) — reusable modules consumed via `source = "../../modules/<name>"`.

## Conventions & Gotchas

- `network_self_link` is **required** — there is no default. Deploys will fail without it.
- `host_project_id` defaults to empty; `local.effective_host_project_id` in `variables.tf` resolves this to `var.project_id` for single-project deployments, and is passed into the `networking`, `cloud_dns`, and `pattern_b` modules. Those modules treat "empty or equal to `project_id`" as single-project mode (no cross-project bindings created) and any other value as Shared VPC mode.
- The VPC-SC, KMS, Secure Web Proxy, and Pattern C modules are intentionally commented out in `main.tf`. Enable them after their respective prerequisites are met (Access Context Manager policy, container images, non-prod SWP validation, etc.).
- `gemini_app_id` is declared but not consumed by any module — reserved for future agent registration wiring.
- In Shared VPC mode, the `networking` and `cloud-dns` modules enable the Compute and DNS APIs on the **host project** (not the service project). The applying principal must have `roles/serviceusage.serviceUsageAdmin` on the host project, or those APIs must already be enabled.
