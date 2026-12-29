# Tasks: AI FinOps and Cost Attribution

**Input**: Design documents from `specs/027-finops-cost-attribution/`
**Branch**: `027-finops-cost-attribution`

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: User story label (US1–US4)
- TDD applies to all Python: write failing tests before implementation (constitution §IV)

---

## Phase 1: Setup

**Purpose**: Create module and package scaffolding before any implementation begins.

- [X] T001 Create terraform/modules/finops-guardrails/ directory with empty main.tf, variables.tf, outputs.tf, README.md
- [X] T002 [P] Create src/finops/__init__.py to establish the finops Python sub-package

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared infrastructure required by all user stories — label variable contract, API enablement, IAM grant for quota management.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T003 Define all input variables in terraform/modules/finops-guardrails/variables.tf — labels (map with validation for team/environment/cost-center/business-unit keys), billing_account_id, monthly_budget_amount, budget_alert_thresholds, quota_notification_email, quota_preferences (see data-model.md for full variable contracts)
- [X] T004 [P] Define outputs in terraform/modules/finops-guardrails/outputs.tf — export standard_labels (merge of var.labels + managed-by=terraform constant)
- [X] T005 Enable cloudquotas.googleapis.com API in terraform/modules/finops-guardrails/main.tf via google_project_service resource
- [X] T006 Grant roles/cloudquotas.admin to ci-pipeline-sa in terraform/modules/iam/main.tf — add google_project_iam_member resource referencing the existing ci-pipeline-sa service account email output

**Checkpoint**: Foundational module structure and IAM in place — user story phases can now proceed.

---

## Phase 3: User Story 1 — Resource Labeling (Priority: P1) 🎯 MVP

**Goal**: Every Cloud Run MCP server revision and every Reasoning Engine carries the five standard FinOps labels — enabling cost attribution by team, environment, cost-centre, and business unit in Cloud Billing exports.

**Independent Test**: After `terraform apply`, `gcloud run services describe` returns the five label keys on the Cloud Run revision; `gcloud ai reasoning-engines describe` returns the labels after `scripts/label_agent.py` runs.

### Tests (TDD — write failing tests first)

- [X] T007 [P] [US1] Write unit tests in tests/unit/test_label_agent.py covering: successful label PATCH returns agent ID, httpx error raises RuntimeError, missing required arg raises SystemExit — use unittest.mock to mock httpx.patch
- [X] T008 [P] [US1] Write integration test in tests/integration/test_finops_labels.py confirming terraform validate passes on the finops-guardrails module and that pattern-c-external module accepts a labels variable without error

### Implementation

- [X] T009 [US1] Add label locals and apply standard_labels to all future resources in terraform/modules/finops-guardrails/main.tf — define `locals { standard_labels = merge(var.labels, { managed-by = "terraform" }) }`
- [X] T010 [US1] Add `labels` input variable to terraform/modules/pattern-c-external/variables.tf (type = map(string), default = {}) and apply it to the Cloud Run v2 service `template` block in terraform/modules/pattern-c-external/main.tf — labels in the template block propagate to Cloud Billing (service-level labels do not)
- [X] T011 [US1] Implement scripts/label_agent.py — CLI that accepts --agent-id, --project, --region, --team, --environment, --cost-center, --business-unit and PATCHes the Reasoning Engine via the Vertex AI REST API (`https://{region}-aiplatform.googleapis.com/v1/projects/{project}/locations/{region}/reasoningEngines/{id}?updateMask=labels`) using httpx with google-auth credentials
- [X] T012 [US1] Wire finops-guardrails module into terraform/environments/dev/main.tf — pass labels block with team, environment, cost-center, business-unit values appropriate for dev
- [X] T013 [P] [US1] Wire finops-guardrails module into terraform/environments/staging/main.tf with staging-appropriate label values (parallel to T012 — different file)

**Checkpoint**: US1 complete — labels on Cloud Run and Reasoning Engines, terraform validate green.

---

## Phase 4: User Story 2 — Billing Budget Alerts (Priority: P2)

**Goal**: Per-environment billing budget alerts fire at 50%, 80%, and 100% of the monthly spend threshold — giving the team early warning before an invoice arrives.

**Independent Test**: `terraform plan` shows a `google_billing_budget` resource when `billing_account_id` is set; `terraform plan` shows no budget resource when it is empty.

### Tests (TDD — write failing tests first)

- [X] T014 [US2] Write integration test in tests/integration/test_finops_budget.py confirming: (a) terraform validate passes with a non-empty billing_account_id variable, (b) a `google_billing_budget` resource appears in plan output when billing_account_id is set, (c) no budget resource appears when billing_account_id is ""

### Implementation

- [X] T015 [US2] Add google_billing_budget resource to terraform/modules/finops-guardrails/main.tf — conditional on `var.billing_account_id != ""` using count = var.billing_account_id != "" ? 1 : 0; set budget_filter with label_value for environment label; add threshold_rules at each fraction in var.budget_alert_thresholds; add all_updates_rule with disable_default_iam_recipients = false
- [X] T016 [US2] Add billing.googleapis.com API enablement to terraform/modules/finops-guardrails/main.tf via google_project_service resource (required for billing budget Terraform resource to work)

**Checkpoint**: US2 complete — billing budget conditional on billing_account_id, validate green.

---

## Phase 5: User Story 3 — Quota Preferences (Priority: P3)

**Goal**: Preferred quota values for three critical Agent Engine quotas are declared in Terraform, establishing a paper trail and triggering Google approval. Cloud Monitoring alerts fire at 80% utilisation.

**Independent Test**: After `terraform apply`, `gcloud quotas preferences list --project=PROJECT --service=aiplatform.googleapis.com` shows three preferences in PENDING or ACTIVE state.

### Tests (TDD — write failing tests first)

- [X] T017 [US3] Write integration test in tests/integration/test_finops_quotas.py confirming terraform validate passes on finops-guardrails with quota_preferences variable set, and that google_cloud_quotas_quota_preference resource blocks appear in plan output for each key in var.quota_preferences

### Implementation

- [X] T018 [US3] Add google_cloud_quotas_quota_preference resources to terraform/modules/finops-guardrails/main.tf — use `for_each = var.quota_preferences` to create one resource per quota ID; set parent = "projects/${var.project_id}", service = "aiplatform.googleapis.com", dimensions = { region = var.region }, contact_email = var.quota_notification_email, and justification string
- [X] T019 [P] [US3] Add google_cloud_quotas_quota_adjuster_settings resource (google-beta provider) to terraform/modules/finops-guardrails/main.tf to enable auto-monitoring — set enablement = "ENABLED" on parent = "projects/${var.project_id}"
- [X] T020 [P] [US3] Add google_monitoring_alert_policy resources to terraform/modules/finops-guardrails/main.tf — one alert per quota, threshold at 80% of preferred value, notification channel variable (optional — skip alert creation if no channel configured)

**Checkpoint**: US3 complete — three quota preferences declared, monitoring alerts created, validate green.

---

## Phase 6: User Story 4 — Context Caching Utility (Priority: P4)

**Goal**: `ContextCacheManager` is available in `src/finops/context_cache.py` with full CRUD lifecycle, ready to activate when `australia-southeast1` gains context caching support.

**Independent Test**: `uv run pytest tests/unit/test_context_cache.py` passes with all operations mocked — no live GCP calls required.

### Tests (TDD — write failing tests first)

- [X] T021 [US4] Write unit tests in tests/unit/test_context_cache.py — 5 tests covering: (1) create_cache calls SDK with correct model/contents/ttl, (2) delete_cache is idempotent on 404, (3) list_caches returns empty list when no caches exist, (4) create_cache raises ContextCacheTooSmallError when content below 2048 tokens, (5) ContextCacheManager raises ContextCacheUnavailableError when location=australia-southeast1 — mock vertexai.caching.CachedContent using unittest.mock.patch

### Implementation

- [X] T022 [US4] Implement ContextCacheUnavailableError and ContextCacheTooSmallError exception classes at top of src/finops/context_cache.py
- [X] T023 [US4] Implement ContextCacheManager.__init__ in src/finops/context_cache.py — accept project: str and location: str; raise ContextCacheUnavailableError immediately if location is "australia-southeast1" (or any other known unsupported region — check against an UNSUPPORTED_REGIONS set constant)
- [X] T024 [US4] Implement ContextCacheManager.create_cache, get_cache, delete_cache, list_caches, update_ttl in src/finops/context_cache.py using vertexai.caching.CachedContent SDK — create_cache must validate minimum 2048 tokens before calling SDK; delete_cache must catch NotFound and return silently
- [X] T025 [P] [US4] Export ContextCacheManager, ContextCacheUnavailableError, ContextCacheTooSmallError from src/finops/__init__.py

**Checkpoint**: US4 complete — unit tests green, utility ready for regional activation.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, branch doc (required by constitution), README for new module, and technical overview chapter.

- [X] T026 [P] Write terraform/modules/finops-guardrails/README.md — document module purpose, all input variables with types/defaults/descriptions, outputs, usage example showing how to wire into an environment root module
- [X] T027 [P] Create docs/technical-overview/11-finops.md — FinOps architecture chapter covering: label taxonomy and why it matters, quota preference strategy and approval process, billing budget setup (including manual BigQuery export steps), context caching regional status and activation path, Mermaid before/after architecture diagram
- [X] T028 Update docs/technical-overview/README.md — add chapter 11 row to the Chapters table: `| 11 | [FinOps and cost attribution](11-finops.md) | Label taxonomy, quota management, billing budget alerts, context caching |`
- [X] T029 [P] Create docs/027-finops-cost-attribution.md — branch doc required by constitution: what the branch introduces and why, architecture before/after (Mermaid diagrams), table of files changed, verification steps a reader can run
- [X] T030 Run `uv run ruff check src/finops/ scripts/label_agent.py` and `uv run ruff format --check src/finops/ scripts/label_agent.py` — fix any lint or formatting issues
- [X] T031 Run `terraform fmt -recursive terraform/modules/finops-guardrails/ terraform/modules/pattern-c-external/` and fix any formatting issues; confirm `terraform validate` passes on finops-guardrails module

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: Depends on Phase 1 — blocks all user story phases
- **Phase 3 (US1 Labels)**: Depends on Phase 2 — MVP deliverable
- **Phase 4 (US2 Budget)**: Depends on Phase 2 — independent of US1
- **Phase 5 (US3 Quotas)**: Depends on Phase 2 — independent of US1/US2
- **Phase 6 (US4 Context Cache)**: Depends only on Phase 1 (src/finops/__init__.py) — fully independent of Terraform phases
- **Phase 7 (Polish)**: Depends on all story phases complete

### User Story Dependencies

- **US1 (P1)**: After Phase 2 — no dependency on US2/US3/US4
- **US2 (P2)**: After Phase 2 — no dependency on US1/US3/US4
- **US3 (P3)**: After Phase 2 — no dependency on US1/US2/US4
- **US4 (P4)**: After T002 (src/finops/__init__.py) — fully independent of all Terraform work

### Parallel Opportunities

- T001 and T002 (Phase 1) can run in parallel
- T003, T004 (Phase 2) can run in parallel
- T007 and T008 (US1 tests) can run in parallel
- T012 and T013 (environment wiring) can run in parallel
- US1, US2, US3, US4 phases can all run in parallel after Phase 2 completes
- T019 and T020 (quota adjuster + monitoring alerts) can run in parallel
- T026, T027, T029 (documentation) can run in parallel

---

## Parallel Example: US1 (Resource Labeling)

```bash
# In parallel — different files, no dependencies:
Task T007: Write tests/unit/test_label_agent.py
Task T008: Write tests/integration/test_finops_labels.py

# Sequential — T009 before T010 before T011:
Task T009: Implement label locals in finops-guardrails/main.tf
Task T010: Update pattern-c-external for labels variable
Task T011: Implement scripts/label_agent.py

# In parallel — different environment files:
Task T012: Wire into terraform/environments/dev/main.tf
Task T013: Wire into terraform/environments/staging/main.tf
```

---

## Implementation Strategy

### MVP First (US1 — Resource Labeling Only)

1. Complete Phase 1: Setup (T001, T002)
2. Complete Phase 2: Foundational (T003–T006)
3. Complete Phase 3: US1 — labels on Cloud Run and Reasoning Engines (T007–T013)
4. **STOP and VALIDATE**: `terraform apply` in dev, verify labels via gcloud commands in quickstart.md §Steps 2–3
5. Demo cost attribution slice in Cloud Billing Console

### Incremental Delivery

1. Phase 1 + 2 → scaffolding ready
2. US1 → labelled resources, cost attribution enabled → **Demo**
3. US2 → billing budget alerts active → no more surprise invoices
4. US3 → quota preferences declared → runaway cost protection
5. US4 → context cache utility ready → activate when Sydney support lands

### Parallel Team Strategy

After Phase 2:
- Dev A: US1 (Terraform labeling + label_agent.py)
- Dev B: US2 + US3 (billing budget + quota preferences — both Terraform, coordinate on main.tf)
- Dev C: US4 (Python context cache utility — fully independent)
