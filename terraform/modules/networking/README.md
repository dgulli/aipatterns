---
path: terraform/modules/networking
purpose: Terraform module that provisions the PSC subnet and network attachment for the Vertex AI Agent Engine private interface.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/networking
    example: 'module "networking" { source = "../../modules/networking" }'
depends_on:
  - hashicorp/google
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Networking Module

## Purpose

This module creates the Private Service Connect (PSC) subnet and the regional network attachment that Vertex AI Agent Engine uses to reach a customer VPC. It is the single place where the PSC-purposed subnet (`psc-agent-engine-subnet`) and the matching `google_compute_network_attachment` (`agent-engine-network-attachment`) are defined, so environment roots can wire Agent Engine into a Shared VPC by passing in a `network_self_link` and a CIDR.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform module | Declares the `project_id`, `region`, `network_self_link`, and `subnet_ip_cidr_range` variables; the `google_compute_subnetwork.psc_agent_engine` and `google_compute_network_attachment.agent_engine` resources; and the `network_attachment_id`, `network_attachment_self_link`, and `psc_subnet_self_link` outputs. |

## Usage

Consume the module from an environment root under `terraform/environments/<env>/` with a relative `source` path. Pass the host VPC self link and a `/28` (or larger) CIDR for the PSC subnet, then feed `network_attachment_self_link` into the Agent Engine module.

```hcl
module "networking" {
  source               = "../../modules/networking"
  project_id           = var.project_id
  region               = var.region
  network_self_link    = var.network_self_link
  subnet_ip_cidr_range = var.psc_subnet_cidr
}

module "pattern_b" {
  source                       = "../../modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
}
```

The subnet is created with `purpose = "PRIVATE"` (required by `google_compute_network_attachment` for the PSC interface on the consumer side — `PRIVATE_SERVICE_CONNECT` is only for PSC *producer* endpoints) and VPC flow logs enabled (`INTERVAL_5_SEC`, 50% sampling). The network attachment uses `connection_preference = "ACCEPT_MANUAL"`, so the Agent Engine service project must be explicitly approved by the host project owner.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider (pinned to `7.25.0` in `.terraform.lock.hcl`).
- **Tools**: `terraform` (>= the version used by the environment roots).
- **GCP APIs / IAM**: `compute.googleapis.com`, `servicenetworking.googleapis.com`. The executing principal needs `roles/compute.networkAdmin` on the project that hosts the subnet (service project in single-project mode, host project in Shared VPC mode) to create the subnet and network attachment, **plus `roles/compute.securityAdmin`** on the same project for the `google_compute_firewall.allow_psc_agent_engine` rule — `networkAdmin` grants only read-only on firewalls per [Google's Compute IAM docs](https://cloud.google.com/compute/docs/access/iam#compute.networkAdmin).

## Related Folders

- Parent: [`terraform/modules`](../README.md) — reusable Terraform module library.
- Consumers:
  - [`terraform/environments/dev`](../../environments/dev/) — instantiates `module "networking"` and feeds its output into `module "pattern_b"`.
  - [`terraform/environments/staging`](../../environments/staging/) — same wiring for the staging environment.
