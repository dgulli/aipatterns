---
path: terraform/modules/cloud-dns
purpose: Terraform module that provisions a private Cloud DNS managed zone for Agent Engine internal service discovery on a VPC.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/cloud-dns
    example: "module \"cloud_dns\" { source = \"../../modules/cloud-dns\" }"
depends_on:
  - hashicorp/google
  - dns.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Cloud DNS Module

## Purpose

This module creates a private `google_dns_managed_zone` attached to a caller-supplied VPC, giving Agent Engine workloads a private DNS namespace for internal service discovery. It is the DNS building block consumed by the `dev` and `staging` Terraform roots in this repository.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Declares the `project_id`, `network_self_link`, `dns_zone_name`, and `dns_domain` variables, the `google_dns_managed_zone.agent_internal` private zone resource, and the `dns_zone_name` / `dns_domain` outputs. |
| `.terraform.lock.hcl` | lockfile | Pins `registry.terraform.io/hashicorp/google` to version `7.25.0`. |

## Usage

Call the module from a Terraform root and pass an existing VPC self link. The default zone name is `agent-engine-internal` and the default DNS domain is `agents.internal.`; override either variable to customise.

```hcl
module "cloud_dns" {
  source            = "../../modules/cloud-dns"
  project_id        = var.project_id
  network_self_link = var.network_self_link

  # Optional overrides
  # dns_zone_name = "agent-engine-internal"
  # dns_domain    = "agents.internal."
}

output "agent_dns_zone" {
  value = module.cloud_dns.dns_zone_name
}
```

The module exposes two outputs, `dns_zone_name` and `dns_domain`, for downstream wiring.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider (pinned to `7.25.0` in `.terraform.lock.hcl`).
- **Tools**: `terraform`.
- **GCP APIs / IAM**: `dns.googleapis.com` must be enabled on `var.project_id`; the executing principal needs permission to create managed zones (for example `roles/dns.admin`).

## Related Folders

- Parent: [`terraform/modules`](../) — reusable Terraform module library.
- Consumers:
  - [`terraform/environments/dev`](../../environments/dev/) — wires this module via `module "cloud_dns"` in `main.tf`.
  - [`terraform/environments/staging`](../../environments/staging/) — wires this module via `module "cloud_dns"` in `main.tf`.
