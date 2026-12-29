# Tasks: integration layer refactor

**Input**: Design documents from `/specs/005-integration-layer-refactor/`
**Closes**: #17, #18, #19, #20, #21, #22

**Tests**: Behavioral tests in US6 (last phase — everything else
changes the API surface first).

**Execution order**: Strictly sequential. Each US builds on the
previous: models → structure → types → errors → auth → tests.

## Format: `[ID] [P?] [Story] Description`

---

## Phase 1: Setup

**Purpose**: Read current code to understand what needs to change

- [x] T001 Read src/integrations/generic_ui/app.py, headless/handler.py, auth.py, common.py to understand current shapes
- [x] T002 [P] Read src/agent_registration/deregister.py, src/workflows/core/session.py to understand orphan status

**Checkpoint**: Current integration layer understood.

---

## Phase 2: US1 — Shared Pydantic models (#19, api_coherence 58%)

**Goal**: Create shared models used by both generic_ui and headless.
Eliminate protocol mismatch.

- [x] T003 [US1] Create src/integrations/models.py with shared Pydantic models: SessionRequest, SessionResponse, QueryRequest, QueryResponse, InvokeRequest, InvokeResponse, TaskStatusResponse, ErrorResponse
- [x] T004 [US1] Update generic_ui/app.py to import request/response models from models.py, removing inline model definitions in src/integrations/generic_ui/app.py
- [x] T005 [US1] Update headless/handler.py to import request/response models from models.py, removing inline model definitions (SyncInvokeResponse, AsyncInvokeResponse, ErrorResponse etc.) in src/integrations/headless/handler.py
- [x] T006 [US1] Align field names: both modules use "response" for agent answer, "message" for errors, "session_id" and "task_id" consistently in src/integrations/models.py
- [x] T007 [US1] Update handle_request() to accept typed model instead of raw dict in src/integrations/headless/handler.py
- [x] T008 [US1] Run ruff + tests to verify no regressions

**Checkpoint**: Both modules import from shared models.py. No raw
dict inputs in public functions. All 166 tests pass.

---

## Phase 3: US2 — Design coherence (#21, design_coherence 65%)

**Goal**: Wire orphaned files, split handle_request(), consolidate
registration.

- [x] T009 [US2] Split handle_request() into _authenticate(), _get_or_create_session(), _query_agent() helpers in src/integrations/headless/handler.py
- [x] T010 [US2] Import and use session.py get_or_create_session() from integration modules instead of inline session logic in src/integrations/generic_ui/app.py and src/integrations/headless/handler.py
- [x] T011 [US2] Create scripts/deregister_agent.py CLI script that imports from src/agent_registration/deregister.py (wires the orphaned file)
- [x] T012 [P] [US2] Update scripts/register_agent.py to import registration logic from src/agent_registration/auth.py (consolidate registration in one place)
- [x] T013 [US2] Run ruff + tests to verify

**Checkpoint**: Zero orphaned files. handle_request() delegates to
single-responsibility helpers. session.py used by integration modules.

---

## Phase 4: US3 — Type safety (#22, type_safety 68.5%)

**Goal**: Precise types everywhere. No Any returns.

- [x] T014 [US3] Add TYPE_CHECKING import and precise return type to get_agent() in src/integrations/common.py
- [x] T015 [P] [US3] Add EvalCriteria and TestCase TypedDicts, update load_test_cases and evaluate_response signatures in src/evaluation/criteria.py and src/evaluation/runner.py
- [x] T016 [P] [US3] Add HandleRequestResult TypedDict for handle_request() return in src/integrations/headless/handler.py
- [x] T017 [P] [US3] Add return type annotations to all internal helper functions (_authenticate, _get_or_create_session, _query_agent, _store_task, _store_result) across integration modules
- [x] T018 [US3] Run ruff + tests to verify

**Checkpoint**: Zero functions returning bare Any. All known dict
shapes have TypedDicts.

---

## Phase 5: US4 — Error consistency (#20, error_consistency 64%)

**Goal**: Single error strategy per layer. Tracebacks preserved.

- [x] T019 [US4] Update _run_task() in headless to use logger.exception() and store traceback in error dict in src/integrations/headless/handler.py
- [x] T020 [P] [US4] Update _run_query_background() in generic_ui to use logger.exception() and store traceback in src/integrations/generic_ui/app.py
- [x] T021 [US4] Ensure all FastAPI endpoints raise HTTPException for errors (not return error dicts) in both integration modules
- [x] T022 [US4] Run ruff + tests to verify

**Checkpoint**: Background tasks preserve tracebacks. Endpoints
raise HTTPException. No exception stringification.

---

## Phase 6: US5 — Real auth (#18, auth_consistency 52%)

**Goal**: Real JWT verification with audience. Single auth path.

- [x] T023 [US5] Set AUTH_AUDIENCE from CLOUD_RUN_SERVICE_URL or explicit env var, reject tokens with wrong audience in src/integrations/auth.py
- [x] T024 [US5] Remove handle_request() inline auth — callers must validate before calling in src/integrations/headless/handler.py
- [x] T025 [US5] Fix validate_token() contract: always return bool (catch exceptions internally, return False on failure) in src/integrations/auth.py
- [x] T026 [US5] Run ruff + tests to verify

**Checkpoint**: AUTH_AUDIENCE validated. Single auth path per entry
point. validate_token() has clean bool contract.

---

## Phase 7: US6 — Behavioral tests (#17, test_strategy 48%)

**Goal**: Real behavioral tests with mocked agents.

- [x] T027 [US6] Create mock agent fixture that returns controllable responses for FastAPI TestClient tests in tests/conftest.py
- [x] T028 [US6] Rewrite test_generic_ui.py with behavioral tests: session lifecycle, query flow, async mode, error response shape, auth rejection in tests/integration/test_generic_ui.py
- [x] T029 [P] [US6] Rewrite test_headless.py with behavioral tests: sync invoke, async lifecycle (pending → complete), error response, auth rejection, eviction in tests/integration/test_headless.py
- [x] T030 [P] [US6] Add evaluation runner behavioral tests: run_evaluation with mock query fn, handle timeouts, malformed YAML in tests/unit/test_runner.py
- [x] T031 [US6] Run full test suite — target 180+ tests all passing

**Checkpoint**: 4+ behavioral tests per module. Tests mock agent.
Response bodies verified. 180+ tests total.

---

## Phase 8: Polish

- [x] T032 Run ruff check + format on all changed files
- [x] T033 Run pattern verifier
- [x] T034 Run terraform fmt (if any TF files touched)
- [x] T035 Commit and push
- [x] T036 Create PR closing #17, #18, #19, #20, #21, #22

---

## Dependencies

```
Phase 1: Read code
  ↓
Phase 2: US1 Shared models (#19)
  ↓ (defines shapes everything else uses)
Phase 3: US2 Design (#21)
  ↓ (restructures functions)
Phase 4: US3 Types (#22)
  ↓ (annotates stable shapes)
Phase 5: US4 Errors (#20)
  ↓ (standardizes on stable code)
Phase 6: US5 Auth (#18)
  ↓ (real verification on stable surface)
Phase 7: US6 Tests (#17)
  ↓ (tests final API)
Phase 8: Polish
```

Strictly sequential — each phase changes files the next phase
depends on. No parallel phases.

---

## Notes

- Tests go LAST (not TDD) because we're refactoring, not building
  new features. Writing tests against code about to be restructured
  is wasted effort.
- Each phase has a "run ruff + tests" checkpoint to catch regressions
  before building on top.
- Target: all 6 dimensions at 70%+ after desloppify re-review.
