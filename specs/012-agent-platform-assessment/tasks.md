---
description: "Task list for 012-agent-platform-assessment — assessment documents (US1–US5) plus sandbox Terraform environment implementation (US6)"
---

# Tasks: Gemini Enterprise Agent Platform Assessment

**Input**: Design documents from `/specs/012-agent-platform-assessment/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅, GitHub issues #34–#39 ✅

**Tests**: US6 requires TDD per the constitution (new Terraform environment → integration test in `tests/integration/test_sandbox_environment.py`). US1–US5 are verification-only (manual quickstart steps, no automated tests added).

**Scope reminder**: Assessment documents are already written. The concrete implementation on this branch is `terraform/environments/sandbox/` (US6). Phases 3–5 confirm research.md claims hold; Phase 6 is the main implementation work.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable — different files, no dependencies
- **[Story]**: Maps task to a user story from spec.md
- File paths are absolute from repo root

---

## Phase 1: Setup (Shared)

**Purpose**: Confirm the branch and all assessment artefacts are in place before verification and implementation begin.

- [x] T001 Confirm branch `012-agent-platform-assessment` is checked out and all six assessment documents exist: `specs/012-agent-platform-assessment/{spec.md,plan.md,research.md,data-model.md,quickstart.md,contracts/agent-platform-interface.md}`
- [ ] T002 Confirm GitHub issues #34–#39 were created (verify via `gh issue list --label enhancement --state open`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Verify the SDK environment and GCP project are ready for both quickstart verification (US1–US4) and sandbox Terraform planning (US6).

- [ ] T003 Run `uv run python -c "from google.cloud.aiplatform import vertexai; from vertexai import types; print(types.IdentityType.AGENT_IDENTITY)"` — confirm SDK >= 1.112.0 and `AGENT_IDENTITY` enum is present (prerequisite for US4 assessment and US6 plan)
- [x] T004 Run `terraform version` and confirm `>= 1.5`; run `terraform -chdir=terraform/environments/staging validate` to confirm existing provider config is healthy before adding the sandbox environment

**Checkpoint**: SDK and Terraform toolchain confirmed — all US1–US6 tasks can proceed.

---

## Phase 3: User Stories 1–4 — Assessment Verification (Priority: P1)

**Goal**: Confirm every research.md claim holds against the live platform. These are the acceptance criteria for SC-001 through SC-007.

**Independent Test**: Each quickstart.md step produces the expected output; any discrepancy is noted in the PR description and an amendment to research.md is filed.

### Verification for US1 — Lifecycle scripts

- [ ] T005 [US1] Follow `specs/012-agent-platform-assessment/quickstart.md §1`: run `uv run python -c "from google.cloud.aiplatform import vertexai; client = vertexai.Client(...); print(type(client))"` and confirm the new client-based API is used in `scripts/deploy_agent.py` (lines 62, 98) and `scripts/run_evaluation.py` (lines 30–34); confirm research.md §R1 claim "already compliant" is accurate
- [ ] T006 [US1] Follow `quickstart.md §2`: run the Agent Identity enum check and confirm `types.IdentityType.AGENT_IDENTITY` is available; verify research.md §R2 claim that passing this value replaces `--service-account`

### Verification for US2 — Terraform coverage

- [ ] T007 [P] [US2] Follow `quickstart.md §3`: run the Agent Gateway VPC-SC limitation check (manual doc review of `https://docs.cloud.google.com/gemini-enterprise-agent-platform/govern/gateways/agent-gateway-overview#limitations`); confirm "Agent Gateway doesn't support VPC Service Controls" text is present; record finding note in PR description if wording has changed
- [ ] T008 [P] [US2] Follow `quickstart.md §4`: run `curl -s -X POST https://agentregistry.googleapis.com/mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","method":"tools/list"}'` and confirm Agent Registry tools/list returns the expected tool names (`search_agents`, `search_mcp_servers`); verify research.md §R4 claim

### Verification for US3 — Archetypes

- [ ] T009 [US3] Follow `quickstart.md §5`: run the Sessions GA check (`remote_agent.create_session(...)`) against a deployed agent in `my-gcp-project`; confirm Sessions create/delete without error; verify research.md §R5 claim that Sessions are GA

### Verification for US4 — Security posture / Eval SDK

- [ ] T010 [P] [US4] Follow `quickstart.md §6`: run the Eval SDK check (`client.evals`, `types.RubricMetric.*`) and confirm all four rubric metrics are available; verify research.md §R8 claim
- [ ] T011 [P] [US4] Follow `quickstart.md §7`: run `--help` on all three scripts (`deploy_agent.py`, `register_agent.py`, `run_evaluation.py`) and confirm no errors; verify there are no regressions from platform rename

**Checkpoint**: US1–US4 acceptance scenarios (SC-001–SC-007) hold. Every research.md claim is evidence-backed.

---

## Phase 4: User Story 5 — GitHub Issues (Priority: P1)

**Goal**: Confirm the six follow-up issues are open and correctly describe the implementation work.

**Independent Test**: `gh issue list --state open --repo <ORG>/<REPO>` shows #34, #35, #36, #37, #38, #39 with correct titles and labels.

- [ ] T012 [US5] Verify issues #34–#39 are open with correct titles: run `gh issue view 34 --repo <ORG>/<REPO> --json title,state,labels` through `39`; confirm each maps to its research.md section and references `specs/012-agent-platform-assessment/research.md`

**Checkpoint**: US5 complete. All actionable recommendations have corresponding GitHub issues.

---

## Phase 5: User Story 6 — Sandbox Environment Implementation (Priority: P1)

**Goal**: Create `terraform/environments/sandbox/` — a working, CI-validated Terraform environment that uses existing modules without VPC-SC, with Agent Identity as the default credential model and a gated Agent Gateway activation block.

**Independent Test**: `terraform -chdir=terraform/environments/sandbox validate` passes; `pytest tests/integration/test_sandbox_environment.py` passes (plan asserts Agent Identity configured, vpc-sc module absent, model-armor present).

### Tests for US6 (TDD — write first, confirm they fail, then implement)

- [x] T013 [US6] Write integration test skeleton in `tests/integration/test_sandbox_environment.py`: copy the fixture pattern from `tests/integration/fixtures/shared_vpc_harness/`; add test stubs for: (a) `test_vpc_sc_module_absent`, (b) `test_pattern_b_agent_engine_present`, (c) `test_model_armor_present`, (d) `test_agent_gateway_disabled_by_default`; confirm all four tests FAIL (no sandbox environment exists yet)

### Implementation for US6

- [x] T014 [P] [US6] Create `terraform/environments/sandbox/versions.tf`: pin `hashicorp/google ~> 6.0` and `hashicorp/google-beta ~> 6.0` (same pins as `staging/`); add terraform required version `>= 1.5`
- [x] T015 [P] [US6] Create `terraform/environments/sandbox/variables.tf`: declare `project_id` (string, required), `region` (string, default `"australia-southeast1"`), `network_name` (string, default `"sandbox-vpc"`), `enable_agent_gateway` (bool, default `false`, description explaining Private Preview gate)
- [x] T016 [US6] Create `terraform/environments/sandbox/main.tf`: wire the following modules — `iam` (source `../../modules/iam`), `artifact_registry` (source `../../modules/artifact-registry`), `networking` (source `../../modules/networking`, single-project mode — no `host_project_id`), `model_armor` (source `../../modules/model-armor`), `observability` (source `../../modules/observability`), `pattern_b` (source `../../modules/pattern-b-agent-engine`, wired to networking outputs); add commented-out Agent Gateway block (`count = var.enable_agent_gateway ? 1 : 0`) with a clear comment explaining Private Preview status and the `enable_agent_gateway` activation path; add explicit comments noting which modules are INTENTIONALLY excluded (`vpc-sc`, `kms`, `secure-web-proxy`, `cloud-dns`) and why
- [x] T017 [US6] Create `terraform/environments/sandbox/terraform.tfvars.example`: include `project_id`, `region`, `enable_agent_gateway = false`; add a comment block pointing to `README.md` for Agent Gateway activation steps
- [x] T018 [US6] Create `terraform/environments/sandbox/README.md`: document (a) what sandbox is for (non-regulated demos, Agent Identity showcase, Agent Gateway pattern), (b) module inclusion/exclusion table vs. `dev`/`staging` with the reason for each exclusion, (c) Agent Gateway activation steps (the `enable_agent_gateway = true` toggle, the Terraform resource `google_network_services_agent_gateway`), (d) how to run `terraform apply` using `my-gcp-project` as a single project, (e) link to `specs/012-agent-platform-assessment/research.md §R2, §R3`
- [x] T019 [US6] Run `terraform -chdir=terraform/environments/sandbox init -backend=false` and `terraform -chdir=terraform/environments/sandbox validate`; fix any validation errors before proceeding
- [x] T020 [US6] Complete `tests/integration/test_sandbox_environment.py`: implement the fixture that runs `terraform plan -json` against the sandbox environment (using `my-gcp-project` project, same helper pattern as `test_shared_vpc_placement.py`); implement the four test assertions: (a) no resource with address matching `module.vpc_sc` in planned values, (b) `module.pattern_b` present in planned values, (c) `module.model_armor` present in planned values, (d) no resource with `agent_gateway` in its address when `enable_agent_gateway=false`; run `pytest tests/integration/test_sandbox_environment.py -v` and confirm all four pass. Note: Agent Identity (`identity_type = AGENT_IDENTITY`) is a Python SDK deploy-time flag set in `scripts/deploy_agent.py` (issue #34) — it is not a Terraform resource and cannot be asserted from plan output.

### CI update for US6

- [x] T021 [US6] Update `.github/workflows/ci.yml`: add a `terraform-validate-sandbox` step in the existing Terraform validate job that runs `terraform -chdir=terraform/environments/sandbox validate`; follow the same pattern as the existing module validate steps

**Checkpoint**: US6 complete. `terraform validate` passes; all four integration test assertions pass; `ci.yml` includes sandbox validation.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Close out the branch — commit, PR, CI green, close issue #32.

- [x] T022 [P] Add a "Sandbox environment" entry to `docs/tdd.md` § Tooling integrations (or a new § Environments section): one paragraph explaining when to use sandbox vs. dev/staging, linking to `specs/012-agent-platform-assessment/research.md` and `terraform/environments/sandbox/README.md`
- [ ] T023 Commit all tracked files: `specs/012-agent-platform-assessment/`, `terraform/environments/sandbox/`, `tests/integration/test_sandbox_environment.py`, `.github/workflows/ci.yml`, `docs/tdd.md`; use message `docs(012): assess Gemini Agent Platform; add sandbox environment`
- [ ] T024 Push branch and open PR titled `docs: assess Gemini Enterprise Agent Platform announcements; add sandbox environment (012)`; body links to `research.md`, states the one-line recommendation, lists issues #34–#39 as follow-ons, and includes `Closes #32`
- [ ] T025 Confirm `gh pr checks` passes on the PR (lint + terraform validate including sandbox must be green)
- [ ] T026 Request review; after merge, confirm issue #32 is auto-closed by the PR

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 (Setup)**: No blockers — confirm artefacts exist.
- **Phase 2 (Foundational)**: Depends on Phase 1. SDK + Terraform toolchain check must pass before any verification or sandbox work.
- **Phase 3 (US1–US4 verification)**: Depends on Phase 2. T005–T011 are mostly independent of each other once T003 (SDK check) passes.
- **Phase 4 (US5 issues)**: Independent of Phases 3 and 5 — issues already created; T012 is just confirmation.
- **Phase 5 (US6 sandbox)**: Depends on Phase 2 (T004 Terraform toolchain). TDD order: T013 (write failing tests) → T014–T018 (implementation, can run in parallel) → T019 (validate) → T020 (make tests pass) → T021 (CI).
- **Phase 6 (Polish)**: Depends on all of Phases 3–5.

### Parallel opportunities

**Within Phase 3**: T007 and T008 (US2 verification) are independent; T010 and T011 (US4) are independent. T005–T011 can all run in parallel after T003.
**Within Phase 5**: T014 (versions.tf) and T015 (variables.tf) are fully parallel. T016 (main.tf) depends on both. T017 (tfvars example) and T018 (README) are independent of T016 and each other.
**Phases 3 and 5**: Can run concurrently — verification of assessment claims (Phase 3) and sandbox implementation (Phase 5) touch different files.

---

## Parallel Example: Phase 5 (US6)

```bash
# After T013 (failing tests written), run T014+T015+T017+T018 in parallel:
Task: "T014 — terraform/environments/sandbox/versions.tf"
Task: "T015 — terraform/environments/sandbox/variables.tf"
Task: "T017 — terraform/environments/sandbox/terraform.tfvars.example"
Task: "T018 — terraform/environments/sandbox/README.md"

# Then sequentially:
Task: "T016 — main.tf (depends on T014, T015)"
Task: "T019 — terraform validate (depends on T016)"
Task: "T020 — complete integration test (depends on T019)"
Task: "T021 — ci.yml update (depends on T020)"
```

---

## Implementation Strategy

### MVP

The assessment is already written (research.md + issues are done). The MVP for the implementation deliverable is:

1. T013–T019: sandbox environment files (main.tf, variables.tf, versions.tf, tfvars.example, README)
2. T020: integration test passing
3. T021: CI update
4. T023–T025: commit, push, PR

The quickstart verification tasks (T005–T012) are optional rigor — skip them if time-pressured and trust research.md §R1 claim that our SDK is already compliant.

### Full execution order (solo developer)

1. T001–T004 (setup + toolchain check) → 5 min
2. T005–T012 (verification, mostly parallel) → 15 min
3. T013 (write failing tests) → 10 min
4. T014–T018 (sandbox files, in parallel) → 20 min
5. T019 (terraform validate) → 2 min
6. T020 (make tests pass) → 10 min
7. T021 (ci.yml) → 5 min
8. T022–T026 (polish + PR) → 10 min

Total: ~75 min end-to-end.

---

## Notes

- **TDD applies only to US6** (new Terraform environment + Python integration test). US1–US5 are assessment/verification — no new Python code.
- **File-path touches outside `specs/`**: `terraform/environments/sandbox/` (5 files), `tests/integration/test_sandbox_environment.py`, `.github/workflows/ci.yml`, `docs/tdd.md`.
- **`my-gcp-project` project**: Used for SDK verification (T005–T010) and the Terraform plan in T020. Project ID must not be hardcoded in any tracked file — use `TF_VAR_project_id` or `terraform.tfvars` (gitignored).
- **Agent Gateway**: Do NOT attempt to provision Agent Gateway resources. The commented-out block in main.tf and the bool variable are the only Agent Gateway artefacts on this branch. Actual provisioning waits for GA + Terraform resource availability.
- **Constitution §IV TDD**: `test_sandbox_environment.py` satisfies the mandate for the new Python test code. The Terraform files themselves have no Python equivalent — `terraform validate` in CI is the Terraform equivalent of the test mandate.
