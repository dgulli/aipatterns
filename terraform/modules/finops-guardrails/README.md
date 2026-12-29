---
path: terraform/modules/finops-guardrails
purpose: Terraform module implementing AI platform FinOps guardrails — standardized resource labels, conditional billing budgets, Vertex AI quota preferences, and 80% utilization alerts.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/finops-guardrails
    example: 'module "finops_guardrails" { source = "../../modules/finops-guardrails" }'
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
  - cloudquotas.googleapis.com
  - billing.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
  - src/finops
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# FinOps Guardrails Module

## Purpose

This module provisions FinOps guardrails for the AI platform:

- **Resource labeling**: Merges required cost-attribution labels (`team`, `environment`, `cost-center`, `business-unit`) with `managed-by = "terraform"` via `standard_labels`.
- **Billing budget alerts**: Conditionally creates a `google_billing_budget` when `billing_account_id` is provided (default thresholds 50%, 80%, 100%).
- **Quota preferences & adjuster**: Declares preferred Vertex AI Reasoning Engine quotas via `google_cloud_quotas_quota_preference` and enables project-level `google_cloud_quotas_quota_adjuster_settings`.
- **Cloud Monitoring alerts**: Creates per-quota utilization alerts at 80% threshold.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Enables `cloudquotas` and `billing` APIs; provisions `google_billing_budget`, `google_cloud_quotas_quota_preference`, `google_cloud_quotas_quota_adjuster_settings`, and `google_monitoring_alert_policy`. |
| `variables.tf` | terraform | Declares `project_id`, `region`, `labels` (validated lowercase), `billing_account_id`, `monthly_budget_amount`, `budget_alert_thresholds`, `quota_notification_email`, and `quota_preferences`. |
| `outputs.tf` | terraform | Exports `standard_labels` for downstream Cloud Run and Reasoning Engine labeling. |

## Usage

```hcl
module "finops_guardrails" {
  source     = "../../modules/finops-guardrails"
  project_id = var.project_id
  region     = var.region

  labels = {
    team          = "ai-platform"
    environment   = "dev"
    cost-center   = "cc-1001"
    business-unit = "engineering"
  }

  billing_account_id       = var.billing_account_id
  monthly_budget_amount    = 500
  quota_notification_email = "platform-team@example.com"
}
```

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`), `hashicorp/google-beta` (`~> 7.0`).
- **Tools**: `terraform` (`>= 1.5`).
- **GCP APIs / IAM**: `cloudquotas.googleapis.com`, `billing.googleapis.com`, `monitoring.googleapis.com`.

## Related Folders

- Parent: [`terraform/modules`](../) — reusable Terraform module library.
- Consumers: [`terraform/environments/dev`](../../environments/dev/), [`terraform/environments/staging`](../../environments/staging/).
- Companion code: [`src/finops`](../../../src/finops/) — `google-genai` ContextCacheManager.
