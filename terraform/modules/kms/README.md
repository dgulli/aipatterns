---
path: terraform/modules/kms
purpose: Terraform module that provisions a Cloud KMS keyring and a rotating CMEK crypto key for AI Platform agent data encryption.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/kms
    example: "module \"kms\" { source = \"../../modules/kms\" }"
depends_on:
  - hashicorp/google
  - cloudkms.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# KMS Module

## Purpose

This Terraform module creates a Google Cloud KMS keyring and a customer-managed encryption key (CMEK) used to encrypt AI Platform agent data. The crypto key rotates every 90 days and is protected against accidental destruction via a `prevent_destroy` lifecycle rule.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Declares variables, the `google_kms_key_ring`, the `google_kms_crypto_key`, and the keyring/key outputs. |

## Usage

Reference the module from an environment root and pass the GCP project ID. The keyring name, key name, and region all have defaults suitable for the reference deployment.

```hcl
module "kms" {
  source     = "../../modules/kms"
  project_id = var.project_id
  region     = var.region
}

# Consume the CMEK in downstream resources
# resource "google_storage_bucket" "agent_data" {
#   encryption {
#     default_kms_key_name = module.kms.key_id
#   }
# }
```

Inputs:

- `project_id` (string, required) — GCP project that owns the keyring.
- `region` (string, default `us-central1`) — KMS keyring location.
- `keyring_name` (string, default `ai-platform-keyring`) — Keyring name.
- `key_name` (string, default `agent-data-key`) — Crypto key name.

Outputs:

- `keyring_id` — Fully qualified keyring resource ID.
- `key_id` — Fully qualified crypto key resource ID (use as `default_kms_key_name`).
- `key_name` — Short crypto key name.

## Dependencies & Environment

- **External libraries**: `hashicorp/google` Terraform provider (provides `google_kms_key_ring` and `google_kms_crypto_key`).
- **Tools**: `terraform`.
- **GCP APIs / IAM**: Cloud KMS API (`cloudkms.googleapis.com`) must be enabled on `project_id`. The Terraform principal needs permission to manage keyrings and crypto keys (for example `roles/cloudkms.admin`).

## Related Folders

- Parent: [`terraform/modules`](../)
- Consumers: [`terraform/environments/dev`](../../environments/dev/) — references this module via `source = "../../modules/kms"`.

## Conventions & Gotchas

- The `google_kms_crypto_key.agent_data` resource sets `lifecycle { prevent_destroy = true }`. Destroying the key requires removing that block first; otherwise `terraform destroy` fails by design.
- Keyrings and crypto keys cannot be deleted from Cloud KMS — only their versions can be destroyed. Renaming `keyring_name` or `key_name` creates new resources and orphans the old ones.
- Rotation period is hard-coded to `7776000s` (90 days); change `main.tf` if a different cadence is required.
