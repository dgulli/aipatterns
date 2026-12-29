# Feature specification: integration layer refactor

**Feature Branch**: `005-integration-layer-refactor`
**Created**: 2026-04-08
**Status**: Draft
**Input**: GitHub issues #17, #18, #19, #20, #21, #22

## Scope

Refactor the integration layer (~820 LOC across 6 files) to fix
the 6 desloppify dimensions below 70%. All issues touch the same
files, so they are bundled into one PR to avoid merge conflicts.

## User stories

### US1 — Shared API models (Priority: P1) — #19

Create shared Pydantic models used by both generic_ui and headless.
Eliminate the protocol mismatch between siblings.

**Acceptance**: Both modules import from `src/integrations/models.py`.
No raw dict inputs in public functions.

---

### US2 — Design coherence (Priority: P1) — #21

Wire orphaned files, split handle_request() into single-responsibility
helpers, consolidate registration logic.

**Acceptance**: Zero orphaned production files. handle_request()
delegates to helpers. session.py imported by integration modules.

---

### US3 — Type safety (Priority: P2) — #22

Annotate all functions with precise types. Replace Any returns with
concrete types or TypedDicts.

**Acceptance**: Zero functions returning bare Any. All TypedDicts
for known dict shapes.

---

### US4 — Error consistency (Priority: P2) — #20

Single error strategy per layer. Background tasks preserve
tracebacks.

**Acceptance**: Background tasks log traceback via
logger.exception(). No exception stringification without context.

---

### US5 — Real auth (Priority: P1) — #18

Implement real JWT/OIDC verification with audience validation.
Unify auth paths.

**Acceptance**: AUTH_AUDIENCE validated. Expired tokens rejected.
Single auth path per entry point.

---

### US6 — Behavioral tests (Priority: P1) — #17

Write behavioral integration tests with mocked agents for
generic_ui, headless, and evaluation runner.

**Acceptance**: 4+ behavioral tests per module. Tests mock Vertex AI
client. Tests verify response bodies not just status codes.

## Requirements

- **FR-001**: Shared `src/integrations/models.py` with Pydantic
  request/response models.
- **FR-002**: handle_request() split into authenticate, get_session,
  query_agent helpers.
- **FR-003**: session.py and deregister.py wired into production code.
- **FR-004**: All public functions have precise return types.
- **FR-005**: Background tasks use logger.exception() with traceback.
- **FR-006**: AUTH_AUDIENCE set and validated.
- **FR-007**: 4+ behavioral tests per integration module.
- **FR-008**: All 166+ existing tests continue to pass.

## Success criteria

- **SC-001**: desloppify api_coherence >70%.
- **SC-002**: desloppify design_coherence >70%.
- **SC-003**: desloppify type_safety >70%.
- **SC-004**: desloppify error_consistency >70%.
- **SC-005**: desloppify auth_consistency >65%.
- **SC-006**: desloppify test_strategy >65%.
- **SC-007**: All dimensions at 70%+ (or within 2 points).
