---
path: terraform/modules/model-armor
purpose: Terraform module that provisions a regional Model Armor template with RAI, jailbreak, malicious URI, and SDP filters for agent guardrails.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/model-armor
    example: "module \"model_armor\" { source = \"../../modules/model-armor\" }"
depends_on:
  - hashicorp/google
  - modelarmor.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Model Armor Module

## Purpose

This module provisions a Google Cloud Model Armor template and declarative project-level floor settings (`google_model_armor_floorsetting`) to sanitize prompts and model responses across Vertex AI (`AI_PLATFORM`) and Google MCP Servers (`GOOGLE_MCP_SERVER`). It enables `modelarmor.googleapis.com` and configures Responsible AI filters, prompt-injection / jailbreak detection, malicious URI detection, basic Sensitive Data Protection, multi-language detection, and Cloud Logging audit trails.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Declares `required_providers`, the `project_id` / `region` / `template_id` variables, the `google_project_service.modelarmor` API enablement, the `google_model_armor_template.guardrails` resource with its `filter_config`, and the `template_id` and `template_name` outputs. |

## Usage

Consume the module from a Terraform root by setting `source` to the module path and passing at minimum a `project_id`. The `region` and `template_id` variables have defaults (`us-central1` and `agent-guardrails`) and can be overridden.

```hcl
module "model_armor" {
  source     = "../../modules/model-armor"
  project_id = var.project_id
  region     = var.region
}

# Outputs available downstream:
#   module.model_armor.template_id    -> string ID of the template
#   module.model_armor.template_name  -> fully qualified resource name
```

The template defines:

- **RAI filters**: `HATE_SPEECH`, `HARASSMENT`, `DANGEROUS` at `MEDIUM_AND_ABOVE`; `SEXUALLY_EXPLICIT` at `HIGH`.
- **Prompt injection / jailbreak**: enforcement `ENABLED`, confidence `LOW_AND_ABOVE`.
- **Malicious URI detection**: enforcement `ENABLED`.
- **SDP basic config**: enforcement `ENABLED`.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider `~> 7.0`.
- **Tools**: `terraform` CLI.
- **GCP APIs / IAM**: `modelarmor.googleapis.com` (enabled by the module). `region` defaults to `us-central1` so all filters (including Malicious URI) are supported alongside Agent Runtime and Agent Gateway. If overriding to a region without Malicious URI support (such as `australia-southeast2`), set `enable_malicious_uri_filter = false`. Enabling project-level floor settings (`enable_floor_setting = true`, opt-in) requires `roles/modelarmor.floorSettingsAdmin` on the deploying principal.

## Related Folders

- Parent: [`terraform/modules`](../)
- Consumers:
  - [`terraform/environments/dev`](../../environments/dev/) — instantiates `module "model_armor"` from `main.tf`.
  - [`terraform/environments/staging`](../../environments/staging/) — instantiates the same module for the staging environment.
