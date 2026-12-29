# Research: AI FinOps and Cost Attribution (027)

## Context Caching

**Decision**: Implement `ContextCacheManager` as a utility class in `src/finops/context_cache.py` but **do not activate it for australia-southeast1** until regional support is confirmed.

**Rationale**: Context caching is explicitly not available in `australia-southeast1` (Sydney) as of April 2026. Implementing the utility now means adoption is a one-line config change when the region is supported, rather than a new feature branch. The architecture is documented in `11-finops.md` so FSI customers understand the future roadmap.

**Alternatives considered**:
- Use global endpoint to work around regional gap — rejected because global endpoints are incompatible with regional VPC-SC perimeter architectures.
- Skip entirely — rejected because the issue explicitly lists it as a deliverable and it is a key FinOps lever (90% token cost reduction on cached tokens).

**Key facts**:
- Implicit caching (automatic): 90% discount on cached input tokens with no code changes, when the same content prefix is repeated. Not yet available in `australia-southeast1`.
- Explicit caching: `CachedContent.create()` via `vertexai.caching` SDK or new `google-genai` SDK. Minimum 2,048 tokens. No Terraform resource exists.
- Cost: cached tokens at 10% of standard input price. Storage: $1.00 per 1M cached tokens/hour (explicit only).
- Models supported: Gemini 2.5 Flash/Pro, Gemini 3.x variants.
- SDK: use `vertexai.caching.CachedContent` (already in installed SDK); `google-genai` is the new recommended SDK but is not yet used in this codebase.

---

## Quota Management

**Decision**: Use `google_cloud_quotas_quota_preference` (stable, `hashicorp/google >= 6.0`) to declare preferred quota values for three critical Agent Engine quotas. Use `google_cloud_quotas_quota_adjuster_settings` (beta, `google-beta` provider) to enable auto-monitoring.

**Rationale**: Cloud Quotas API is the modern standard. No `google_project_quota` resource exists — that is not a valid Terraform resource name. `service_usage_consumer_quota_override` is the legacy approach; Cloud Quotas is preferred. Quota preferences are declarative (subject to Google approval) — they do not provide hard caps, but they establish a paper trail and trigger the approval process proactively.

**Alternatives considered**:
- Service Usage API consumer quota overrides — rejected as legacy; Cloud Quotas API is the current standard.
- No quota management — rejected; 429 errors on Reasoning Engine write requests would disrupt agent deployments without warning.

**Key facts**:
- Resource: `google_cloud_quotas_quota_preference`, stable in `hashicorp/google >= 6.0`.
- API to enable: `cloudquotas.googleapis.com`.
- IAM role required: `roles/cloudquotas.admin` — must be granted to `ci-pipeline-sa`.
- Critical quotas for Agent Engine (`aiplatform.googleapis.com`):
  - `reasoning_engine_service_write_requests` — default 10/min
  - `reasoning_engine_query_requests` — default 90/min
  - `reasoning_engine_session_write_requests` — default 100/min
- Quota adjuster (`google_cloud_quotas_quota_adjuster_settings`) is beta — requires `google-beta` provider, already in use.
- Cloud Monitoring alerts (at 80% utilisation) configured separately via `google_monitoring_alert_policy`.

---

## Resource Labeling

**Decision**: Define a `standard_labels` local in the `finops-guardrails` module and propagate it as a `labels` variable to `pattern-c-external`. Apply to Reasoning Engines post-deployment via `scripts/label_agent.py` using the Vertex AI REST API (PATCH endpoint).

**Rationale**: The SDK wrapper in `scripts/deploy_agent.py` does not expose a `labels` parameter for Reasoning Engine creation. REST API PATCH is the only programmatic path today. Cloud Run template labels (not service labels) are what propagate to Cloud Billing exports — the `template` block must carry the labels.

**Alternatives considered**:
- Wait for SDK label support — rejected; labels must be present from day one for billing data to be meaningful. Post-deploy patching via REST is a documented pattern already used in `scripts/register_mcp_server.py`.
- Apply labels via `gcloud ai agent-engines update` in CI — viable alternative, but a Python script is more testable and consistent with the codebase style.

**Key facts**:
- Cloud Run: labels on the `template` block propagate to Cloud Billing exports. Service-level labels do not.
- Reasoning Engine: labels supported via REST API (`PATCH projects/{project}/locations/{location}/reasoningEngines/{id}`). SDK wrapper gap confirmed.
- Billing export to BigQuery: **no API or Terraform resource** — must be enabled manually in Cloud Console. This is a known provider gap (tracked in terraform-provider-google issues).
- `google_billing_budget`: available, billing-account-scoped, supports label-based filters and percentage threshold alerts. Requires `billing.budgets.create` permission on the billing account.
- Standard label taxonomy (5 required keys):
  - `team` — e.g., `ai-platform`
  - `environment` — `dev` / `staging` / `prod`
  - `cost-center` — e.g., `CC-1001`
  - `business-unit` — e.g., `engineering`
  - `managed-by` — always `terraform` (set as constant)
- GCP label constraints: lowercase alphanumeric + hyphens, max 63 chars per key/value, max 64 labels per resource.

---

## Chapter Numbering

**Decision**: Create `docs/technical-overview/11-finops.md` (not `09-finops.md` as stated in the issue).

**Rationale**: `docs/technical-overview/09-testing.md` already exists. The issue's `09-finops.md` reference was written before the testing chapter existed at that number. Chapter 11 follows the existing sequence (10 = Platform Services). The index in `README.md` will be updated accordingly.

---

## File Structure Decision

```text
terraform/modules/finops-guardrails/   # New Terraform module (12th module)
├── main.tf                            # API enablement, quotas, budget, monitoring
├── variables.tf                       # labels, billing_account_id, quota_preferences
├── outputs.tf                         # label locals output for consumption
└── README.md

src/finops/
├── __init__.py
└── context_cache.py                   # ContextCacheManager utility

scripts/
└── label_agent.py                     # Post-deploy label PATCH for Reasoning Engines

tests/unit/
└── test_context_cache.py              # Mocked unit tests for ContextCacheManager

tests/integration/
└── test_finops_terraform.py           # terraform validate on finops-guardrails module

docs/technical-overview/
└── 11-finops.md                       # New chapter: FinOps architecture
```

The `pattern-c-external` module receives a new `labels` input variable and applies it to the Cloud Run service `template` block.
