# Feature specification: Fix interaction patterns auth documentation

**Branch**: `023-fix-interaction-patterns-auth-docs`
**GitHub Issue**: #56
**Date**: 2026-04-27

## Overview

`docs/technical-overview/06-interaction-patterns.md` contains an Auth dependency chain section that describes `src/integrations/auth.py` as a "non-production placeholder" that "only checks structural validity." This is false. The module uses `google.oauth2.id_token.verify_oauth2_token()` for real OIDC token verification.

Additionally, no unit tests exist for `src/integrations/auth.py`. The existing `tests/unit/test_auth.py` tests an entirely different module (`src.agent_registration.auth`). The integration tests bypass auth with `AUTH_DISABLED=1`.

This branch fixes both gaps: accurate documentation and a unit test suite for the integration auth module.

## Goals

- G1: Remove all inaccurate "placeholder" / "TODO" language from the auth section of ch06
- G2: Document the shared `src/integrations/auth.py` module accurately (real names, real behaviour)
- G3: Document the two env vars (`AUTH_DISABLED`, `AUTH_AUDIENCE`) and their production implications
- G4: Add a dedicated unit test file for `src.integrations.auth` so regressions are caught
- G5: Create branch documentation and confirm `06-interaction-patterns.md` is the only stale chapter

## User Stories

### US1 — Developer reads ch06 and understands the real auth posture (P1)

**As a** developer evaluating AIPatterns for production deployment,
**I want** the auth dependency chain section to describe what the code actually does,
**So that** I can assess the security posture without reading source files.

**Acceptance criteria:**
- Auth section names functions correctly: `verify_google_id_token` (Generic UI), `verify_service_token` (Headless)
- Auth section explains these are imported from a shared `src/integrations/auth.py` module — not inline private functions
- Auth section explains `google.oauth2.id_token.verify_oauth2_token()` is used for real OIDC signature/expiry verification
- `AUTH_DISABLED=1` escape hatch is documented (local dev only)
- `AUTH_AUDIENCE` env var is documented (must be set to Cloud Run service URL in production)
- Production gap is explicitly called out: when `AUTH_AUDIENCE` is unset, audience validation is skipped and a warning is logged — this is the one remaining action before production
- No "placeholder", "non-production", or "TODO" language remains in the section

### US2 — Developer modifies auth module and tests catch regressions (P2)

**As a** developer modifying `src/integrations/auth.py`,
**I want** a unit test suite that covers the module's key paths,
**So that** I know immediately if I break auth behaviour.

**Acceptance criteria:**
- `tests/unit/test_integrations_auth.py` exists
- Tests cover: AUTH_DISABLED bypass, missing Bearer prefix (401), short/invalid token (401), `verify_service_token` delegation, `validate_token` True/False returns
- All tests pass with `uv run pytest tests/unit/test_integrations_auth.py -v`
- Tests mock `google.oauth2.id_token.verify_oauth2_token` — no real network calls
- Tests are meaningful: each tests a real failure mode, not an implementation mirror

## Success criteria

| ID | Criterion | Measurable outcome |
|----|-----------|-------------------|
| SC-001 | No stale language | `grep -i "placeholder\|TODO\|non-production" docs/technical-overview/06-interaction-patterns.md` returns empty |
| SC-002 | Correct function names | `grep "verify_google_id_token\|verify_service_token" docs/technical-overview/06-interaction-patterns.md` returns matches |
| SC-003 | Env vars documented | `grep "AUTH_DISABLED\|AUTH_AUDIENCE" docs/technical-overview/06-interaction-patterns.md` returns matches |
| SC-004 | Production gap documented | Auth section contains explicit audience-not-set warning |
| SC-005 | Unit tests exist and pass | `uv run pytest tests/unit/test_integrations_auth.py -v` exits 0 |

## Out of scope

- Changing any code in `src/integrations/auth.py` (it is already correct)
- Changes to `src/integrations/generic_ui/app.py` or `src/integrations/headless/handler.py`
- Firebase Auth or IAP integration (documented in issue #56 as future work, not this branch)
- Changes to any other `docs/technical-overview/` chapter (only ch06 has the stale auth section)
