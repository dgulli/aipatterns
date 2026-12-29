---
path: terraform/environments
purpose: Per-environment Terraform root configurations that compose the shared modules into deployable dev and staging stacks on GCP.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/environments/dev
    example: 'cd terraform/environments/dev && terraform init && terraform plan -var-file=terraform.tfvars'
depends_on:
  - google
  - google-beta
related:
  - terraform
  - terraform/environments/dev
  - terraform/environments/staging
  - terraform/modules
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Terraform Environments

## Purpose

This folder holds the per-environment Terraform root configurations for the AIPatterns platform. Each subfolder is a standalone root module that composes the reusable building blocks under `terraform/modules` into a deployable stack for a specific GCP environment. Environments share the same module library but differ in their variable inputs and in which optional modules they enable.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `dev/` | terraform root | Non-production root defaulting to `us-central1`. Wires `iam`, `artifact-registry`, `networking`, `cloud-dns`, `observability`, `model-armor`, and `pattern-b-agent-engine`, with optional `vpc-sc`, `kms`, and `pattern-c-external` blocks commented out. |
| `staging/` | terraform root | Staging root defaulting to `us-central1` with the same foundational module set as `dev/` plus Shared VPC (`host_project_id`) support. |
| `sandbox/` | terraform root | Lightweight single-project root defaulting to `us-central1` without VPC-SC/KMS/Shared VPC, with optional GA Agent Gateway (`enable_agent_gateway`). |

## Usage

Each subfolder is initialized and planned independently. Copy the example tfvars file, edit it for the target project, then run the standard Terraform workflow.

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars with project_id, region, network_self_link, psc_subnet_cidr
terraform init
terraform plan
```

Replace `dev` with `staging` to operate on the staging root. Both roots reference modules via relative paths (`../../modules/<name>`), so they must be invoked from inside their own subfolder.

## Dependencies & Environment

- **External libraries**: Terraform providers `hashicorp/google ~> 7.0` and `hashicorp/google-beta ~> 7.0`
- **Tools**: `terraform >= 1.5`
- **Env vars**: `GOOGLE_APPLICATION_CREDENTIALS` (or an active `gcloud auth application-default login`) for provider authentication
- **GCP APIs / IAM**: APIs enabled by the composed modules (Artifact Registry, Compute, DNS, Vertex AI, Model Armor, Cloud Logging/Monitoring); the executing principal needs project-level rights to create the resources declared by each composed module

## Related Folders

- Parent: [`terraform`](../README.md)
- Children:
  - [`terraform/environments/dev`](./dev/) — non-production root.
  - [`terraform/environments/staging`](./staging/) — staging root.
- Sibling: [`terraform/modules`](../modules/) — reusable module library consumed by both environment roots.
