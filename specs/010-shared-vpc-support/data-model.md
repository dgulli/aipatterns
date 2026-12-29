# Phase 1 Data Model: Full Shared VPC Support

**Feature**: 010-shared-vpc-support
**Date**: 2026-04-22

This feature adds no persistent or runtime data entities — it changes *where* existing GCP resources are placed and *which* IAM bindings exist. The "data model" here is the Terraform module interface: variables, locals, resource addresses, and the placement rules that link them.

## Module Interface Changes (summary table)

| Module | New Input | Default | Purpose | Affects Resources |
|--------|-----------|---------|---------|-------------------|
| `networking` | `host_project_id` (string) | `""` | Project that owns the VPC and PSC subnet in Shared VPC | `google_compute_subnetwork.psc_agent_engine`, `google_compute_firewall.allow_psc_agent_engine`, `google_project_service.compute` |
| `cloud-dns` | `host_project_id` (string) | `""` | Project that owns the private DNS zone in Shared VPC | `google_dns_managed_zone.agent_internal`, `google_project_service.dns` |
| `pattern-b-agent-engine` | `host_project_id` (string) | `""` | Host project for cross-project Vertex AI SA grants | NEW `google_project_iam_member.vertex_ai_service_agent_network_host`, NEW `google_project_iam_member.vertex_ai_service_agent_dns_peer_host` |

No new outputs. No existing inputs change type, name, or default. No existing resources are removed or renamed — only their `project` attribute changes (conditionally).

## Shared Placement Predicate

All three modules compute the same predicate for "is Shared VPC mode active?":

```hcl
locals {
  # Shared VPC is active when host_project_id is set AND not equal to project_id.
  # An empty string, or a value equal to project_id, means single-project mode.
  is_shared_vpc = var.host_project_id != "" && var.host_project_id != var.project_id
}
```

From that, each module derives its target project for host-project-scoped resources:

```hcl
locals {
  # networking module
  subnet_project = local.is_shared_vpc ? var.host_project_id : var.project_id
  # cloud-dns module
  zone_project = local.is_shared_vpc ? var.host_project_id : var.project_id
}
```

`pattern-b-agent-engine` does not need a derived local — its cross-project IAM resources use `count = local.is_shared_vpc ? 1 : 0` and set `project = var.host_project_id` directly.

## Resource-by-Resource Placement Matrix

| Address | `project` (single-project) | `project` (Shared VPC) | Notes |
|---------|----------------------------|------------------------|-------|
| `module.networking.google_project_service.compute` | `var.project_id` | `var.host_project_id` | Enable Compute API where the subnet is created |
| `module.networking.google_compute_subnetwork.psc_agent_engine` | `var.project_id` | `var.host_project_id` | PSC subnet moves to host |
| `module.networking.google_compute_firewall.allow_psc_agent_engine` | `var.project_id` | `var.host_project_id` | Firewall must live with VPC |
| `module.networking.google_compute_network_attachment.agent_engine` | `var.project_id` | `var.project_id` | **Unchanged** — network attachment always in service project |
| `module.cloud_dns.google_project_service.dns` | `var.project_id` | `var.host_project_id` | Enable DNS API where the zone is created |
| `module.cloud_dns.google_dns_managed_zone.agent_internal` | `var.project_id` | `var.host_project_id` | DNS zone moves to host |
| `module.pattern_b.google_project_service.{aiplatform,discoveryengine,storage,networksecurity,certificatemanager}` | `var.project_id` | `var.project_id` | **Unchanged** — service-project APIs |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network` | `var.project_id` | `var.project_id` | **Unchanged** — service-project binding remains |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network_attachment` | `var.project_id` | `var.project_id` | **Unchanged** |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_dns_peer` | `var.project_id` | `var.project_id` | **Unchanged** |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_modelarmor` | `var.project_id` | `var.project_id` | **Unchanged** |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network_host[0]` | *not created* | `var.host_project_id` | **NEW**; `count = local.is_shared_vpc ? 1 : 0` |
| `module.pattern_b.google_project_iam_member.vertex_ai_service_agent_dns_peer_host[0]` | *not created* | `var.host_project_id` | **NEW**; `count = local.is_shared_vpc ? 1 : 0` |

## Data Source Reference

The Vertex AI Service Agent email is derived from the *service project*'s number, regardless of Shared VPC mode — the agent is a service-project entity that needs grants on both projects.

```hcl
data "google_project" "current" {
  project_id = var.project_id  # service project, unchanged
}

locals {
  vertex_ai_sa = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
}
```

No new data sources needed. Do NOT add a `data "google_project" "host"` — we only need the host project's ID string, not its number, for the IAM bindings.

## State Transitions

The only state transition in scope is **upgrade in place, same topology**. Changing `host_project_id` after an initial apply is *not* supported in-module (see research.md R6). The test suite and staging README must make this explicit.

| From | To | Supported? | Why |
|------|----|------------|-----|
| Old module version (no `host_project_id`) | New module version, `host_project_id = ""` | ✅ Yes — no-op plan | Default is `""`; same target project |
| Old module version (no `host_project_id`) | New module version, `host_project_id == project_id` | ✅ Yes — no-op plan | Predicate short-circuits to single-project |
| New module version, `host_project_id = ""` | New module version, `host_project_id = "host-proj"` | ❌ Not supported in-place | Would destroy + recreate subnet, firewall, DNS zone; deletes in-use network attachment |
| New module version, `host_project_id = "host-proj"` | New module version, `host_project_id = ""` | ❌ Not supported in-place | Same reason in reverse |
| Fresh apply, `host_project_id = "host-proj"` | — | ✅ Yes — creates everything in correct projects | Greenfield Shared VPC |

## Validation Rules

Applied by the modules themselves via `validation` blocks on the new variable:

```hcl
variable "host_project_id" {
  description = "VPC host project ID. Leave empty (default) for single-project deployments. Set to the host project ID for Shared VPC; the PSC subnet and DNS zone will be created in the host project, and cross-project IAM grants are added on top of the service-project bindings."
  type        = string
  default     = ""

  validation {
    condition     = var.host_project_id == "" || can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.host_project_id))
    error_message = "host_project_id must be either empty or a valid GCP project ID (6-30 chars, lowercase letters/digits/hyphens, start with letter, end with letter or digit)."
  }
}
```

No runtime cross-module validation is required — the predicate is pure string comparison and each module applies it independently.
