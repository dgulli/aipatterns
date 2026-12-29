---
path: terraform
purpose: Infrastructure-as-code for the AIPatterns reference deployment - modules plus per-environment root configurations.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/pattern-b-agent-engine
    example: "module \"pattern_b_agent_engine\" { source = \"../../modules/pattern-b-agent-engine\" }"
  - kind: terraform_module
    name: terraform/modules/networking
    example: "module \"networking\" { source = \"../../modules/networking\" }"
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - ../
  - terraform/environments
  - terraform/modules
  - src
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Terraform Infrastructure

## Purpose

This folder is the Terraform root for the AIPatterns reference stack on Google Cloud. It provisions the foundational platform that hosts the ADK agents in `../src/`: a VPC-SC perimeter, Private Service Connect networking for Vertex AI Agent Engine (Pattern B), an external MCP surface on Cloud Run (Pattern C), KMS, IAM, Artifact Registry, Cloud DNS, observability, and Model Armor. Reusable building blocks live under `modules/`; each deployable target (dev, staging) lives under `environments/` and composes those modules with environment-specific variables.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `environments/` | folder | Per-environment root configurations (`dev/`, `staging/`) that compose the modules and own the provider, backend, and `terraform.tfvars`. |
| `modules/` | folder | Reusable Terraform modules: `iam`, `networking`, `kms`, `cloud-dns`, `artifact-registry`, `observability`, `model-armor`, `vpc-sc`, `pattern-b-agent-engine`, `pattern-c-external`. |
| `backend.tf.example` | example file | Template for a `gcs` remote-state backend. Copy into `environments/<env>/backend.tf` and set the bucket/prefix before `terraform init`. |

## Usage

Each environment is an independent Terraform root. Initialize and plan from inside the environment folder:

```bash
cd terraform/environments/dev
cp ../../backend.tf.example backend.tf   # first time only
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform plan
```

Apply once the plan looks correct:

```bash
terraform apply
```

The environment roots pin `terraform >= 1.5` and the `hashicorp/google` and `hashicorp/google-beta` providers at `~> 7.0`, and target `us-central1` by default.

## Dependencies & Environment

- **External libraries**: Terraform providers `hashicorp/google` (~> 7.0) and `hashicorp/google-beta` (~> 7.0).
- **Tools**: `terraform >= 1.5`, `gcloud` CLI for authentication, a GCS bucket for remote state.
- **Env vars**: `GOOGLE_APPLICATION_CREDENTIALS` or an active `gcloud auth application-default login` session; `TF_VAR_project_id` / `TF_VAR_region` may be used in place of `terraform.tfvars`.
- **GCP APIs**: Vertex AI (`aiplatform.googleapis.com`), Compute Engine, Service Networking, Cloud DNS, Cloud KMS, Artifact Registry, Cloud Run, IAM, Cloud Logging / Monitoring, Access Context Manager (for VPC-SC), and Model Armor.
- **IAM**: The principal running Terraform needs broad project-level rights - `roles/owner` on a sandbox project, or a narrower combination of `roles/resourcemanager.projectIamAdmin`, `roles/compute.networkAdmin`, `roles/aiplatform.admin`, `roles/dns.admin`, `roles/cloudkms.admin`, `roles/artifactregistry.admin`, and `roles/run.admin` plus access-policy rights for the VPC-SC module.

## Related Folders

- Parent: [`../`](../README.md) - repository root and scope overview.
- Children:
  - [`./environments/`](./environments/) - dev and staging root configurations.
  - [`./modules/`](./modules/) - reusable platform modules consumed by the environments.
- Sibling: [`../src/`](../src/) - ADK agents and connectors that this infrastructure hosts.

## Conventions & Gotchas

- Remote state lives in GCS. `backend.tf` is intentionally not committed; copy `backend.tf.example` into the target environment and set the bucket/prefix before `terraform init`. GCS state locking is automatic - do not run concurrent applies against the same prefix.
- Environments are isolated roots, not workspaces. Run `init`/`plan`/`apply` from inside `environments/dev` or `environments/staging`; never from this folder.
- The `vpc-sc` module mutates an organization-level access policy. Apply it with a principal that holds access-policy rights and coordinate with anyone else editing the same policy.
