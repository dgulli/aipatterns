# Chapter 11: FinOps and Cost Attribution

This chapter covers cost visibility and control for the AI platform: the label taxonomy that enables Cloud Billing attribution, the quota preference strategy, billing budget alert configuration, BigQuery cost export (manual step), and the context caching utility ready for activation when regional support arrives.

---

## Label Taxonomy

Every Cloud Run MCP server revision and every Vertex AI Reasoning Engine carries five standard FinOps labels. These labels flow through to Cloud Billing exports and enable slice-and-dice queries in BigQuery.

| Key | Constraints | Example |
|-----|-------------|---------|
| `team` | lowercase, alphanumeric + hyphens, max 63 chars | `ai-platform` |
| `environment` | enum: `dev`, `staging`, `prod`, `sandbox` | `dev` |
| `cost-center` | alphanumeric + hyphens | `CC-1001` |
| `business-unit` | lowercase, alphanumeric + hyphens | `engineering` |
| `managed-by` | constant | `terraform` |

Labels are defined in the `finops-guardrails` Terraform module. The module exports `standard_labels` — the caller's input labels merged with the `managed-by=terraform` constant — for use in downstream modules.

### Why template labels for Cloud Run

Cloud Run has two label locations: the **service** and the **revision template**. Only labels on the revision template propagate to Cloud Billing exports. The `pattern-c-external` module applies labels to the `template` block, not the service block.

### Why REST PATCH for Reasoning Engines

`scripts/deploy_agent.py` supports passing FinOps labels directly at deploy time via repeatable `--label key=value` flags (`AgentRuntimeConfig.labels`). For existing Reasoning Engines, `scripts/label_agent.py` provides a standalone backfill and re-label helper that PATCHes labels via the Vertex AI REST API without redeploying agent code:

```
PATCH https://{region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{region}/reasoningEngines/{id}?updateMask=labels
```

---

## Architecture

### Before (no FinOps controls)

```mermaid
flowchart LR
    AGENT["Reasoning Engine\n(no labels)"]
    MCP["Cloud Run MCP\n(no labels)"]
    BILLING["Cloud Billing\n(no attribution)"]

    AGENT & MCP --> BILLING
    BILLING -->|"opaque total cost"| TEAM["Platform Team"]
```

### After (with finops-guardrails)

```mermaid
flowchart LR
    subgraph "terraform/modules/finops-guardrails"
        LABELS["Standard Labels\nteam, env, cost-center,\nbusiness-unit, managed-by"]
        QUOTAS["Quota Preferences\nreasoning_engine_write\nreasoning_engine_query\nreasoning_engine_session"]
        BUDGET["Billing Budget\n50% / 80% / 100% alerts"]
        ALERTS["Cloud Monitoring\n80% quota alerts"]
    end

    LABELS -->|"template.labels"| MCP["Cloud Run MCP\n(labelled)"]
    LABELS -->|"REST PATCH\nscripts/label_agent.py"| AGENT["Reasoning Engine\n(labelled)"]
    MCP & AGENT --> BILLING["Cloud Billing Export\n→ BigQuery (manual setup)"]
    BILLING -->|"slice by label"| ATTR["Cost Attribution\nby BU / team / env"]
    QUOTAS -->|"approval + 429 on breach"| GCP["GCP Quota Service"]
    ALERTS -->|"notify at 80%"| TEAM["Platform Team"]
    BUDGET -->|"notify at 50/80/100%"| TEAM
```

---

## Quota Preference Strategy

The `finops-guardrails` module declares preferred quota values for three critical Vertex AI Agent Engine quotas using `google_cloud_quotas_quota_preference`. These are **preferences**, not hard caps — they trigger a Google approval process and establish an audit trail.

| Quota ID | Default | Preferred | Region |
|----------|---------|-----------|--------|
| `reasoning_engine_service_write_requests` | 10/min | 50/min | `us-central1` |
| `reasoning_engine_query_requests` | 90/min | 300/min | `us-central1` |
| `reasoning_engine_session_write_requests` | 100/min | 300/min | `us-central1` |

**Approval process**: After `terraform apply`, preferences appear in `PENDING` state. Google reviews and either approves or requests justification. The existing quota continues to apply until approval.

```bash
gcloud quotas preferences list \
  --project=PROJECT \
  --service=aiplatform.googleapis.com
```

**Cloud Monitoring alerts** fire at 80% utilisation of the preferred value, giving the team advance warning before a 429 error occurs.

---

## Billing Budget Alerts

The `google_billing_budget` resource is conditionally created when `billing_account_id` is provided. The budget is scoped to the billing account and filtered by the `environment` label, so each environment (dev, staging, prod) can have its own threshold.

Default alert thresholds: **50%**, **80%**, **100%** of `monthly_budget_amount`.

To enable budget alerts:

1. Obtain your billing account ID from Cloud Console → Billing → Account overview.
2. Set `billing_account_id` in your environment's Terraform variables:

   ```hcl
   billing_account_id = "012345-ABCDEF-ABCDEF"
   monthly_budget_amount = 500
   ```

3. Run `terraform apply` — the `google_billing_budget` resource is created.
4. Alerts are sent to the billing account's notification channels. No additional Pub/Sub configuration is required for email alerts.

---

## Billing Export to BigQuery (Manual Step)

> **No API available.** The Cloud Billing export to BigQuery cannot be automated via Terraform or the GCP API. This is a known provider gap.

Manual steps:

1. Open [Cloud Console → Billing → Billing export](https://console.cloud.google.com/billing/export).
2. Select **BigQuery export** → **Standard usage cost**.
3. Choose a BigQuery dataset in your project (the `finops-guardrails` module outputs can be extended to create this dataset — see module README).
4. Save.

After **24 hours**, cost data labelled with `team`, `environment`, and `cost-center` appears in BigQuery under `gcp_billing_export.resource.labels`.

**Sample query** (cost by team and environment, last 30 days):

```sql
SELECT
  resource.labels.team,
  resource.labels.environment,
  SUM(cost) AS total_cost_usd
FROM
  `PROJECT.DATASET.gcp_billing_export_v1_BILLING_ACCOUNT_ID`
WHERE
  DATE(_PARTITIONTIME) >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
GROUP BY 1, 2
ORDER BY total_cost_usd DESC
```

---

## Context Caching Utility

> **Active on the `global` endpoint.** Explicit context caching for Gemini 3.x models (`gemini-3.8-flash`, `gemini-3.5-flash-lite`) uses `location="global"`. The utility keeps an explicit regional guard for `australia-southeast1` and `australia-southeast2` where explicit caching is not available.

`ContextCacheManager` in `src/finops/context_cache.py` provides a full CRUD lifecycle over the `google-genai` SDK (`client.caches`):

| Operation | Method | Notes |
|-----------|--------|-------|
| Create | `create_cache(model, contents, ttl_seconds)` | Validates 4,096 token minimum and supported model |
| Read | `get_cache(name)` | Returns cache metadata |
| Delete | `delete_cache(name)` | Idempotent — silent on 404 |
| List | `list_caches()` | All caches in project/location |
| Extend | `update_ttl(name, ttl_seconds)` | Adjusts TTL |

**Error handling**:

- `ContextCacheUnavailableError` — raised on unsupported regions or models without explicit caching (`gemini-4-hydrogen`)
- `ContextCacheTooSmallError` — raised when content is below 4,096 tokens

### Usage

```python
from src.finops import ContextCacheManager

cache_mgr = ContextCacheManager(project=PROJECT, location="global")
cache_name = cache_mgr.create_cache(
    model="gemini-3.8-flash",
    contents=[{"role": "user", "parts": [{"text": large_system_prompt}]}],
    ttl_seconds=3600,
)
```

Pass `cache_name` to subsequent agent calls. Cached tokens receive discounted input pricing.

### Endpoint availability tracker

| Location | Status (Gemini 3.x explicit caching) |
|----------|--------------------------------------|
| `global` | Available (recommended for `gemini-3.8-flash`, `gemini-3.5-flash-lite`) |
| `australia-southeast1` | Not available |
| `australia-southeast2` | Not available |

Check the [Vertex AI documentation](https://cloud.google.com/vertex-ai/generative-ai/docs/context-cache/context-cache-overview) for the current availability list.

---

## Related Documentation

- `terraform/modules/finops-guardrails/README.md` — module variable reference and usage example
- `scripts/label_agent.py` — CLI for post-deploy Reasoning Engine labeling
- `specs/027-finops-cost-attribution/quickstart.md` — 15-minute integration walkthrough
