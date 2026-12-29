# Quickstart: AI FinOps and Cost Attribution (027)

## What this covers

Wire the `finops-guardrails` module into your environment, label your AI resources, and set up billing budget alerts — in under 15 minutes.

## Prerequisites

- Terraform >= 1.5 applied to at least one environment (dev or sandbox)
- `ci-pipeline-sa` service account with `roles/cloudquotas.admin` granted (added by this module)
- Billing account ID (optional — needed only for budget alerts)

---

## Step 1: Add the module to your environment

In `terraform/environments/dev/main.tf`:

```hcl
module "finops_guardrails" {
  source     = "../../modules/finops-guardrails"
  project_id = var.project_id
  region     = var.region

  labels = {
    team          = "ai-platform"
    environment   = "dev"
    cost-center   = "CC-1001"
    business-unit = "engineering"
  }

  billing_account_id       = var.billing_account_id   # set "" to skip budget
  monthly_budget_amount    = 500
  quota_notification_email = "platform-team@example.com"
}
```

Run `terraform plan` and review — expect resources for:
- `cloudquotas.googleapis.com` API enablement
- Three `google_cloud_quotas_quota_preference` resources
- One `google_billing_budget` (if billing account provided)
- Three `google_monitoring_alert_policy` resources (quota 80% alerts)

---

## Step 2: Apply labels to Cloud Run MCP server

Update the `pattern-c-external` module call in your environment:

```hcl
module "pattern_c" {
  source = "../../modules/pattern-c-external"
  # ... existing vars ...
  labels = module.finops_guardrails.standard_labels
}
```

After `terraform apply`, verify:

```bash
gcloud run services describe sharepoint-mcp-server \
  --region australia-southeast1 \
  --format="value(spec.template.metadata.labels)"
```

Expected output includes `team=ai-platform environment=dev`.

---

## Step 3: Label deployed Reasoning Engines

After deploying an agent via `scripts/deploy_agent.py`, run:

```bash
uv run python scripts/label_agent.py \
  --agent-id <REASONING_ENGINE_ID> \
  --project <PROJECT_ID> \
  --region australia-southeast1 \
  --team ai-platform \
  --environment dev \
  --cost-center CC-1001 \
  --business-unit engineering
```

Verify:

```bash
gcloud ai reasoning-engines describe <REASONING_ENGINE_ID> \
  --region australia-southeast1 \
  --format="value(labels)"
```

---

## Step 4: Verify quota preferences

```bash
gcloud quotas preferences list \
  --project=<PROJECT_ID> \
  --service=aiplatform.googleapis.com
```

Preferences will show as `PENDING` until Google approves the request. Existing quota continues to apply in the meantime.

---

## Step 5: Enable billing export (manual — no API available)

1. Open [Cloud Console → Billing → Billing export](https://console.cloud.google.com/billing/export)
2. Select **BigQuery export** → **Standard usage cost**
3. Choose a BigQuery dataset in your project (Terraform creates this dataset — see `module.finops_guardrails` outputs)
4. Save

After 24 hours, cost data labelled with `team`, `environment`, and `cost-center` appears in BigQuery under `gcp_billing_export.resource.labels`.

---

## Context Caching (future use)

Context caching is **not available in `australia-southeast1`** today. When it becomes available, wire in the utility:

```python
from src.finops.context_cache import ContextCacheManager

cache_mgr = ContextCacheManager(project="my-project", location="australia-southeast1")
cache_name = cache_mgr.create_cache(
    model="gemini-2.5-flash",
    contents=[{"role": "user", "parts": [{"text": large_system_context}]}],
    ttl_seconds=3600,
)
# Pass cache_name to subsequent agent calls — cached tokens cost 10% of standard price
```

Check `docs/technical-overview/11-finops.md` for the regional availability tracker.
