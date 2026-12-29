---
path: terraform/environments/dev
purpose: "Dev environment root Terraform configuration: composes the shared modules into a single dev deployment."
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/environments/dev
    example: "terraform -chdir=terraform/environments/dev plan"
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - terraform/environments
  - terraform/environments/staging
  - terraform/modules
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Dev Environment (Terraform Root)

## Purpose

This folder is the **root Terraform module** for the non-production (dev) deployment of the AIPatterns GCP foundation. It composes the reusable building blocks under `../../modules/` into a single applyable configuration that targets a dev project in `us-central1`. Use it to stand up the foundational platform (IAM, Artifact Registry, networking, Cloud DNS, observability, Model Armor) and the Pattern B Agent Engine wiring for development and integration testing.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform root | Declares `terraform` block, `google` / `google-beta` providers, and instantiates the `iam`, `artifact_registry`, `networking`, `cloud_dns`, `observability`, `model_armor`, and `pattern_b` modules from `../../modules/`. Optional `vpc_sc`, `kms`, and `pattern_c_sharepoint` blocks are commented out for opt-in. |
| `variables.tf` | variables | Inputs: `project_id`, `region` (default `us-central1`), `model_armor_region` (default `us-central1`), `network_self_link`, `psc_subnet_cidr` (default `10.0.1.0/28`), `gemini_app_id`. |
| `outputs.tf` | outputs | Exports `agent_engine_sa_email`, `mcp_server_sa_email`, `ci_pipeline_sa_email`, `artifact_registry_url`, `network_attachment_id`, and `dns_zone_name`. |
| `terraform.tfvars.example` | example tfvars | Sample values for a dev project (`my-gcp-project`, `us-central1`, default VPC). Copy to `terraform.tfvars` before applying. |
| `.terraform.lock.hcl` | lock file | Pinned provider versions resolved by `terraform init`. |

## Usage

Copy the example tfvars, initialize the backend and providers, then plan and apply.

```bash
cd terraform/environments/dev
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars: set project_id and network_self_link for your environment.

terraform init
terraform plan  -var-file=terraform.tfvars
terraform apply -var-file=terraform.tfvars
```

After a successful apply, retrieve a service account or the Artifact Registry URL with:

```bash
terraform output agent_engine_sa_email
terraform output artifact_registry_url
```

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`), `hashicorp/google-beta` (`~> 7.0`); `terraform` `>= 1.5`.
- **Tools**: `terraform` CLI, `gcloud` (for authentication).
- **Env vars**: `GOOGLE_APPLICATION_CREDENTIALS` or `GOOGLE_CREDENTIALS` for the Google providers; alternatively `gcloud auth application-default login`.
- **GCP APIs / IAM**: The composed modules require the standard foundation APIs (Compute, IAM, Artifact Registry, DNS, Logging, Monitoring, Vertex AI / Agent Engine, Model Armor). The runner needs sufficient project-level rights to create service accounts, networking resources, and Vertex AI Agent Engine resources in the target project.
- **Pre-existing inputs**: A Shared VPC network self link must be supplied via `network_self_link`; the example uses the project's `default` network.

## Related Folders

- Parent: [`terraform/environments`](../) — collection of root modules per environment.
- Sibling: [`terraform/environments/staging`](../staging/) — staging root that composes the same module library.
- Module library: [`terraform/modules`](../../modules/) — reusable modules consumed by this root (`iam`, `artifact-registry`, `networking`, `cloud-dns`, `observability`, `model-armor`, `pattern-b-agent-engine`, and the opt-in `vpc-sc`, `kms`, `pattern-c-external`).

## Conventions & Gotchas

- No remote backend is configured in `main.tf`; Terraform state defaults to local. Configure a `backend "gcs"` block before using this root for shared or long-lived environments.
- The `vpc_sc`, `kms`, and `pattern_c_sharepoint` modules are intentionally commented out. Enable them only after their prerequisites exist (an Access Context Manager policy, the decision to use CMEK, or a pushed MCP container image in Artifact Registry).
- `gemini_app_id` is declared as a variable but is not yet wired into any module call; setting it has no effect today.
