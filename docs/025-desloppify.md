# Branch: 025-desloppify

**Goal**: Improve code health using desloppify — triage all open holistic review findings and execute the resulting cluster plan.

## What this branch does

Ran a full desloppify triage cycle (observe → reflect → organize → enrich → sense-check → complete) across 48 open holistic review issues. Resolved 21 genuine issues across 5 file-area clusters. Wontfixed 27 issues (14 false-positives, 13 not-worth-it).

---

## Findings summary

| Cluster | Issues | Severity | Summary |
|---------|--------|----------|---------|
| auth-naming | 4 | HIGH | `verify_service_token` was a pure pass-through alias; dead code in ImportError handler |
| headless-api-coherence | 8 | HIGH/MEDIUM | `handle_request` returned untyped dicts, raised HTTPException, used inconsistent field naming |
| dependency-cleanup | 3 | MEDIUM | `google-cloud-modelarmor` in mandatory deps; `register_agent()` in scripts; `SystemExit` in library function |
| sharepoint-hygiene | 2 | MEDIUM | Module-scope env reads; `ImportError` masked by broad `except Exception` |
| session-cleanup | 4 | MEDIUM/LOW | `session.py` orphaned (zero importers); dict triplication; no tests; `list[dict]` instead of `list[TestCase]` |

---

## Before / after per cluster

### auth-naming

**Before**: `auth.py` exported `verify_service_token` as a `verify_google_id_token` alias with no added logic. The `ImportError` handler inside `verify_google_id_token` had a dead `_is_auth_disabled()` check (the function already returns early at line 37 when auth is disabled).

**After**: Removed `verify_service_token`; updated headless handler to use `verify_google_id_token` directly. Simplified `ImportError` handler to raise `HTTPException(503)` directly.

### headless-api-coherence

**Before**: `handle_request` returned `dict[str, Any]` with three different shapes. Raised `HTTPException` (a FastAPI/transport concern) from a core handler. `InvokeRequest.query` field vs `QueryRequest.message` naming inconsistency. `_run_task` stored `traceback.format_exc()` without `error_type`.

**After**: `handle_request` returns `SyncInvokeResponse | AsyncInvokeResponse`. Raises `ValueError` for validation; FastAPI app has `exception_handler(ValueError)` converting to 422 JSON. `InvokeRequest.query` renamed to `message`. `_run_task` stores `error_type` and `str(exc)`.

### dependency-cleanup

**Before**: `google-cloud-modelarmor` in mandatory `[project.dependencies]` despite being CI-only. `register_agent()` and `build_registration_payload()` lived in `scripts/`, not `src/`. `register_agent()` called `raise SystemExit(...)`.

**After**: `google-cloud-modelarmor` moved to `[dependency-groups].security`. `src/agent_registration/register.py` created with both functions. `scripts/register_agent.py` is now a thin CLI wrapper that catches `RuntimeError` and calls `sys.exit(1)`. Library function raises `RuntimeError`.

### sharepoint-hygiene

**Before**: `TENANT_ID` and `CLIENT_ID` set at module scope (read at import time). `ImportError` from missing `azure-identity` masked by broad `except Exception`.

**After**: Replaced with `_get_tenant_id()` and `_get_client_id()` lazy getters. Added `except ImportError` clause before the broad `except` block.

### session-cleanup

**Before**: `session.py` had zero Python importers. Three return paths each built the same `{"id": ..., "user_id": ..., "state": ...}` dict. No unit tests for fallback logic. `run_evaluation(test_cases: list[dict])` instead of `list[TestCase]`.

**After**: Extracted `_session_result()` helper. Added `tests/unit/test_session.py` with 4 tests covering new/existing/fallback paths. `run_evaluation` annotated with `list[TestCase]` (TypedDict already existed in `runner.py`).

---

## Files changed

| File | Change |
|------|--------|
| `src/integrations/auth.py` | Removed `verify_service_token`; simplified dead `ImportError` branch |
| `src/integrations/headless/handler.py` | Typed return, ValueError, rename query→message, error_type in _run_task |
| `src/integrations/models.py` | `InvokeRequest.query` → `message`; `TaskStatusResponse.error_type` added |
| `src/connectors/sharepoint/server.py` | Lazy env getters; split ImportError from broad except |
| `src/agent_registration/register.py` | New file: `register_agent()` and `build_registration_payload()` |
| `src/workflows/core/session.py` | Extracted `_session_result()` helper |
| `src/evaluation/runner.py` | `run_evaluation` parameter `list[dict]` → `list[TestCase]` |
| `pyproject.toml` | `google-cloud-modelarmor` to `[dependency-groups].security` |
| `scripts/register_agent.py` | Thin CLI wrapper; `RuntimeError` catch + `sys.exit(1)` |
| `tests/unit/test_session.py` | New: 4 tests covering session create/get/fallback paths |
| `tests/unit/test_integrations_auth.py` | Removed `TestVerifyServiceToken` class |
| `tests/integration/test_headless.py` | Updated field name `query` → `message`; `verify_google_id_token` |

---

## Score

| Metric | Before | After |
|--------|--------|-------|
| Strict | 74.6 | 75.5 |
| Objective | 77.8 | 81.4 |
| Verified | 77.8 | 81.4 |

---

## Verification

```bash
# No verify_service_token in src/ or tests/
grep -rn verify_service_token src/ tests/

# handle_request typed return
grep "SyncInvokeResponse | AsyncInvokeResponse" src/integrations/headless/handler.py

# InvokeRequest uses message not query
grep "message:" src/integrations/models.py

# modelarmor in optional group
grep -A3 "\[dependency-groups\]" pyproject.toml

# register.py in src/
ls src/agent_registration/register.py

# session helper extracted
grep "_session_result" src/workflows/core/session.py

# all tests pass
uv run pytest tests/ -q
```
