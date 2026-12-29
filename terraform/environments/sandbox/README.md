---
path: terraform/environments/sandbox
purpose: Lightweight single-project Terraform root environment for prototyping Agent Identity and Agent Gateway (GA) without VPC-SC or Shared VPC overhead.
languages: [terraform]
entry_points:
  - kind: terraform_root
    name: terraform/environments/sandbox
    example: "terraform -chdir=terraform/environments/sandbox plan"
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
related:
  - terraform/environments
  - terraform/modules/agent-gateway
  - terraform/modules/model-armor
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Sandbox Environment

## Purpose

A simplified single-project Terraform environment for lightweight demos, prototyping, and Agent Identity + Agent Gateway validation. It deliberately omits Shared VPC, KMS, Secure Web Proxy, Cloud DNS, and VPC-SC to keep iteration fast, while wiring `terraform/modules/agent-gateway` (GA) behind `var.enable_agent_gateway`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Composes `iam`, `artifact-registry`, `networking`, `observability`, `model-armor`, `pattern-b-agent-engine`, and conditional `agent-gateway` (`count = var.enable_agent_gateway ? 1 : 0`), plus prerequisite Agent Gateway IAM bindings. |
| `variables.tf` | terraform | Declares `project_id`, `region` (`us-central1`), `model_armor_region` (`us-central1`), `network_name`, `enable_agent_gateway`, `agent_gateway_registries`, and `agent_gateway_network_attachment_self_link`. |
| `versions.tf` | terraform | Pins Terraform `>= 1.5` and `hashicorp/google` + `hashicorp/google-beta` `~> 7.0`. |
| `terraform.tfvars.example` | terraform | Example variable values for quick sandbox setup. |

## Usage

```bash
cp terraform/environments/sandbox/terraform.tfvars.example \
   terraform/environments/sandbox/terraform.tfvars
# Edit terraform.tfvars with your project_id
terraform -chdir=terraform/environments/sandbox init -backend=false
terraform -chdir=terraform/environments/sandbox validate
```

To enable Agent Gateway (GA) declaratively in `var.model_armor_region` (`us-central1`), set `enable_agent_gateway = true` in `terraform.tfvars` (mutually exclusive with `scripts/agent-gateway/deploy.sh`). For VPC-SC deployments, note that Agent Gateway requires an `ACCEPT_AUTOMATIC` network attachment and a connectivity template with `vpcEgress: ALL_TRAFFIC`.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`), `hashicorp/google-beta` (`~> 7.0`).
- **Tools**: `terraform` (`>= 1.5`), `gcloud`.
- **GCP APIs / IAM**: Enables `compute`, `networkservices`, `networksecurity`, `iap`, `aiplatform`, `modelarmor`, `artifactregistry`, `logging`, `monitoring`, `telemetry`, and `agentregistry`.

## Related Folders

- Parent: [`terraform/environments`](../) — environment roots.
- Modules: [`terraform/modules/agent-gateway`](../../modules/agent-gateway/), [`terraform/modules/model-armor`](../../modules/model-armor/).
- Siblings: [`terraform/environments/dev`](../dev/), [`terraform/environments/staging`](../staging/) — regulated FSI environments adding VPC-SC, KMS, Cloud DNS, Secure Web Proxy, and Shared VPC.
