# Tasks: Quality hardening

**Input**: Design documents from `/specs/004-quality-hardening/`
**Prerequisites**: plan.md, spec.md
**Closes**: #4, #5, #6, #7, #13

**Tests**: Integration tests included — US4 is entirely about tests.
TDD approach: tests written first where applicable.

**Organization**: Tasks grouped by user story. Stories are
sequentially dependent: auth → errors → types → tests → security.

## Format: `[ID] [P?] [Story] Description`

**Execution order**: US1 → US2 → US3 → US4. US5 can parallel US4.

---

## Phase 1: Setup

**Purpose**: Read current code to understand what needs to change

- [x] T001 Read current auth implementations in src/integrations/generic_ui/app.py and src/integrations/headless/handler.py
- [x] T002 [P] Read error handling patterns in src/integrations/generic_ui/app.py, src/integrations/headless/handler.py, and src/connectors/sharepoint/server.py
- [x] T003 [P] Read type signatures in src/workflows/core/session.py, src/evaluation/runner.py, scripts/deploy_agent.py, src/connectors/sharepoint/server.py

**Checkpoint**: Current code patterns understood.

---

## Phase 2: User story 1 — Real token verification (Priority: P1)

**Goal**: Replace placeholder auth with Google OIDC ID token
verification. Closes #4.

**Independent test**: Invalid/expired/missing tokens return 401.
Valid tokens extract user identity.

### Tests for user story 1 (write FIRST)

- [x] T004 [US1] Add test: missing Authorization header returns 401 in tests/integration/test_generic_ui.py
- [x] T005 [P] [US1] Add test: invalid token signature returns 401 in tests/integration/test_generic_ui.py
- [x] T006 [P] [US1] Add test: headless missing token returns 401 in tests/integration/test_headless.py

### Implementation for user story 1

- [x] T007 [US1] Create shared auth module with verify_google_id_token() and verify_service_token(), plus AUTH_DISABLED env var for local dev and optional verify_fn override for testing, in src/integrations/auth.py
- [x] T008 [US1] Update generic_ui _verify_token() to use shared auth.verify_google_id_token() in src/integrations/generic_ui/app.py
- [x] T009 [US1] Update headless _verify_service_token() to use shared auth.verify_service_token() in src/integrations/headless/handler.py
- [x] T010 [US1] Add google-auth to root pyproject.toml dependencies (for google.oauth2.id_token) in pyproject.toml

**Checkpoint**: Auth tests pass. Invalid tokens rejected with 401.

---

## Phase 3: User story 2 — Standardize error handling (Priority: P1)

**Goal**: Unify error response shapes, fix silent fallbacks, bound
module-level dicts. Closes #5.

**Independent test**: All error responses use consistent shape.
Azure token raises on failure. Dicts bounded.

### Tests for user story 2 (write FIRST)

- [x] T011 [US2] Add test: generic_ui error response has status and message keys in tests/integration/test_generic_ui.py
- [x] T012 [P] [US2] Add test: headless error response has status and message keys in tests/integration/test_headless.py
- [x] T013 [P] [US2] Add test: _get_azure_token raises RuntimeError when both methods fail in tests/unit/test_sharepoint.py

### Implementation for user story 2

- [x] T014 [US2] Standardize error responses in generic_ui to use {"status": "error", "message": str} in src/integrations/generic_ui/app.py
- [x] T015 [US2] Standardize error responses in headless to use {"status": "error", "message": str} in src/integrations/headless/handler.py
- [x] T016 [US2] Fix _get_azure_token to raise RuntimeError when both WIF and env var fail in src/connectors/sharepoint/server.py
- [x] T017 [US2] Add max size (1000) with LRU eviction to _task_store in src/integrations/headless/handler.py
- [x] T018 [US2] Add max size (1000) with LRU eviction to _async_results in src/integrations/generic_ui/app.py
- [x] T018a [US2] Add test: _task_store evicts oldest entries when exceeding max size in tests/integration/test_headless.py

**Checkpoint**: Error shapes consistent. Azure token raises. Dicts bounded. Eviction tested.

---

## Phase 4: User story 3 — Type annotations (Priority: P2)

**Goal**: Replace raw dict returns with TypedDict. Closes #6.

**Independent test**: mypy/ruff type checks pass. Public functions
have return annotations.

### Implementation for user story 3

- [x] T019 [US3] Create SessionResult TypedDict (id, user_id, state) and update get_or_create_session return type in src/workflows/core/session.py
- [x] T020 [P] [US3] Create EvalResult TypedDict (test_id, passed, details, input) and update run_evaluation return type in src/evaluation/runner.py
- [x] T021 [P] [US3] Create SiteInfo and ContentItem TypedDicts and update SharePoint tool return types in src/connectors/sharepoint/server.py
- [x] T022 [P] [US3] Add return type annotation to deploy_agent() and export_requirements() in scripts/deploy_agent.py
- [x] T023 [P] [US3] Add -> dict[str, Any] return type to api_get inner function in src/workflows/core/tools.py

**Checkpoint**: All public functions have return type annotations.

---

## Phase 5: User story 4 — Integration tests (Priority: P1)

**Goal**: Add tests for all untested production modules. Closes #7.

**Independent test**: Each module has 2+ tests. No GCP credentials
needed.

### Implementation for user story 4

- [x] T024 [US4] Create Generic UI integration tests: auth rejection, session creation, 404 for unknown session in tests/integration/test_generic_ui.py
- [x] T025 [P] [US4] Create Headless integration tests: auth rejection, sync invoke, async returns pending, 404 for unknown task in tests/integration/test_headless.py
- [x] T026 [P] [US4] Create common.py unit tests: lazy env var loading, agent_resource_name format in tests/unit/test_common.py
- [x] T027 [P] [US4] Create model_armor_check unit tests: dry-run returns 0, config loading from env vars in tests/unit/test_model_armor_check.py
- [x] T028 [US4] Run full test suite and verify all tests pass including new ones

**Checkpoint**: 160+ tests passing. Every production module covered.

---

## Phase 6: User story 5 — Security infrastructure (Priority: P3)

**Goal**: Add Terraform modules for audit logging, VPC-SC, CMEK.
Closes #13. Can run in parallel with Phase 5.

### Implementation for user story 5

- [x] T029 [US5] Add security-specific log sink to observability module filtering agent registration and IAM events in terraform/modules/observability/main.tf
- [x] T030 [P] [US5] Create VPC-SC module with access context manager perimeter and access level in terraform/modules/vpc-sc/main.tf
- [x] T031 [P] [US5] Create KMS module with keyring and crypto key for CMEK in terraform/modules/kms/main.tf
- [x] T032 [US5] Wire new modules (vpc-sc, kms) into dev environment root module in terraform/environments/dev/main.tf
- [x] T033 [US5] Add Cloud Armor security policy for rate limiting on MCP Cloud Run service in terraform/modules/pattern-c-external/main.tf
- [x] T034 [US5] Update security documentation "what is not covered" section in docs/technical-overview/08-security.md
- [x] T035 [US5] Run terraform fmt and terraform validate on all modules
- [x] T035a [US5] Update test_terraform_validate.py parametrize list to include vpc-sc and kms module names in tests/integration/test_terraform_validate.py

**Checkpoint**: New TF modules validate. Security docs updated.

---

## Phase 7: Polish

- [x] T036 Run ruff check and ruff format on all changed files
- [x] T037 Run pattern verifier to confirm no regressions
- [x] T038 Run full test suite (target 160+ tests all green)
- [x] T039 Commit and push to branch
- [x] T040 Create PR closing issues #4, #5, #6, #7, #13

---

## Dependencies and execution order

```
Phase 1: Read code
    ↓
Phase 2: US1 Auth (#4)
    ↓ (changes API surface)
Phase 3: US2 Errors (#5)
    ↓ (changes response shapes)
Phase 4: US3 Types (#6)
    ↓ (annotates new shapes)
Phase 5: US4 Tests (#7)  ←── Phase 6: US5 Security (#13)
    ↓                              ↓
Phase 7: Polish (parallel merge)
```

Phases 5 and 6 can run in parallel — tests validate Python code
while security adds Terraform modules (no file overlap).

---

## Implementation strategy

### MVP (US1 + US2)

Auth and error handling are the highest-impact fixes. Together
they address auth_consistency (58% → >80%) and error_consistency
(68.5% → >80%) — the two lowest subjective scores.

### Incremental delivery

1. Auth (#4) → immediate security improvement
2. Errors (#5) → consistent API surface
3. Types (#6) → developer experience + type safety
4. Tests (#7) → coverage + confidence
5. Security (#13) → production readiness

---

## Notes

- US1-US3 are sequential (each depends on previous)
- US4 and US5 can run in parallel
- Tests use FastAPI TestClient (no live server needed)
- google-auth library needed for OIDC verification
- TypedDict chosen over dataclass (no runtime overhead)
- Terraform modules must pass terraform validate
- Target: desloppify strict 85+ (from 78.9)
