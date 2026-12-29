---
path: terraform/modules/vpc-sc
purpose: Terraform module that creates a VPC Service Controls perimeter around Vertex AI, Cloud Run, GCS, and Discovery Engine in a project.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/vpc-sc
    example: "module \"vpc_sc\" { source = \"../../modules/vpc-sc\" }"
depends_on:
  - hashicorp/google
  - accesscontextmanager.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# VPC Service Controls Module

## Purpose

This module provisions a Google Cloud VPC Service Controls (VPC-SC) service perimeter around the AI Platform project. The perimeter blocks data exfiltration from the restricted services by limiting which networks and identities can call those APIs from inside the project. It is a single-resource module focused on enrolling one project into one regular perimeter under an existing organization-level access policy.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform config | Declares the `project_id`, `project_number`, `access_policy_id`, `perimeter_name`, and `restricted_services` variables, the `google_access_context_manager_service_perimeter.ai_platform` resource, and the `perimeter_name` output. |
| `.terraform.lock.hcl` | provider lock | Pins `hashicorp/google` to version `7.26.0`. |

## Usage

Call the module from an environment root, supplying the target project and an existing Access Context Manager policy ID. The default `restricted_services` list covers `aiplatform.googleapis.com`, `run.googleapis.com`, `storage.googleapis.com`, and `discoveryengine.googleapis.com`; override it to add or remove services.

```hcl
module "vpc_sc" {
  source           = "../../modules/vpc-sc"
  project_id       = var.project_id
  project_number   = var.project_number
  access_policy_id = var.access_policy_id

  # Optional overrides
  perimeter_name      = "ai_platform_perimeter"
  restricted_services = [
    "aiplatform.googleapis.com",
    "run.googleapis.com",
    "storage.googleapis.com",
    "discoveryengine.googleapis.com",
  ]
}
```

The module exposes a single output, `perimeter_name`, which returns the fully-qualified perimeter resource name (`accessPolicies/<policy>/servicePerimeters/<name>`).

A commented-out reference invocation lives in [`terraform/environments/dev/main.tf`](../../environments/dev/main.tf); uncomment it once an organization access policy is available.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` Terraform provider (locked to `7.26.0`).
- **Tools**: `terraform` CLI.
- **GCP APIs / IAM**: `accesscontextmanager.googleapis.com` must be enabled at the organization. The principal running Terraform needs organization-level Access Context Manager permissions (for example `roles/accesscontextmanager.policyAdmin`) on the parent access policy. The target `project_id` / `project_number` must already exist and be inside the organization that owns `access_policy_id`.

## Related Folders

- Parent: [`terraform/modules`](../) - shared Terraform module catalog.
- Consumers: [`terraform/environments/dev`](../../environments/dev/) - dev environment root that contains the (currently commented) `module "vpc_sc"` call.

## Conventions & Gotchas

- **Access policy is a prerequisite, not a side-effect.** This module does not create the Access Context Manager policy; it only attaches a perimeter to an existing `access_policy_id`. An organization can have at most one scoped or one organization-wide access policy at a time.
- **Propagation delay.** Changes to a service perimeter typically take several minutes (often 5-30) to propagate across Google's edge. Expect intermittent `PERMISSION_DENIED` / `Request is prohibited by organization's policy` errors immediately after `terraform apply` until propagation completes.
- **Restricted services break out-of-perimeter callers.** Adding a service to `restricted_services` immediately blocks all calls to that API from outside the perimeter, including local developer machines and CI runners. Add ingress/egress rules or access levels (not modeled in this module) before enabling, or you will lock yourself out.
- **Dry-run first in shared orgs.** This module configures only the enforced `status` block, not a `spec` block, so it has no dry-run mode. In shared organizations consider building a dry-run perimeter manually before promoting the configuration here.
- **Resource is non-namespaced by project.** The perimeter `name` is derived from `var.perimeter_name` and the access policy, not the project; reusing the same `perimeter_name` across environments under the same access policy will collide.
