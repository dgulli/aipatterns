# Branch: 027-finops-cost-attribution

## What this branch introduces

FinOps guardrails for the AI platform: standard resource labeling to enable cost attribution in Cloud Billing, billing budget alerts, Vertex AI quota preferences, and a context caching utility ready for activation when `australia-southeast1` gains regional support.

### Why this exists

Without resource labels, Cloud Billing exports show an opaque total cost with no way to attribute spend by team, environment, cost centre, or business unit. This branch adds the `finops-guardrails` Terraform module, patches `pattern-c-external` to propagate labels to Cloud Run, and adds `scripts/label_agent.py` to apply labels to Reasoning Engines (which have an SDK gap — labels must be set via REST API PATCH post-deploy).

---

## Architecture

### Before

```mermaid
flowchart LR
    AGENT["Reasoning Engine\n(no labels)"]
    MCP["Cloud Run MCP\n(no labels)"]
    BILLING["Cloud Billing\n(no attribution)"]

    AGENT & MCP --> BILLING
    BILLING -->|"opaque total cost"| TEAM["Platform Team"]
```

### After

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

## Files changed

| File | Change |
|------|--------|
| `terraform/modules/finops-guardrails/main.tf` | NEW — API enablement, label locals, billing budget, quota preferences, monitoring alerts |
| `terraform/modules/finops-guardrails/variables.tf` | NEW — all module input variables |
| `terraform/modules/finops-guardrails/outputs.tf` | NEW — `standard_labels` output |
| `terraform/modules/finops-guardrails/README.md` | NEW — module documentation |
| `terraform/modules/pattern-c-external/main.tf` | MODIFIED — added `labels` variable, applied to Cloud Run `template` block |
| `terraform/environments/dev/main.tf` | MODIFIED — wired `finops_guardrails` module |
| `terraform/environments/dev/variables.tf` | MODIFIED — added `billing_account_id`, `quota_notification_email` |
| `terraform/environments/staging/main.tf` | MODIFIED — wired `finops_guardrails` module |
| `terraform/environments/staging/variables.tf` | MODIFIED — added `billing_account_id`, `quota_notification_email` |
| `terraform/modules/iam/main.tf` | MODIFIED — added `roles/cloudquotas.admin` grant to `ci-pipeline-sa` |
| `scripts/label_agent.py` | NEW — CLI to PATCH labels onto Reasoning Engines via REST API |
| `src/finops/__init__.py` | NEW — finops Python sub-package |
| `src/finops/context_cache.py` | NEW — `ContextCacheManager` with full CRUD lifecycle |
| `tests/unit/test_label_agent.py` | NEW — unit tests for label_agent.py |
| `tests/unit/test_context_cache.py` | NEW — unit tests for ContextCacheManager |
| `tests/integration/test_finops_labels.py` | NEW — terraform validate integration test |
| `tests/integration/test_finops_budget.py` | NEW — billing budget plan integration test |
| `tests/integration/test_finops_quotas.py` | NEW — quota preferences plan integration test |
| `docs/technical-overview/11-finops.md` | NEW — FinOps architecture chapter |
| `docs/technical-overview/README.md` | MODIFIED — added chapter 11 row |
| `specs/027-finops-cost-attribution/` | NEW — spec, plan, research, data-model, quickstart, tasks |

---

## Verification steps

### 1. Run unit tests

```bash
uv run pytest tests/unit/test_label_agent.py tests/unit/test_context_cache.py -v
```

Expected: all tests pass.

### 2. Run integration tests (requires `terraform` CLI)

```bash
uv run pytest tests/integration/test_finops_labels.py tests/integration/test_finops_budget.py tests/integration/test_finops_quotas.py -v
```

Expected: tests marked `skip_no_terraform` are skipped if `terraform` is not installed; otherwise all pass.

### 3. Check lint and formatting

```bash
uv run ruff check src/finops/ scripts/label_agent.py
uv run ruff format --check src/finops/ scripts/label_agent.py
```

### 4. Terraform validate (local)

```bash
cd terraform/modules/finops-guardrails
terraform init -backend=false && terraform validate
```

### 5. Verify Cloud Run labels after apply

```bash
gcloud run services describe sharepoint-mcp-server \
  --region us-central1 \
  --format="value(spec.template.metadata.labels)"
```

Expected output includes `team=ai-platform environment=dev`.

### 6. Verify Reasoning Engine labels after label_agent.py

```bash
uv run python scripts/label_agent.py \
  --agent-id REASONING_ENGINE_ID \
  --project PROJECT_ID \
  --region us-central1 \
  --team ai-platform \
  --environment dev \
  --cost-center CC-1001 \
  --business-unit engineering

gcloud ai reasoning-engines describe REASONING_ENGINE_ID \
  --region us-central1 \
  --format="value(labels)"
```

### 7. Verify quota preferences

```bash
gcloud quotas preferences list \
  --project=PROJECT_ID \
  --service=aiplatform.googleapis.com
```

Preferences show as `PENDING` until Google approves.
