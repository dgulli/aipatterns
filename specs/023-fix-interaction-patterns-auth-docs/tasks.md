# Tasks: Fix interaction patterns auth documentation (023)

**Input**: Design documents from `/specs/023-fix-interaction-patterns-auth-docs/`
**Prerequisites**: spec.md ✅, plan.md ✅, research.md ✅

No data-model or contracts — this is a documentation fix and unit test addition.
TDD applies to US2: write tests first, confirm they pass against the existing correct implementation.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to

---

## Phase 1: Setup

**Purpose**: Confirm current state of affected files before editing.

- [X] T001 Read `src/integrations/auth.py` in full to have accurate function signatures and behaviour in context before writing docs or tests
- [X] T002 [P] Read the current "Auth dependency chain" section of `docs/technical-overview/06-interaction-patterns.md` to identify every sentence that needs changing

**Checkpoint**: All stale content identified — proceed to US phases

---

## Phase 2: User Story 1 — Developer reads ch06 and gets accurate auth picture (Priority: P1) 🎯 MVP

**Goal**: Rewrite the auth dependency chain section so every claim about the code is true.

**Independent Test**: `grep -i "placeholder\|non-production\|TODO" docs/technical-overview/06-interaction-patterns.md` returns empty AND `grep "verify_google_id_token\|AUTH_DISABLED\|AUTH_AUDIENCE" docs/technical-overview/06-interaction-patterns.md` returns matches.

### Implementation for User Story 1

- [X] T003 [US1] Rewrite the "Auth dependency chain" section in `docs/technical-overview/06-interaction-patterns.md`:
  - Remove all uses of "placeholder", "non-production", and "TODO" language
  - Change function names from `_verify_token()` / `_verify_service_token()` (private, inline) to `verify_google_id_token` / `verify_service_token` (imported from shared module)
  - Add a sentence explaining both functions are imported from `src/integrations/auth.py` — not defined inline in each app
  - Replace "only checks structural validity" with accurate description: verifies RS256 signature, expiry, and issuer via `google.oauth2.id_token.verify_oauth2_token()`
  - Remove "Firebase Auth ID token verification or Google IAP JWT validation" as future replacements — the current implementation IS the real implementation
  - Add a `AUTH_DISABLED=1` paragraph: local dev escape hatch, never set in staging or production
  - Add a `AUTH_AUDIENCE` paragraph: defaults to `CLOUD_RUN_SERVICE_URL`; controls the expected audience in `verify_oauth2_token()`
  - Add a "Production action" callout: when `AUTH_AUDIENCE` is unset, audience validation is skipped and a warning is logged — set it to the Cloud Run service URL before going live
  - Keep the `Depends()` wiring explanation — it is still accurate

**Checkpoint**: US1 complete — section no longer misleads readers about production readiness

---

## Phase 3: User Story 2 — Developer modifies auth and tests catch regressions (Priority: P2)

**Goal**: Write a unit test suite for `src.integrations.auth` that covers all key failure modes. Tests should pass against the existing correct implementation (TDD: write tests, confirm pass).

**Independent Test**: `uv run pytest tests/unit/test_integrations_auth.py -v` exits 0 with 9 passing tests.

### Tests for User Story 2

- [X] T004 [US2] Create `tests/unit/test_integrations_auth.py` with `TestVerifyGoogleIdToken` class containing these 6 tests, each mocking `google.oauth2.id_token.verify_oauth2_token` via `unittest.mock.patch("google.oauth2.id_token.verify_oauth2_token")` and using `monkeypatch` (or `os.environ`+teardown) for env vars:
  - `test_auth_disabled_returns_dev_token`: set `AUTH_DISABLED=1`, call `verify_google_id_token("Bearer sometoken")`, assert return value is `"dev-mode-token"` and verify_oauth2_token is NOT called
  - `test_missing_bearer_prefix_raises_401`: set `AUTH_DISABLED=0`, call with `""`, expect `HTTPException` with `status_code=401` and detail containing "Missing Bearer"
  - `test_short_token_raises_401`: set `AUTH_DISABLED=0`, call with `"Bearer abc"` (len<20), expect `HTTPException` status 401 detail "Invalid token"
  - `test_valid_token_with_audience_calls_verify`: set `AUTH_DISABLED=0` and `AUTH_AUDIENCE=https://myservice.run.app`, call with a 30-char Bearer token, mock verify_oauth2_token to return None (success), assert it was called with `audience="https://myservice.run.app"`
  - `test_no_audience_skips_audience_arg`: set `AUTH_DISABLED=0` and unset `AUTH_AUDIENCE` and `CLOUD_RUN_SERVICE_URL`, call with a 30-char Bearer token, mock verify_oauth2_token to return None, assert it was called (without audience kwarg or with empty audience)
  - `test_invalid_token_raises_401`: set `AUTH_DISABLED=0`, mock verify_oauth2_token to raise `ValueError("token expired")`, call with valid-length token, expect HTTPException 401 with "Token verification failed" in detail

- [X] T005 [US2] Add `TestVerifyServiceToken` class to `tests/unit/test_integrations_auth.py`:
  - `test_delegates_to_verify_google_id_token`: set `AUTH_DISABLED=0`, call `verify_service_token("")`, expect same HTTPException 401 as calling `verify_google_id_token("")` directly — confirms alias behaviour is stable

- [X] T006 [US2] Add `TestValidateToken` class to `tests/unit/test_integrations_auth.py`:
  - `test_returns_true_when_auth_disabled`: set `AUTH_DISABLED=1`, call `validate_token("anytoken")`, assert `True`
  - `test_returns_false_for_invalid_token`: set `AUTH_DISABLED=0`, mock verify_oauth2_token to raise ValueError, call `validate_token("x" * 30)`, assert `False` — confirms it never raises

- [X] T007 [US2] Run `uv run pytest tests/unit/test_integrations_auth.py -v` and confirm all 9 tests pass; if any fail due to mock path issues, fix the patch target to match the actual import in `src/integrations/auth.py` (the import is `from google.oauth2 import id_token` inside a try block — patch as `google.oauth2.id_token.verify_oauth2_token`)

**Checkpoint**: All 9 unit tests pass — auth module has regression coverage

---

## Phase 4: Polish & Cross-Cutting Concerns

- [X] T008 Create `docs/023-fix-interaction-patterns-auth-docs.md` branch documentation per constitution requirement — cover: (1) what the branch fixes and why (reference issue #56); (2) before/after using a `sequenceDiagram` Mermaid diagram showing the real auth verification flow (Client → endpoint → verify_google_id_token → id_token.verify_oauth2_token → 200 OK or 401); (3) table of files changed; (4) verification steps (`grep` for stale language, `pytest` command)

- [X] T009 Run full verification checks:
  - `grep -i "placeholder\|non-production\|TODO" docs/technical-overview/06-interaction-patterns.md` → expect no output
  - `grep "verify_google_id_token\|AUTH_DISABLED\|AUTH_AUDIENCE" docs/technical-overview/06-interaction-patterns.md` → expect matches
  - `grep -r "_verify_token\|_verify_service_token\|non-production placeholder" docs/technical-overview/` → expect no output (confirm no other chapter has the old stale names)
  - `uv run pytest tests/ -v --tb=short` → expect all tests pass (no regressions)

---

## Dependencies & Execution Order

- **Phase 1 (Setup)**: T001 and T002 can run in parallel; both must complete before US phases
- **Phase 3 (US1)**: Depends on T001+T002; T003 is a single edit task (sequential)
- **Phase 4 (US2)**: Depends on T001 for accurate mock targets; T004, T005, T006 can run in sequence (same file); T007 runs after all three
- **Phase 5 (Polish)**: T008 and T009 run after all US phases; T009 requires T007 complete

### Parallel Opportunities

```bash
# Phase 1 — parallel:
T001: Read src/integrations/auth.py
T002: Read 06-interaction-patterns.md auth section

# Phase 4 — sequential (same file):
T004 → T005 → T006 → T007

# Phase 5 — parallel:
T008: Create branch doc
T009: Run verification (after T007)
```

---

## Implementation Strategy

### MVP (US1 only — docs fix)

1. Phase 1: Setup (T001, T002)
2. Phase 3: Fix docs (T003)
3. VALIDATE: grep checks pass
4. Optionally stop here and ship the docs fix

### Full delivery

1. Setup → US1 (docs) → US2 (tests) → Polish
2. Total: 9 tasks, ~1 hour

---

## Notes

- No code changes to `src/integrations/auth.py` — it is already correct
- Mock target for google-auth: `google.oauth2.id_token.verify_oauth2_token` (the import inside auth.py's try block is `from google.oauth2 import id_token` then calls `id_token.verify_oauth2_token(...)`)
- `AUTH_DISABLED` is read via `os.environ.get()` inside the function — use `monkeypatch.setenv` or `os.environ["AUTH_DISABLED"] = "1"` with cleanup in tests
- Existing `tests/unit/test_auth.py` tests `src.agent_registration.auth.build_registration_url` — a different module; do not modify it
