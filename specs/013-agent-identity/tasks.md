---
feature: 013-agent-identity
title: "Adopt Agent Identity: replace agent-engine-sa with platform SPIFFE identity"
branch: 013-agent-identity
date: 2026-04-24
---

# Tasks: Agent Identity Adoption

**Input**: Design documents from `/specs/013-agent-identity/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

**TDD Note**: US6 contract test (T004) is written FIRST and confirmed failing BEFORE US1 implementation begins — Constitution §IV NON-NEGOTIABLE.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Exact file paths are included in all descriptions

---

## Phase 1: Setup

**Purpose**: Confirm branch and prerequisites before any changes.

- [X] T001 Confirm branch `013-agent-identity` is checked out: `git branch --show-current`
- [X] T002 Verify SDK enum availability: `uv run python -c "from vertexai import types; print(types.IdentityType.AGENT_IDENTITY)"`

---

## Phase 2: Foundational (Baseline state verification)

**Purpose**: Record the current state of every file to be modified so edits are precise.

**⚠️ CRITICAL**: Complete before any implementation task.

- [X] T003 Read scripts/deploy_agent.py, terraform/modules/iam/main.tf, terraform/modules/pattern-b-agent-engine/main.tf, terraform/environments/dev/main.tf, terraform/environments/dev/outputs.tf, terraform/environments/staging/main.tf, terraform/environments/staging/outputs.tf, terraform/environments/sandbox/main.tf, tests/integration/fixtures/shared_vpc_harness/main.tf to record all `agent_engine_sa_email` and `service_account` reference locations before editing

**Checkpoint**: All source files read — implementation can begin.

---

## Phase 3: US6 — Write Failing Contract Test (TDD: RED phase)

**Goal**: A failing test that specifies the new deploy config shape before implementation touches deploy_agent.py.

**Independent Test**: `uv run pytest tests/contract/test_deploy_config.py -v` — must report `ImportError` or `FAILED` (no `_build_deploy_config` yet).

> **⚠️ Write test FIRST. Confirm it FAILS before proceeding to Phase 4.**

- [X] T004 [US6] Write tests/contract/test_deploy_config.py with all five test cases from contracts/deploy-config-contract.md: `test_identity_type_present`, `test_service_account_absent`, `test_required_keys_present`, `test_psc_config_absent_without_network_attachment`, `test_psc_config_present_with_network_attachment`
- [X] T005 [US6] Confirm test fails (RED): `uv run pytest tests/contract/test_deploy_config.py -v` — expected: ImportError or AttributeError on `_build_deploy_config`

**Checkpoint**: Contract test is written and failing — implementation can now begin.

---

## Phase 4: US1 — Deploy Script: Agent Identity as the Default

**Goal**: `deploy_agent.py` uses `identity_type = AGENT_IDENTITY`, exposes `_build_deploy_config()` as a pure helper, and no longer accepts `--service-account`.

**Independent Test**: `uv run pytest tests/contract/test_deploy_config.py -v` — all 5 tests pass.

### Implementation for User Story 1

- [X] T006 [US1] Extract `_build_deploy_config(agent_dir, display_name, description, req_file, network_attachment, dns_domain, dns_target_project, dns_target_network, min_instances, max_instances) -> dict` as a module-level pure helper in scripts/deploy_agent.py; include `"identity_type": types.IdentityType.AGENT_IDENTITY` in the returned dict unconditionally; update `deploy_agent()` to call it
- [X] T007 [US1] Remove `service_account: str | None = None` parameter from `deploy_agent()` signature, remove `if service_account: config["service_account"] = service_account` block, and remove `--service-account` argparse argument from scripts/deploy_agent.py
- [X] T008 [US1] Confirm contract tests pass (GREEN): `uv run pytest tests/contract/test_deploy_config.py -v` — all 5 tests must pass

**Checkpoint**: US1 complete — `identity_type` is set, `service_account` is gone, contract tests green.

---

## Phase 5: US2 + US3 — Terraform Module Cleanup

**Goal**: IAM module no longer creates `agent-engine-sa`; pattern-b module no longer passes or exposes `agent_engine_sa_email`.

**Independent Test**: `terraform -chdir=terraform/modules/iam validate` and `terraform -chdir=terraform/modules/pattern-b-agent-engine validate` both pass (run after Phase 6 US4 removals).

- [X] T009 [P] [US2] Remove `google_service_account.agent_engine` resource, `google_project_iam_member.agent_engine_ai_user` binding, `google_project_iam_member.agent_engine_storage` binding, and `output "agent_engine_sa_email"` from terraform/modules/iam/main.tf; preserve `google_service_account.mcp_server`, `google_service_account.ci_pipeline`, and all their bindings
- [X] T010 [P] [US3] Remove `variable "agent_engine_sa_email"` and `output "agent_engine_sa_email"` from terraform/modules/pattern-b-agent-engine/main.tf; preserve `google_project_service_identity.aiplatform` and all four PSC IAM bindings (`vertex_ai_service_agent_*`)

**Checkpoint**: Module files updated — environment removals can now proceed in parallel.

---

## Phase 6: US4 — Environments and Test Fixtures

**Goal**: All six call sites that pass `agent_engine_sa_email` are removed. `terraform validate` passes on all four targets.

**Independent Test**: `terraform validate` on iam module, pattern-b module, dev environment, and sandbox environment all return `Success! The configuration is valid.`

- [X] T011 [P] [US4] Remove `agent_engine_sa_email = module.iam.agent_engine_sa_email` argument from `module "pattern_b"` block in terraform/environments/dev/main.tf
- [X] T012 [P] [US4] Remove the `agent_engine_sa_email` output block from terraform/environments/dev/outputs.tf
- [X] T013 [P] [US4] Remove `agent_engine_sa_email = module.iam.agent_engine_sa_email` argument from `module "pattern_b"` block in terraform/environments/staging/main.tf
- [X] T014 [P] [US4] Remove the `agent_engine_sa_email` output block from terraform/environments/staging/outputs.tf
- [X] T015 [P] [US4] Remove `agent_engine_sa_email` argument and any surrounding `# issue #34` comment from `module "pattern_b"` block in terraform/environments/sandbox/main.tf
- [X] T016 [P] [US4] Remove `agent_engine_sa_email` argument from `module "pattern_b"` block in tests/integration/fixtures/shared_vpc_harness/main.tf
- [X] T017 [US4] Run `terraform validate` on all four targets (init with `-backend=false -input=false` first): terraform/modules/iam, terraform/modules/pattern-b-agent-engine, terraform/environments/dev, terraform/environments/sandbox — all must return `Success! The configuration is valid.`

**Checkpoint**: All Terraform removals complete and validated.

---

## Phase 7: US5 — Naming Cleanup

**Goal**: All descriptive text in `scripts/` says "Agent Runtime" instead of "Agent Engine". CLI flag names and GCP API resource paths are untouched.

**Independent Test**: `grep -rn "Agent Engine" scripts/` returns zero matches.

- [X] T018 [P] [US5] Update module-level docstring and all function/class docstrings in scripts/deploy_agent.py to say "Agent Runtime" instead of "Agent Engine" — do NOT rename `client.agent_engines` SDK method calls
- [X] T019 [P] [US5] Update module-level docstring in scripts/run_evaluation.py to say "Agent Runtime" — do NOT rename `--agent-engine-id` CLI flag or `args.agent_engine_id` variable
- [X] T020 [P] [US5] Update module-level docstring in scripts/register_agent.py to say "Agent Runtime" where appropriate — do NOT rename `reasoningEngines` API path references
- [X] T021 [P] [US5] Update prose descriptions in scripts/README.md to say "Agent Runtime" instead of "Agent Engine" — preserve any section headings that reference specific script names
- [X] T022 [US5] Verify naming cleanup: `grep -rn "Agent Engine" scripts/` must return zero matches

**Checkpoint**: Naming cleanup complete.

---

## Phase 8: US6 — Unit Test Update

**Goal**: `tests/unit/test_deploy.py` covers the `_build_deploy_config()` helper.

**Independent Test**: `uv run pytest tests/unit/test_deploy.py -v` — all tests pass including new `_build_deploy_config` test.

- [X] T023 [US6] Add test class `TestBuildDeployConfig` to tests/unit/test_deploy.py with at least one test asserting `identity_type == types.IdentityType.AGENT_IDENTITY` is in the returned dict from `_build_deploy_config()`; confirm no `service_account` parameter test needs removal (research R7: no existing coverage)

**Checkpoint**: Unit tests updated.

---

## Phase 9: Polish & Validation

**Purpose**: Full suite, lint, quickstart verification, commit, and PR.

- [X] T024 Run full test suite: `uv run pytest tests/ -v --tb=short -x` — all tests pass, no regressions
- [X] T025 Run lint: `uv run ruff check scripts/ tests/` — zero errors
- [X] T026 Run quickstart.md verifications §1–§7: SDK enum (§1), --help flag absent (§2), naming (§3), 5/5 contract tests (§4), terraform validate ×4 (§5), full suite (§6), SA grep 0 matches (§7)
- [X] T027 Confirm docs/013-agent-identity.md exists and covers: what the branch introduces, architecture before/after, files changed table, verification steps (Constitution §Development Workflow — branch documentation)
- [X] T028 Commit all changes on branch 013-agent-identity with message: `feat(013): adopt Agent Identity, remove agent-engine-sa`
- [X] T029 Push branch and open PR targeting main; paste PR URL

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately
- **Phase 2 (Foundational)**: After Phase 1 — reads source files
- **Phase 3 (US6 TDD)**: After Phase 2 — write failing test
- **Phase 4 (US1)**: After Phase 3 — implement to make test pass
- **Phase 5 (US2 + US3)**: After Phase 4 (or in parallel after Phase 2 — different files)
- **Phase 6 (US4)**: After Phase 5 — environments reference pattern-b variables that must already be removed
- **Phase 7 (US5)**: After Phase 4 — naming should reflect final state of deploy_agent.py
- **Phase 8 (US6 unit tests)**: After Phase 4 — `_build_deploy_config` must exist
- **Phase 9 (Polish)**: After all phases complete

### User Story Dependencies

- **US6 contract test (T004–T005)**: MUST precede US1 implementation — Constitution §IV
- **US1 (T006–T008)**: No dependencies on Terraform tasks
- **US2 (T009)**: No dependency on US1 — different files; can run after Phase 2
- **US3 (T010)**: No dependency on US1 — different files; can run after Phase 2
- **US4 (T011–T017)**: Depends on US3 completion (pattern-b variable must be removed before environments stop passing it)
- **US5 (T018–T022)**: Depends on US1 (final docstrings should reflect implemented state)
- **US6 unit tests (T023)**: Depends on US1 (`_build_deploy_config` must exist)

### Parallel Opportunities

Within Phase 5: T009 and T010 touch different files — run together.
Within Phase 6: T011–T016 all touch different files — run together; T017 waits for all.
Within Phase 7: T018–T021 all touch different files — run together; T022 waits for all.

---

## Parallel Example: Phase 6 (US4 environment removals)

```bash
# All six environment/fixture removals can run in parallel:
Task T011: "Remove agent_engine_sa_email from terraform/environments/dev/main.tf"
Task T012: "Remove agent_engine_sa_email output from terraform/environments/dev/outputs.tf"
Task T013: "Remove agent_engine_sa_email from terraform/environments/staging/main.tf"
Task T014: "Remove agent_engine_sa_email output from terraform/environments/staging/outputs.tf"
Task T015: "Remove agent_engine_sa_email from terraform/environments/sandbox/main.tf"
Task T016: "Remove agent_engine_sa_email from tests/integration/fixtures/shared_vpc_harness/main.tf"
# Then sequentially:
Task T017: "terraform validate on all four targets"
```

---

## Implementation Strategy

### MVP First (US1 + contract test only)

1. Phase 1–2: Setup + baseline
2. Phase 3: Write failing contract test (T004–T005)
3. Phase 4: Implement US1 (T006–T008) — make contract test green
4. **STOP and VALIDATE**: `uv run pytest tests/contract/test_deploy_config.py -v`

### Full Delivery (all stories)

1. Complete Phase 1–4 (US6 TDD + US1) → deploy script uses Agent Identity
2. Complete Phase 5 (US2 + US3) → Terraform module cleanup
3. Complete Phase 6 (US4) → environments validated
4. Complete Phase 7 (US5) → naming correct
5. Complete Phase 8 (US6 unit tests) → full coverage
6. Complete Phase 9 (Polish) → lint, full suite, PR

---

## Notes

- **Do NOT remove** `google_project_service_identity.aiplatform` or any `vertex_ai_service_agent_*` IAM bindings from pattern-b — those are for PSC networking, not Agent Identity (research R4)
- **Do NOT rename** `--agent-engine-id` CLI flag or `reasoningEngines` API path (research R5)
- T009–T016 must all complete before T017 validates — Terraform validate is only run once all removals are in place
- Constitution §IV: failing test (T004–T005) precedes ALL implementation
