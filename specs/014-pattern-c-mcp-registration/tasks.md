# Tasks: Pattern C MCP Server — Agent Registry Registration

**Input**: Design documents from `specs/014-pattern-c-mcp-registration/`  
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

**TDD note**: US3 (registration script) requires a contract test written RED before implementation.
Constitution §IV is non-negotiable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to
- All paths are from repository root

---

## Phase 1: Setup

**Purpose**: No new project infrastructure needed — this feature extends existing modules and
scripts. Phase 1 creates only the documentation prerequisite needed before the FSI region
guidance can be woven into later tasks.

- [X] T001 Update `specs/014-pattern-c-mcp-registration/contracts/agent_registry_api.md` to add the FSI locations table and data-residency warning from `research.md §R2` (inline reference for implementers)

---

## Phase 2: Foundational — Contract Test (RED, TDD §IV NON-NEGOTIABLE)

**Purpose**: Write and confirm the contract test FAILS before any implementation. This phase
MUST complete before Phase 5 (US3) implementation begins.

**⚠️ CRITICAL**: The contract test must be run and confirmed failing (RED) before any script
code is written. Do NOT proceed to Phase 5 until this is verified.

- [X] T002 Write contract test `tests/contract/test_mcp_server_registration_api.py` covering all 10 criteria from `contracts/agent_registry_api.md`: URL shape, `v1alpha` version, `mcpServerSpec.type` present, `interfaces` non-empty, `protocolBinding` defaults to `HTTP_JSON`, `displayName` ≤ 63 chars, payload JSON-serializable — tests must FAIL before implementation exists
- [X] T003 Run `uv run pytest tests/contract/test_mcp_server_registration_api.py -v` and confirm ALL tests fail with `ImportError` or `ModuleNotFoundError` (RED state verified)

**Checkpoint**: Contract tests confirmed RED. Implementation can now proceed.

---

## Phase 3: US1 — Enable Agent Registry API (P1)

**Goal**: `agentregistry.googleapis.com` enabled in dev and staging via Terraform.

**Independent test**: `terraform validate` passes on both environments; `terraform plan` shows
the new `google_project_service` resource.

- [X] T004 [P] [US1] Add `google_project_service "agent_registry"` resource for `agentregistry.googleapis.com` to `terraform/environments/dev/main.tf` (after the existing `google_project_service.compute` block)
- [X] T005 [P] [US1] Add `google_project_service "agent_registry"` resource for `agentregistry.googleapis.com` to `terraform/environments/staging/main.tf` (same pattern as dev)
- [X] T006 [US1] Run `terraform validate` on `terraform/environments/dev` and `terraform/environments/staging` and confirm both pass

**Checkpoint**: US1 complete — API enablement Terraform code is valid.

---

## Phase 4: US2 — IAM Grant for CI Pipeline (P1)

**Goal**: `ci-pipeline-sa` has `roles/agentregistry.editor` via Terraform.

**Independent test**: `terraform validate` passes on `terraform/modules/iam`; `terraform plan`
shows the new IAM binding.

- [X] T007 [US2] Add `google_project_iam_member "ci_agent_registry_editor"` binding (`roles/agentregistry.editor` on `ci-pipeline-sa`) to `terraform/modules/iam/main.tf` (after the existing `ci_run_admin` binding block)
- [X] T008 [US2] Run `terraform validate` on `terraform/modules/iam` and confirm it passes

**Checkpoint**: US2 complete — IAM grant Terraform code is valid.

---

## Phase 5: US3 — Registration Script (P1, TDD GREEN)

**Goal**: `scripts/register_mcp_server.py` registers a Pattern C MCP server in Agent Registry.

**Independent test**: `uv run pytest tests/contract/test_mcp_server_registration_api.py -v`
passes green; `uv run python scripts/register_mcp_server.py --help` exits 0.

### Implementation for User Story 3

- [X] T009 [US3] Create `scripts/register_mcp_server.py` with `build_registration_payload()` and `build_registration_url()` pure helper functions matching the contract in `contracts/agent_registry_api.md` — payload must contain `mcpServerSpec: {type: "NO_SPEC"}` and `interfaces: [{protocolBinding: "HTTP_JSON", url: ...}]`; URL must be `https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/services`; add inline comment noting `v1alpha` Public Preview status and issue #42 for FSI location guidance
- [X] T010 [US3] Add `register_mcp_server()` function to `scripts/register_mcp_server.py` using `src/agent_registration/auth.get_auth_token()` for Bearer auth and `httpx.post()` with `X-Goog-User-Project` header; raise `SystemExit` on non-200/201 response; print resource name on success
- [X] T011 [US3] Add `argparse` `main()` to `scripts/register_mcp_server.py` accepting `--project-id`, `--location` (default: `global`), `--mcp-server-url`, `--display-name`, `--description`; wire to `register_mcp_server()`
- [X] T012 [US3] Run `uv run pytest tests/contract/test_mcp_server_registration_api.py -v` and confirm ALL tests now PASS (GREEN state)
- [X] T013 [US3] Run `uv run ruff check scripts/register_mcp_server.py` and `uv run ruff format --check scripts/register_mcp_server.py` and fix any issues

**Checkpoint**: US3 complete — script implemented, contract tests green, linting clean.

---

## Phase 6: US4 — CI Workflow Job (P1)

**Goal**: `deploy.yml` has a `register-mcp-server` job that runs after `deploy-infra` and is
conditional on `vars.MCP_SERVER_URL != ''`.

**Independent test**: Workflow YAML is valid (`yamllint` or `actionlint`); the job appears in
`deploy.yml`; job is conditional.

- [X] T014 [US4] Add `register-mcp-server` job to `.github/workflows/deploy.yml`: runs after `deploy-infra`, conditional on `vars.MCP_SERVER_URL != ''`, uses WIF auth, calls `uv run python scripts/register_mcp_server.py --project-id ${{ env.PROJECT_ID }} --location ${{ vars.AGENT_REGISTRY_LOCATION || 'global' }} --mcp-server-url ${{ vars.MCP_SERVER_URL }} --display-name "AIPatterns MCP Server" --description "Pattern C external MCP server for AIPatterns"`; add inline comment referencing issue #42 for FSI location configuration
- [X] T015 [US4] Verify the `deploy.yml` YAML is well-formed: run `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"` from repo root and confirm no parse errors

**Checkpoint**: US4 complete — workflow job added and YAML validates.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Branch documentation, technical overview update, CI validation.

- [X] T016 [P] Run full CI suite locally: `uv run ruff check .` and `uv run ruff format --check .` on all Python; `terraform fmt -check -recursive terraform/` and `terraform validate` on all Terraform environments and modules
- [X] T017 [P] Create `docs/014-pattern-c-mcp-registration.md` branch documentation using the `technical-writer:technical-writer` skill — must cover: (1) what this branch introduces and why, (2) before/after architecture with Mermaid diagrams, (3) table of files changed, (4) verification steps; include the FSI data-residency note and reference to issue #42
- [X] T018 [P] Review `docs/technical-overview/03-pattern-c-mcp.md` and update to: add an "Agent Registry registration" section explaining the new `register_mcp_server.py` script, the supported-locations table from `research.md §R2`, the FSI data-residency warning, and the `vars.AGENT_REGISTRY_LOCATION` override pattern
- [X] T019 Update `docs/technical-overview/07-cicd-guardrails.md` to mention the new `register-mcp-server` job in the `deploy.yml` workflow table (it's a new Phase 4 step in the deploy pipeline)

**Checkpoint**: All polish tasks complete. Ready for PR.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational — RED)**: Depends on Phase 1; BLOCKS Phase 5 implementation
- **Phase 3 (US1 — Terraform API)**: Depends on Phase 1; independent of Phase 2 and 4
- **Phase 4 (US2 — Terraform IAM)**: Depends on Phase 1; independent of Phase 2 and 3
- **Phase 5 (US3 — Script)**: Depends on Phase 2 RED confirmation; does NOT depend on Terraform phases
- **Phase 6 (US4 — Workflow)**: Depends on Phase 5; independent of Terraform phases
- **Phase 7 (Polish)**: Depends on all of Phase 3–6 being complete

### User Story Dependencies

- **US1**: Independent — just Terraform resource addition
- **US2**: Independent — just Terraform IAM binding
- **US3**: Requires contract test RED (Phase 2) before implementation
- **US4**: Requires US3 implementation (script must exist to reference in YAML)

### Parallel Opportunities

- T004 + T005 (Terraform API in dev and staging) can run in parallel
- T004/T005 + T007 (Terraform IAM) can all run in parallel
- T016 + T017 + T018 (polish tasks) can run in parallel

---

## Parallel Execution Examples

```bash
# Phase 3 + Phase 4 together (all Terraform, different files):
Task: T004 — add agent_registry API service to dev/main.tf
Task: T005 — add agent_registry API service to staging/main.tf
Task: T007 — add ci_agent_registry_editor IAM binding to modules/iam/main.tf

# Phase 7 polish (different files, no dependencies between them):
Task: T016 — run CI suite locally
Task: T017 — write docs/014-pattern-c-mcp-registration.md
Task: T018 — update docs/technical-overview/03-pattern-c-mcp.md
```

---

## Implementation Strategy

### MVP (All stories are P1 — deliver together)

1. Phase 1: Update contracts doc
2. Phase 2: Write contract test → confirm RED
3. Phase 3 + 4 (parallel): Terraform API + IAM
4. Phase 5: Implement script → confirm GREEN
5. Phase 6: Add deploy.yml job
6. Phase 7: Polish, docs, CI

### TDD Checkpoint (NON-NEGOTIABLE)

After T003: `pytest tests/contract/test_mcp_server_registration_api.py` **MUST fail**.  
After T012: `pytest tests/contract/test_mcp_server_registration_api.py` **MUST pass**.

Do not proceed from Phase 2 → Phase 5 without verifying RED state.

---

## Notes

- [P] tasks = different files, no sequential dependency
- TDD RED→GREEN is mandatory per Constitution §IV
- `global` location default is intentional for Phase 1 delivery; FSI override tracked in issue #42
- The Pattern C Terraform module remains commented out in dev/staging — the deploy.yml job
  handles this gracefully via the `vars.MCP_SERVER_URL != ''` conditional
- Total tasks: 19 across 7 phases
