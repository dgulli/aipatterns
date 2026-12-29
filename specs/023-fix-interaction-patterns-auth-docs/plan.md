# Implementation Plan: Fix interaction patterns auth documentation

**Branch**: `023-fix-interaction-patterns-auth-docs` | **Date**: 2026-04-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/023-fix-interaction-patterns-auth-docs/spec.md`

## Summary

Fix the auth dependency chain section of `docs/technical-overview/06-interaction-patterns.md`, which incorrectly describes `src/integrations/auth.py` as a non-production placeholder. Add dedicated unit tests for the module. No code changes to `auth.py` itself — it is already correct.

## Technical Context

**Language/Version**: Python 3.11 (tests), Markdown (docs)
**Primary Dependencies**: `pytest`, `unittest.mock`, `google-auth` (mocked in tests)
**Storage**: N/A
**Testing**: pytest — `tests/unit/test_integrations_auth.py` (new)
**Target Platform**: Documentation rendered in GitHub; tests run in CI via `ci.yml`
**Project Type**: Documentation fix + unit test addition
**Performance Goals**: N/A
**Constraints**: Tests MUST NOT make real network calls; MUST mock `google.oauth2.id_token.verify_oauth2_token`
**Scale/Scope**: 2 files changed (docs + tests), 1 file created (branch doc)

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ Pass | No infrastructure changes |
| II. Terraform | ✅ Pass | No Terraform changes |
| III. Simplicity | ✅ Pass | Only what the issue requires: docs fix + tests |
| IV. TDD | ✅ Pass | Tests for `src.integrations.auth` written before verifying coverage |
| V. Deployability | ✅ Pass | No deploy changes |
| VI. Python/Bash | ✅ Pass | pytest + ruff standards apply |
| VII. CI & Testing | ✅ Pass | New tests run in `ci.yml` test job; no workflow changes needed |
| Branch docs | ✅ Required | `docs/023-fix-interaction-patterns-auth-docs.md` must be created |
| Tech overview | ✅ Required | `06-interaction-patterns.md` IS the stale chapter — covered by US1 |
| Diagrams | ✅ Pass | Branch doc will use Mermaid for before/after if applicable |

## Project Structure

### Documentation (this feature)

```text
specs/023-fix-interaction-patterns-auth-docs/
├── plan.md              # This file
├── spec.md              # Feature spec
├── research.md          # Phase 0 output
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Files changed/created

```text
docs/technical-overview/06-interaction-patterns.md   # EDIT — rewrite auth section
tests/unit/test_integrations_auth.py                 # NEW — unit tests for src.integrations.auth
docs/023-fix-interaction-patterns-auth-docs.md       # NEW — branch documentation (constitution)
```

### Files NOT changed

```text
src/integrations/auth.py           # Already correct — no changes
src/integrations/generic_ui/app.py # No changes needed
src/integrations/headless/handler.py # No changes needed
tests/unit/test_auth.py            # Tests src.agent_registration.auth — separate module, untouched
```

## Phase 0: Research — COMPLETE

See `research.md`. All clarifications resolved:
- R1: auth.py is a real OIDC verifier (no placeholders)
- R2: docs were last updated before auth.py was written
- R3: exact corrections needed for ch06
- R4: unit test strategy — mock `google.oauth2.id_token`, 9 meaningful test cases
- R5: no contract test needed (library function, not external HTTP API)

## Phase 1: Design

### No data model

No entities or state transitions — this is a documentation and test addition.

### No contracts

`src/integrations/auth.py` is not an external-facing HTTP API; it is a FastAPI dependency. Contract tests apply to external HTTP APIs (per constitution). Unit tests are the correct layer.

### Quickstart / verification

```bash
# Verify tests pass
uv run pytest tests/unit/test_integrations_auth.py -v

# Verify no stale language in docs
grep -i "placeholder\|non-production" docs/technical-overview/06-interaction-patterns.md

# Verify correct function names appear
grep "verify_google_id_token\|AUTH_DISABLED\|AUTH_AUDIENCE" docs/technical-overview/06-interaction-patterns.md

# Run full test suite to confirm no regressions
uv run pytest tests/ -v --tb=short
```

### Auth section outline (ch06 replacement)

The rewritten "Auth dependency chain" section must cover:

1. **Shared module**: Both apps import from `src/integrations/auth.py` — not inline private functions
2. **`verify_google_id_token`**: FastAPI `Header` dependency; real OIDC verification via `google.oauth2.id_token.verify_oauth2_token()`; checks signature, expiry, issuer
3. **`verify_service_token`**: Same logic, named separately for the headless handler
4. **`validate_token`**: Non-FastAPI helper for direct (serverless) callers
5. **`AUTH_DISABLED=1`**: Local dev escape hatch; never set in staging/production
6. **`AUTH_AUDIENCE`**: Defaults to `CLOUD_RUN_SERVICE_URL`; **must be set explicitly in production** — when unset, audience validation is skipped and a warning is logged
7. **Production action**: Set `AUTH_AUDIENCE` to the Cloud Run service URL before going live

### Unit test file outline (`tests/unit/test_integrations_auth.py`)

```python
# Mock target: google.oauth2.id_token.verify_oauth2_token (inside auth module's try block)
# Env management: use monkeypatch or os.environ manipulation + teardown

class TestVerifyGoogleIdToken:
    test_auth_disabled_returns_dev_token       # AUTH_DISABLED=1
    test_missing_bearer_prefix_raises_401      # no "Bearer " prefix
    test_short_token_raises_401                # len(token) < 20
    test_valid_token_with_audience_calls_verify  # happy path, mocked verify passes
    test_no_audience_logs_warning_and_passes   # AUTH_AUDIENCE unset
    test_invalid_token_raises_401              # mocked verify raises ValueError

class TestVerifyServiceToken:
    test_delegates_to_verify_google_id_token   # same 401 on empty header

class TestValidateToken:
    test_returns_true_for_valid_token          # AUTH_DISABLED=1 path
    test_returns_false_for_invalid_token       # verify raises → returns False
```
