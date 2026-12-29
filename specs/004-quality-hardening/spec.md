# Feature specification: quality hardening

**Feature Branch**: `004-quality-hardening`
**Created**: 2026-04-03
**Status**: Draft
**Input**: GitHub issues #4, #5, #6, #7, #13

## Scope

Address the five lowest-scoring desloppify dimensions to raise
the strict score from 78.9 to 85+. This combines five issues
into a single coordinated branch because the fixes are
interdependent — auth changes affect error shapes, error shapes
affect type annotations, and tests validate all of the above.

## User scenarios and testing

### User story 1 — Real token verification (Priority: P1)

Closes #4. Replace placeholder auth in both integration modules
with Google OIDC ID token verification.

**Independent test**: Tokens with invalid signatures are rejected
with 401. Expired tokens are rejected. Token audience is validated.

**Acceptance scenarios**:

1. **Given** a request with no Authorization header, **When** sent
   to any endpoint, **Then** 401 is returned.
2. **Given** a request with a valid Google OIDC token, **When** sent
   to Generic UI, **Then** the user identity is extracted from claims.
3. **Given** a request with an expired token, **When** sent,
   **Then** 401 is returned with a clear error message.

---

### User story 2 — Standardize error handling (Priority: P1)

Closes #5. Unify error shapes, fix silent fallbacks, bound
module-level dicts.

**Independent test**: All integration modules return errors with
the same shape. Azure token failure raises instead of returning
empty string. Module-level dicts have size limits.

**Acceptance scenarios**:

1. **Given** an error in any integration endpoint, **When** the
   error response is returned, **Then** it uses
   `{"status": "error", "message": str}`.
2. **Given** Azure token exchange fails AND no env var set,
   **When** `_get_azure_token()` is called, **Then** it raises
   `RuntimeError`.
3. **Given** 1000+ completed tasks in `_task_store`, **When** a
   new task completes, **Then** old entries are evicted.

---

### User story 3 — Type annotations and typed models (Priority: P2)

Closes #6. Replace raw dict returns with TypedDict or dataclass.

**Independent test**: All public functions have return type
annotations. Known dict shapes use TypedDict.

**Acceptance scenarios**:

1. **Given** `get_or_create_session()`, **When** called, **Then**
   returns `SessionResult` (not plain dict).
2. **Given** `run_evaluation()`, **When** called, **Then** returns
   `list[EvalResult]` (not `list[dict]`).

---

### User story 4 — Integration tests for untested modules (Priority: P1)

Closes #7. Add tests for generic_ui, headless, common.py,
sharepoint server, and model_armor_check.

**Independent test**: Each module has at least 2 meaningful tests.
No tests require live GCP credentials.

**Acceptance scenarios**:

1. **Given** the Generic UI FastAPI app, **When** tested with
   TestClient, **Then** auth rejection, session creation, and
   404 cases are covered.
2. **Given** `src/integrations/common.py`, **When** tested,
   **Then** lazy env var loading and resource name construction
   are validated.

---

### User story 5 — Production security hardening (Priority: P3)

Closes #13. Add Terraform modules for audit logging, VPC-SC,
CMEK, and rate limiting.

**Independent test**: `terraform validate` passes on new modules.
Security docs updated.

**Acceptance scenarios**:

1. **Given** the new observability resources, **When** applied,
   **Then** security-specific log sinks capture agent registration
   events.
2. **Given** the VPC-SC module, **When** validated, **Then**
   `terraform validate` passes.

---

## Requirements

### Functional requirements

- **FR-001**: Generic UI and headless MUST verify Google OIDC ID
  tokens with audience validation.
- **FR-002**: A shared `src/integrations/auth.py` MUST centralise
  token verification logic.
- **FR-003**: All error responses MUST use shape
  `{"status": "error", "message": str}`.
- **FR-004**: `_get_azure_token()` MUST raise when both WIF and
  env var methods fail.
- **FR-005**: Module-level dicts (`_task_store`, `_async_results`)
  MUST have a max size (default 1000) with LRU eviction.
- **FR-006**: `get_or_create_session()` MUST return `SessionResult`
  TypedDict.
- **FR-007**: `run_evaluation()` MUST return `list[EvalResult]`
  TypedDict.
- **FR-008**: SharePoint tools MUST return typed `SiteInfo` and
  `ContentItem` TypedDicts.
- **FR-009**: Every untested production module MUST have at least
  2 integration tests.
- **FR-010**: Security audit log sink MUST capture agent
  registration and IAM modification events.
- **FR-011**: VPC-SC perimeter MUST be defined in Terraform.
- **FR-012**: KMS keyring and key MUST be created for CMEK.
- **FR-013**: Rate limiting MUST be documented and implemented
  for at least the MCP server.

### Success criteria

- **SC-001**: desloppify auth_consistency improves to >80%.
- **SC-002**: desloppify error_consistency improves to >80%.
- **SC-003**: desloppify type_safety improves to >80%.
- **SC-004**: desloppify test_strategy improves to >70%.
- **SC-005**: desloppify test_health improves to >60%.
- **SC-006**: desloppify strict score reaches 85+.
- **SC-007**: All 144+ existing tests continue to pass.
- **SC-008**: CI pipeline stays green.
