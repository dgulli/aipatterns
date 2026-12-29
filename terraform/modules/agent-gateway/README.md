---
path: terraform/modules/agent-gateway
purpose: Terraform module that provisions GA Gemini Enterprise Agent Platform Agent Gateways (ingress and egress) with IAP SPIFFE authorization, optional Model Armor content inspection, and optional private VPC connectivity for VPC-SC environments.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/agent-gateway
    example: "module \"agent_gateway\" { source = \"../../modules/agent-gateway\" }"
depends_on:
  - hashicorp/google
  - networkservices.googleapis.com
  - networksecurity.googleapis.com
  - iap.googleapis.com
related:
  - terraform/modules
  - terraform/modules/model-armor
  - terraform/environments/sandbox
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Agent Gateway Module

## Purpose

This module declaratively provisions Google Cloud **Agent Gateway** (GA since June 2026) and its authorization policies using the `hashicorp/google` (`~> 7.0`) provider. It replaces the earlier Private Preview `gcloud alpha` YAML workflow with first-class Terraform resources:

- **Ingress gateway (`CLIENT_TO_AGENT`)**: governs client traffic entering deployed agents.
- **Egress gateway (`AGENT_TO_ANYWHERE`)**: governs agent calls to external MCP servers, APIs, and models, with optional `network_config` (PSC network attachment + Cloud DNS peering). Note: Agent Gateway requires an `ACCEPT_AUTOMATIC` network attachment (do not reuse Agent Engine's `ACCEPT_MANUAL` attachment), and full VPC-SC enforcement additionally requires configuring an agent connectivity template with `vpcEgress: ALL_TRAFFIC`.
- **IAP request authorization**: validates SPIFFE Agent Identities (supports `iap_dry_run = true` for audit-first rollout).
- **Model Armor content authorization**: optionally attaches a regional Model Armor template (`model_armor_settings` JSON list of request/response template IDs) in the same region (`us-central1` by default).

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Enables `networkservices`, `networksecurity`, and `iap` APIs; provisions `google_network_services_agent_gateway` (ingress and egress), `google_network_services_authz_extension`, and `google_network_security_authz_policy` resources; exports gateway and policy IDs. |

## Usage

```hcl
module "agent_gateway" {
  source                       = "../../modules/agent-gateway"
  project_id                   = var.project_id
  region                       = var.region
  name_prefix                  = "sandbox"
  network_attachment_self_link = module.networking.network_attachment_self_link
  model_armor_template_name    = module.model_armor.template_name
  iap_dry_run                  = true
}
```

For regulated VPC Service Controls environments (`dev`/`staging`), pass `network_attachment_self_link` and DNS peering parameters so egress traffic routes through your private VPC perimeter.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider `~> 7.0`.
- **Tools**: `terraform` CLI (`>= 1.5`).
- **GCP APIs / IAM**: Enables `networkservices.googleapis.com`, `networksecurity.googleapis.com`, `iap.googleapis.com`, and `aiplatform.googleapis.com`. When `enable_model_armor = true`, grants `roles/modelarmor.calloutUser`, `roles/modelarmor.user`, and `roles/serviceusage.serviceUsageConsumer` to `service-PROJECT_NUMBER@gcp-sa-dep.iam.gserviceaccount.com` (egress) and `roles/modelarmor.calloutUser` and `roles/modelarmor.user` to `service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com` (ingress).

## Related Folders

- Parent: [`terraform/modules`](../)
- Sibling: [`terraform/modules/model-armor`](../model-armor/) — provides the regional Model Armor template.
- Consumer: [`terraform/environments/sandbox`](../../environments/sandbox/) — instantiates `module "agent_gateway"` when `enable_agent_gateway = true`.
