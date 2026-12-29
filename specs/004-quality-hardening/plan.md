# Implementation plan: quality hardening

**Branch**: `004-quality-hardening` | **Date**: 2026-04-03 | **Spec**: [spec.md](spec.md)
**Input**: GitHub issues #4, #5, #6, #7, #13

## Summary

Coordinated quality pass addressing the five lowest-scoring
desloppify dimensions. The fixes are ordered by dependency:
auth first (changes API surface), then error handling (changes
response shapes), then types (annotates the new shapes), then
tests (validates everything), then security infra (independent).

## Technical context

**Language/Version**: Python >= 3.11, HCL (Terraform)
**Primary dependencies**: google-auth (OIDC verification),
  google-cloud-aiplatform, FastAPI TestClient
**Testing**: pytest with FastAPI TestClient for integration tests
**Model**: gemini-3-flash-preview

## Constitution check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ | Google OIDC for auth, GCP KMS for CMEK |
| II. Terraform | ✅ | New modules for VPC-SC, KMS, audit logging |
| III. Simplicity | ✅ | TypedDict over dataclass (no runtime overhead) |
| IV. TDD | ✅ | Tests written first per US4 |
| V. Deployability | ✅ | All TF modules validate |
| VI. Python/Bash | ✅ | uv, ruff |
| VII. CI & Testing | ✅ | Tests must pass in CI |
| Model Currency | ✅ | gemini-3-flash-preview |

## Execution order

```
US1: Auth (#4)         ← changes API surface
  ↓
US2: Error handling (#5) ← changes response shapes
  ↓
US3: Type annotations (#6) ← annotates new shapes
  ↓
US4: Integration tests (#7) ← validates everything above
  ↓
US5: Security infra (#13) ← independent Terraform modules
```

US1-US3 are sequential (each builds on the previous). US4 tests
everything. US5 is independent and can run in parallel with US4.

## Files changed

### US1: Auth (#4)

| File | Action |
|------|--------|
| `src/integrations/auth.py` | **Create** — shared OIDC verification |
| `src/integrations/generic_ui/app.py` | Update — use shared auth |
| `src/integrations/headless/handler.py` | Update — use shared auth |

### US2: Error handling (#5)

| File | Action |
|------|--------|
| `src/integrations/generic_ui/app.py` | Update — consistent error shape |
| `src/integrations/headless/handler.py` | Update — consistent error shape, bounded dict |
| `src/connectors/sharepoint/server.py` | Update — raise on token failure |

### US3: Type annotations (#6)

| File | Action |
|------|--------|
| `src/workflows/core/session.py` | Update — SessionResult TypedDict |
| `src/evaluation/runner.py` | Update — EvalResult TypedDict |
| `src/connectors/sharepoint/server.py` | Update — SiteInfo, ContentItem TypedDicts |
| `scripts/deploy_agent.py` | Update — return type annotations |

### US4: Integration tests (#7)

| File | Action |
|------|--------|
| `tests/integration/test_generic_ui.py` | **Create** — FastAPI TestClient tests |
| `tests/integration/test_headless.py` | **Create** — FastAPI TestClient tests |
| `tests/unit/test_common.py` | **Create** — lazy env var tests |
| `tests/unit/test_model_armor_check.py` | **Create** — dry-run mode tests |

### US5: Security infra (#13)

| File | Action |
|------|--------|
| `terraform/modules/observability/main.tf` | Update — security log sink |
| `terraform/modules/vpc-sc/main.tf` | **Create** — VPC-SC perimeter |
| `terraform/modules/kms/main.tf` | **Create** — CMEK keyring + key |
| `terraform/environments/dev/main.tf` | Update — wire new modules |
| `docs/technical-overview/08-security.md` | Update — "not covered" section |
