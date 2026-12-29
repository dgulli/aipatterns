# Tasks: VPC-SC Agent Identity SPIFFE Principal

**Input**: Design documents from `/specs/017-vpc-sc-spiffe-principal/`
**Branch**: `017-vpc-sc-spiffe-principal`

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to
- Exact file paths in all descriptions

---

## Phase 1: Setup

**Purpose**: Confirm repo is on the correct branch; no new project init needed (existing Terraform structure).

- [X] T001 Confirm branch `017-vpc-sc-spiffe-principal` is checked out and `git status` is clean

---

## Phase 2: Foundational (TDD Red — tests before Terraform changes)

**Purpose**: Write failing integration test before modifying Terraform. Constitution §IV mandates TDD for Python.

**⚠️ CRITICAL**: Tests must FAIL before any Terraform module changes are made.

- [X] T002 Write `tests/integration/test_vpc_sc_spiffe.py` with five tests: `test_validates_without_principals` (runs `terraform validate -backend=false` on `terraform/modules/vpc-sc/`, skip when terraform CLI absent), `test_variable_declared` (reads `terraform/modules/vpc-sc/main.tf` text and asserts `agent_identity_principals` is present), `test_dynamic_block_present_in_source` (reads `terraform/modules/vpc-sc/main.tf` text and asserts the `dynamic "ingress_policies"` block and `for_each = var.agent_identity_principals` are present — structural verification that the block exists), `test_dev_environment_has_agent_identity_principals_variable` (reads `terraform/environments/dev/variables.tf` and asserts `agent_identity_principals` is present), `test_staging_environment_has_agent_identity_principals_variable` (reads `terraform/environments/staging/variables.tf` and asserts `agent_identity_principals` is present). Note: FR-003 backward compatibility (empty list → no rendered rules) is guaranteed by Terraform's `for_each = []` behavior — no live-plan test needed.
- [X] T003 Run `uv run pytest tests/integration/test_vpc_sc_spiffe.py -v` and confirm tests T002's variable/block tests FAIL (module not yet changed) while `test_validates_without_principals` is SKIP or PASS

**Checkpoint**: Red tests confirmed. Ready to implement.

---

## Phase 3: User Story 1 — VPC-SC module accepts SPIFFE principal list (Priority: P1) 🎯 MVP

**Goal**: `terraform/modules/vpc-sc/main.tf` gains `agent_identity_principals` variable and dynamic ingress block. `terraform validate` passes. Tests turn green.

**Independent Test**: `uv run pytest tests/integration/test_vpc_sc_spiffe.py::test_variable_declared tests/integration/test_vpc_sc_spiffe.py::test_dynamic_block_absent_when_empty_list -v` — both must PASS.

- [X] T004 [US1] Add `variable "agent_identity_principals"` block to `terraform/modules/vpc-sc/main.tf` after the `variable "host_project_number"` block — `type = list(string)`, `default = []`, description referencing SPIFFE format and Preview status
- [X] T005 [US1] Add `dynamic "ingress_policies"` block inside `status {}` in `terraform/modules/vpc-sc/main.tf` after Ingress Policy 2 — `for_each = var.agent_identity_principals`, `ingress_from.identities = [ingress_policies.value]`, `ingress_to.operations.service_name = "aiplatform.googleapis.com"` with `method = "*"`. Include inline comment: `# Agent Identity SPIFFE principal (Preview — revisit when GA)`
- [X] T006 [US1] Run `terraform fmt terraform/modules/vpc-sc/main.tf` to ensure formatting
- [X] T007 [US1] Run `terraform -chdir=terraform/modules/vpc-sc init -backend=false -input=false && terraform -chdir=terraform/modules/vpc-sc validate` and confirm `Success!`
- [X] T008 [US1] Run `uv run pytest tests/integration/test_vpc_sc_spiffe.py -v` and confirm all 5 tests PASS (or SKIP for terraform-cli test when CLI absent)

**Checkpoint**: US1 complete — vpc-sc module accepts SPIFFE principals, tests green.

---

## Phase 4: User Story 2 — dev and staging environments wire the variable (Priority: P1)

**Goal**: `dev/variables.tf`, `staging/variables.tf` declare `agent_identity_principals`. The commented-out `module "vpc_sc"` blocks in `dev/main.tf` and `staging/main.tf` include the new variable pass-through. `terraform validate` passes on both environments.

**Independent Test**: `uv run pytest tests/integration/test_vpc_sc_spiffe.py::test_dev_environment_has_agent_identity_principals_variable tests/integration/test_vpc_sc_spiffe.py::test_staging_environment_has_agent_identity_principals_variable -v` — both must PASS.

- [X] T009 [P] [US2] Add `variable "agent_identity_principals"` to `terraform/environments/dev/variables.tf` — `type = list(string)`, `default = []`, description: `"Agent Identity SPIFFE principals for VPC-SC ingress allowlisting. Populate after agent deploy. See docs/017-vpc-sc-spiffe-principal.md."`
- [X] T010 [P] [US2] Add `variable "agent_identity_principals"` to `terraform/environments/staging/variables.tf` — identical to dev
- [X] T011 [US2] Update the commented-out `module "vpc_sc"` block in `terraform/environments/dev/main.tf` to include `#   agent_identity_principals = var.agent_identity_principals` on a new line inside the commented block
- [X] T012 [US2] Update the commented-out `module "vpc_sc"` block in `terraform/environments/staging/main.tf` to include `#   agent_identity_principals = var.agent_identity_principals` on a new line inside the commented block
- [X] T013 [US2] Run `terraform -chdir=terraform/environments/dev init -backend=false -input=false && terraform -chdir=terraform/environments/dev validate` — confirm `Success!`
- [X] T014 [US2] Run `terraform -chdir=terraform/environments/staging init -backend=false -input=false && terraform -chdir=terraform/environments/staging validate` — confirm `Success!`
- [X] T015 [US2] Run `terraform fmt -check -recursive terraform/` — confirm no formatting errors

**Checkpoint**: US2 complete — environments wired. All validate passes.

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Branch documentation, technical overview update, ruff, final CI validation.

- [X] T016 [P] Write `docs/017-vpc-sc-spiffe-principal.md` using `technical-writer:technical-writer` skill — cover: (1) what the branch introduces (SPIFFE ingress variable), (2) before/after architecture with Mermaid flowchart of the 3-policy VPC-SC structure, (3) sequence diagram of SPIFFE bootstrap flow (first deploy → retrieve principal → tfvars → re-apply), (4) files-changed table, (5) verification steps matching `quickstart.md`
- [X] T017 [P] Update `docs/technical-overview/08-security.md` — add subsection "Agent Identity SPIFFE principals in VPC-SC" under the VPC-SC section describing the `agent_identity_principals` variable, Preview status, and bootstrap workflow
- [X] T018 Run `uv run ruff check . && uv run ruff format --check .` — confirm no errors (new file is Python — check formatting)
- [X] T019 Run full test suite: `uv run pytest tests/ -v --ignore=tests/integration/test_sandbox_environment.py` — confirm no regressions
- [X] T020 Commit all changes with message `feat(vpc-sc): add Agent Identity SPIFFE principal to VPC-SC ingress rules (017)`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — immediate
- **Phase 2 (Foundational/RED)**: Depends on Phase 1 — BLOCKS Phases 3–4
- **Phase 3 (US1)**: Depends on Phase 2 (RED tests written)
- **Phase 4 (US2)**: Depends on Phase 3 (module variable exists, referenced in environments)
- **Phase 5 (Polish)**: Depends on Phases 3 and 4

### Parallel Opportunities

- T009 and T010 (dev + staging variables.tf) can run in parallel
- T011 and T012 (dev + staging main.tf commented blocks) can run in parallel after T009/T010
- T016 and T017 (branch docs + technical overview) can run in parallel

---

## Implementation Strategy

### MVP (US1 only)

1. Phase 1: Setup
2. Phase 2: Write RED tests
3. Phase 3 (US1): Add variable + dynamic block to vpc-sc module → tests GREEN
4. **STOP and VALIDATE**: `terraform validate` on module, tests passing

### Full Delivery

1. Phase 1 + 2 + 3 (US1) → module done
2. Phase 4 (US2) → environments wired
3. Phase 5 → docs + CI green
