---
path: terraform/modules/iam
purpose: Terraform module that provisions Agent Engine, MCP server, and CI pipeline service accounts with least-privilege project IAM bindings.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/iam
    example: "module \"iam\" { source = \"../../modules/iam\" }"
depends_on:
  - hashicorp/google
  - iam.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# IAM Module

## Purpose

This module creates the three workload service accounts used by the AIPatterns platform and grants each one the minimum project-level roles it needs. It is the single source of truth for service account identities consumed by Agent Engine deployments, the MCP server running on Cloud Run, and the CI pipeline that builds and deploys those workloads.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Declares the `project_id` input, three `google_service_account` resources (`agent_engine`, `mcp_server`, `ci_pipeline`), the `google_project_iam_member` bindings for each, and the three SA-email outputs. |

## Usage

Consume the module from an environment root, passing a GCP project ID. The module exposes the three resulting service-account emails as outputs that downstream modules (Agent Engine, Cloud Run, CI) reference.

```hcl
module "iam" {
  source     = "../../modules/iam"
  project_id = var.project_id
}

# Downstream consumers reference the outputs:
#   module.iam.agent_engine_sa_email
#   module.iam.mcp_server_sa_email
#   module.iam.ci_pipeline_sa_email
```

The module creates the following bindings on `var.project_id`:

- `agent-engine-sa` → `roles/aiplatform.user`, `roles/storage.objectViewer`
- `mcp-server-sa` → `roles/run.invoker`
- `ci-pipeline-sa` → `roles/aiplatform.user`, `roles/discoveryengine.admin`, `roles/modelarmor.user`, `roles/run.admin`

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider (declared in the consuming environment's `required_providers` block).
- **Tools**: `terraform` CLI.
- **GCP APIs / IAM**: `iam.googleapis.com` must be enabled on the target project. The principal running `terraform apply` needs permission to create service accounts and set project IAM policy (for example `roles/iam.serviceAccountAdmin` and `roles/resourcemanager.projectIamAdmin`).

## Related Folders

- Parent: [`terraform/modules`](../)
- Consumers:
  - [`terraform/environments/dev`](../../environments/dev/) — instantiates `module "iam"` and wires its outputs into the dev stack.
  - [`terraform/environments/staging`](../../environments/staging/) — same instantiation for the staging stack.
