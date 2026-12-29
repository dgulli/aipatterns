# Feature Specification: AI FinOps and Cost Attribution

**Feature Branch**: `027-finops-cost-attribution`
**Created**: 2026-04-29
**Status**: Draft
**Input**: GitHub issue #62 — FinOps additions

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Consistent resource labeling across all AI assets (Priority: P1)

As a platform engineer, I want every AI resource (agents, MCP servers, networking) to carry a standard set of cost-attribution labels so that billing exports can be sliced by business unit, team, environment, and cost centre without manual reconciliation.

**Why this priority**: Labels are a prerequisite for cost attribution. No labels → no meaningful billing breakdown. Zero-code-change path for Cloud Run; REST-API path for Reasoning Engines. Delivers immediate value before billing export is configured.

**Independent Test**: Apply the `finops-guardrails` module to a dev environment, deploy a Cloud Run MCP server and a Reasoning Engine, then run `gcloud billing accounts describe` and confirm labels appear in the BigQuery billing export (or via `gcloud run services describe` / `gcloud ai reasoning-engines describe`).

**Acceptance Scenarios**:

1. **Given** a Cloud Run MCP server deployed via `pattern-c-external`, **When** the `finops-guardrails` module is applied with `team=ai-platform`, `environment=dev`, `cost-center=CC-1001`, **Then** `gcloud run services describe` returns those labels on the service revision.
2. **Given** an agent deployed via `scripts/deploy_agent.py`, **When** `scripts/label_agent.py` runs post-deploy with the same label set, **Then** `gcloud ai reasoning-engines describe` returns those labels.
3. **Given** any resource missing a required label key, **When** `terraform plan` runs, **Then** Terraform variable validation rejects the plan with a clear error message.

---

### User Story 2 — Billing budget alerts to prevent surprise overspend (Priority: P2)

As a platform engineer, I want per-environment billing budget alerts so that the team is notified at 50%, 80%, and 100% of the monthly budget before an invoice arrives.

**Why this priority**: Budget alerts require only a billing account ID — no BigQuery export, no labeling prerequisite. Delivers runaway-cost protection immediately. FSI customers particularly need this before exposing agents to end users.

**Independent Test**: Create a `google_billing_budget` resource in the sandbox environment with a $100/month budget and confirm an alert notification email is sent when a threshold rule fires (testable via a manual spend trigger or a low threshold that fires immediately).

**Acceptance Scenarios**:

1. **Given** a billing account and monthly budget threshold configured, **When** projected spend reaches 50%, 80%, or 100% of threshold, **Then** a notification is sent to the configured Pub/Sub topic or email address.
2. **Given** label-filtered budgets configured per environment, **When** `dev` spend crosses its threshold, **Then** the alert fires only for `dev` — not for `staging` or `prod`.
3. **Given** a `terraform apply` in a new environment, **When** the billing account ID variable is set, **Then** a budget resource is created automatically — no manual Console configuration required.

---

### User Story 3 — Quota preferences to prevent service quota exhaustion (Priority: P3)

As a platform engineer, I want preferred quota values declared in Terraform for critical Vertex AI Agent Engine quotas so that we can proactively request headroom and prevent 429 errors disrupting agent traffic.

**Why this priority**: Quota requests require Google Cloud approval and can take days. Declaring them in Terraform now establishes a paper trail and triggers the approval process. Monitoring alerts fire when usage approaches the declared preference.

**Independent Test**: Apply `google_cloud_quotas_quota_preference` resources for `reasoning_engine_service_write_requests`, confirm the preference is visible in `gcloud quotas preferences list`, and confirm a Cloud Monitoring alert fires when simulated usage approaches 80% of the quota.

**Acceptance Scenarios**:

1. **Given** `google_cloud_quotas_quota_preference` resources for Agent Engine write/session/query quotas, **When** `terraform apply` runs, **Then** preferences are created and visible in the Cloud Quotas API.
2. **Given** quota preferences with a Cloud Monitoring alert at 80% usage, **When** usage crosses the threshold, **Then** an alert notification fires to the configured channel.
3. **Given** a new environment deployment, **When** `finops-guardrails` is included in the root module, **Then** quotas are requested automatically as part of the standard deploy — no manual Console steps.

---

### User Story 4 — Context caching architecture documented for future adoption (Priority: P4)

As a developer, I want a context caching utility available in `src/finops/` that implements the caching API so that when context caching becomes available in `australia-southeast1` (or when a workload runs in a supported region), it can be wired in with minimal code change.

**Why this priority**: Context caching is **not available in `australia-southeast1`** today. The architecture is defined now so adoption is frictionless when regional support lands. The utility is testable against the API contract without a live region.

**Independent Test**: Unit tests for `ContextCacheManager` cover create/get/delete/list operations using mocked Vertex AI SDK responses. The integration test is marked `@pytest.mark.skipif` with `CONTEXT_CACHE_REGION_AVAILABLE=false` until Sydney support lands.

**Acceptance Scenarios**:

1. **Given** `ContextCacheManager` instantiated with a `vertexai.Client`, **When** `create_cache(model, contents, ttl_seconds)` is called, **Then** the SDK `CachedContent.create()` call is made with the correct parameters and the cache name is returned.
2. **Given** an existing cache name, **When** `delete_cache(name)` is called, **Then** the cache is deleted and the operation is idempotent (no error on double-delete).
3. **Given** a cache creation attempt in `australia-southeast1`, **When** the API returns a region-not-supported error, **Then** `ContextCacheManager` raises `ContextCacheUnavailableError` with a clear message indicating the region limitation.

---

### Edge Cases

- What happens when a required label variable is empty string? → Terraform validation must reject it.
- What happens if the billing account ID is not provided? → Budget resource creation is skipped gracefully (conditional on `var.billing_account_id != ""`).
- What happens if a quota preference request is rejected by Google? → Terraform resource shows as pending; the existing quota continues to apply; a Cloud Monitoring alert fires at the existing limit.
- What happens if context caching is called with fewer than 2,048 tokens? → `ContextCacheManager` raises `ContextCacheTooSmallError` before calling the API.
- What if labels contain uppercase or invalid characters? → Terraform variable validation enforces GCP label key constraints (lowercase, alphanumeric, hyphens only).

---

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A `terraform/modules/finops-guardrails/` module MUST define a standard label variable (`var.labels`) and apply labels to all resources it manages.
- **FR-002**: The `pattern-c-external` module MUST be updated to accept and apply a `labels` variable to Cloud Run service revision templates.
- **FR-003**: A `scripts/label_agent.py` script MUST apply standard labels to a deployed Reasoning Engine via the Vertex AI REST API after deployment.
- **FR-004**: The `finops-guardrails` module MUST declare `google_cloud_quotas_quota_preference` resources for: `reasoning_engine_service_write_requests`, `reasoning_engine_query_requests`, and `reasoning_engine_session_write_requests`.
- **FR-005**: The `finops-guardrails` module MUST declare a `google_billing_budget` resource with configurable thresholds when `var.billing_account_id` is set.
- **FR-006**: Cloud Monitoring alerts at 80% quota utilisation MUST be created alongside quota preference resources.
- **FR-007**: A `src/finops/context_cache.py` module MUST implement `ContextCacheManager` with create/get/delete/list operations using the `vertexai.caching` SDK.
- **FR-008**: A `docs/technical-overview/11-finops.md` chapter MUST be created documenting the FinOps architecture, label taxonomy, quota strategy, billing alert setup, and context caching regional status.
- **FR-009**: The `finops-guardrails` module MUST enable `cloudquotas.googleapis.com` API.

### Non-Functional Requirements

- All Terraform resources MUST pass `terraform validate` and `terraform fmt`.
- All Python MUST pass `ruff check` and `ruff format --check`.
- Label keys MUST conform to GCP constraints: lowercase, alphanumeric + hyphens, max 63 chars.
- The module MUST be usable without a billing account ID (budget alert is conditional).
- Context caching utility MUST be covered by unit tests with mocked SDK calls.

### Out of Scope

- BigQuery billing export enablement (no API available — manual Console step; documented in the chapter).
- Looker/Data Studio dashboards (post-export concern).
- Context caching live integration test in australia-southeast1 (region not supported).
- Shared VPC or cross-project billing attribution (future work).

## Success Criteria

- `terraform apply` in sandbox with `finops-guardrails` wired in completes without error.
- Cloud Run MCP server revision carries all five standard labels.
- Reasoning Engine labels visible via `gcloud ai reasoning-engines describe`.
- Quota preferences visible via `gcloud quotas preferences list`.
- Billing budget visible in GCP Console billing section.
- `uv run pytest tests/unit/test_context_cache.py` passes (mocked).
- `docs/technical-overview/11-finops.md` renders correctly in GitHub Markdown preview.
