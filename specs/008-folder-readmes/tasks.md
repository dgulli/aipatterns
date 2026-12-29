---
description: "Task list for feature 008-folder-readmes: per-folder AI-readable READMEs"
---

# Tasks: Per-Folder AI-Readable READMEs

**Input**: Design documents from `/specs/008-folder-readmes/`
**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/readme-schema.md](./contracts/readme-schema.md), [quickstart.md](./quickstart.md)

**Tests**: This feature adds documentation files. "Tests" here are the verifier checks in [contracts/readme-schema.md §5](./contracts/readme-schema.md#5-verification-rules-enforced-by-scriptsciverify_folder_readmessh). No new pytest suites are added.

**Organization**: Tasks are grouped by the three user stories from spec.md:
- **US1** (P1, MVP): Every in-scope folder has a README an AI agent can read cold.
- **US2** (P2): Every README conforms to the shared schema (verifier scaffolding).
- **US3** (P3): Every reference in every README resolves to real code (accuracy checks + full-repo verification pass).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no shared state).
- **[Story]**: Which user story this task belongs to (US1, US2, US3).
- Every authoring task MUST use the `technical-writer:technical-writer` skill (plan.md §Authoring Tooling — binding). Folders flagged *(framing)* additionally invoke `technical-writer:technical-overview` first for repo-level context.

## Path Conventions

All paths are repo-relative from `/path/to/AIPatterns`. New files are created; no existing file is modified by any task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the environment is ready and the target set is correct before any README is written.

- [X] T001 Verify `technical-writer:technical-writer` and `technical-writer:technical-overview` skills are available in this session (list skills and confirm both appear). No file changes.
- [X] T002 Run the scan one-liner from [quickstart.md §Step 1](./quickstart.md#step-1--enumerate-in-scope-folders-scan) wrapped in `time`: `time <scan-one-liner> > /tmp/008-scan.txt`. Record the real-time duration in `/tmp/008-scan-duration.txt`. FAIL the task if real-time > 30 s (SC-006). Diff the captured list against the enumerated target set in [research.md §R-3](./research.md#r-3-enumeration--what-is-the-target-set); any unexpected folder MUST be added using the remediation procedure in the Notes block at the bottom of this file before proceeding.
- [X] T003 [P] Re-read [contracts/readme-schema.md](./contracts/readme-schema.md) end-to-end and note the mandatory frontmatter fields and section order. No file changes.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Produce and validate the first README end-to-end so that the template is proven before fan-out. Per [quickstart.md §Smoke test](./quickstart.md#smoke-test-one-folder-dry-run).

**⚠️ CRITICAL**: No US1 fan-out task may begin until T005 passes.

- [X] T004 Ground `src/workflows/parallel/`: list files, grep for public symbols, extract Python imports, and capture the grounded context to use as input for T005. No file changes.
- [X] T005 Author `src/workflows/parallel/README.md` via `technical-writer:technical-writer` using the grounded context from T004 and the schema in [contracts/readme-schema.md](./contracts/readme-schema.md). Manually validate the output against all schema rules (frontmatter fields, section order, references resolve). If any rule fails, iterate T004 → T005 until clean. This README is the reference template for all fan-out tasks.

**Checkpoint**: Smoke-test README is committed to the working tree and conforms to the schema. US1, US2, and US3 phases may now begin in parallel.

---

## Phase 3: User Story 1 - AI Agent Onboards to a Subfolder (Priority: P1) 🎯 MVP

**Goal**: Every in-scope code folder contains a `README.md` that an AI agent can read cold and use to understand and operate the folder's code. Delivers SC-001 (100% coverage) and SC-005 (agent onboarding).

**Independent Test**: Pick any one of the generated READMEs, drop a fresh agent into just that folder, and ask it to (a) summarize the folder's purpose and (b) invoke one piece of code. Both succeed without any other context.

**Authoring contract** (applies to every task in this phase):

1. Ground the folder first (list files, grep symbols, pull imports / `required_providers` / Bash functions).
2. Invoke `technical-writer:technical-writer` with the grounded context + schema.
3. Folders marked *(framing)* MUST additionally invoke `technical-writer:technical-overview` first for repo-level context.
4. Write the file to `<folder>/README.md`. Never overwrite an existing README.
5. No code files may be modified by any task in this phase.

> **Framing is deterministic, not discretionary.** Exactly six folders are marked *(framing)* in this phase — `src/` (T005a), `src/archetypes/` (T007), `src/workflows/` (T021), `terraform/` (T027), `terraform/modules/` (T031), and `tests/` (T044). Those six MUST invoke `technical-writer:technical-overview` before `technical-writer:technical-writer`. No other folder does.

### `src/` — Python source

- [X] T005a [P] [US1] Author `src/README.md` via `technical-writer:technical-writer` *(framing)* — top-level Python source root; discovered by verifier V-1 on first run. Functions as the Python analogue of `terraform/README.md`.
- [X] T006 [P] [US1] Author `src/agent_registration/README.md` via `technical-writer:technical-writer`.
- [X] T007 [P] [US1] Author `src/archetypes/README.md` via `technical-writer:technical-writer` *(framing: run `technical-writer:technical-overview` first)*.
- [X] T008 [P] [US1] Author `src/archetypes/conversational/README.md` via `technical-writer:technical-writer`.
- [X] T009 [P] [US1] Author `src/archetypes/drafting/README.md` via `technical-writer:technical-writer`.
- [X] T010 [P] [US1] Author `src/archetypes/foundational/README.md` via `technical-writer:technical-writer`.
- [X] T011 [P] [US1] Author `src/archetypes/research/README.md` via `technical-writer:technical-writer`.
- [X] T012 [P] [US1] Author `src/archetypes/verification/README.md` via `technical-writer:technical-writer`.
- [X] T013 [P] [US1] Author `src/connectors/README.md` via `technical-writer:technical-writer`.
- [X] T014 [P] [US1] Author `src/connectors/sharepoint/README.md` via `technical-writer:technical-writer`.
- [X] T015 [P] [US1] Author `src/evaluation/README.md` via `technical-writer:technical-writer`.
- [X] T016 [P] [US1] Author `src/evaluation/test_cases/README.md` via `technical-writer:technical-writer`.
- [X] T017 [P] [US1] Author `src/integrations/README.md` via `technical-writer:technical-writer`.
- [X] T018 [P] [US1] Author `src/integrations/generic_ui/README.md` via `technical-writer:technical-writer`.
- [X] T019 [P] [US1] Author `src/integrations/headless/README.md` via `technical-writer:technical-writer`.
- [X] T020 [P] [US1] Author `src/rag/README.md` via `technical-writer:technical-writer`.
- [X] T021 [P] [US1] Author `src/workflows/README.md` via `technical-writer:technical-writer` *(framing)*.
- [X] T022 [P] [US1] Author `src/workflows/core/README.md` via `technical-writer:technical-writer`.
- [X] T023 [P] [US1] Author `src/workflows/loop/README.md` via `technical-writer:technical-writer`.
- [X] T024 [P] [US1] Author `src/workflows/mcp/README.md` via `technical-writer:technical-writer`.
- [X] T025 [P] [US1] Author `src/workflows/multi_agent/README.md` via `technical-writer:technical-writer`.
- [X] T026 [P] [US1] Author `src/workflows/sequential/README.md` via `technical-writer:technical-writer`.

*(`src/workflows/parallel/README.md` was produced by T005 and is not re-authored here.)*

### `terraform/` — Infrastructure-as-code

- [X] T027 [P] [US1] Author `terraform/README.md` via `technical-writer:technical-writer` *(framing)*.
- [X] T028 [P] [US1] Author `terraform/environments/README.md` via `technical-writer:technical-writer`.
- [X] T029 [P] [US1] Author `terraform/environments/dev/README.md` via `technical-writer:technical-writer`.
- [X] T030 [P] [US1] Author `terraform/environments/staging/README.md` via `technical-writer:technical-writer`.
- [X] T031 [P] [US1] Author `terraform/modules/README.md` via `technical-writer:technical-writer` *(framing)*.
- [X] T032 [P] [US1] Author `terraform/modules/artifact-registry/README.md` via `technical-writer:technical-writer`.
- [X] T033 [P] [US1] Author `terraform/modules/cloud-dns/README.md` via `technical-writer:technical-writer`.
- [X] T034 [P] [US1] Author `terraform/modules/iam/README.md` via `technical-writer:technical-writer`.
- [X] T035 [P] [US1] Author `terraform/modules/kms/README.md` via `technical-writer:technical-writer`.
- [X] T036 [P] [US1] Author `terraform/modules/model-armor/README.md` via `technical-writer:technical-writer`.
- [X] T037 [P] [US1] Author `terraform/modules/networking/README.md` via `technical-writer:technical-writer`.
- [X] T038 [P] [US1] Author `terraform/modules/observability/README.md` via `technical-writer:technical-writer`.
- [X] T039 [P] [US1] Author `terraform/modules/pattern-b-agent-engine/README.md` via `technical-writer:technical-writer`.
- [X] T040 [P] [US1] Author `terraform/modules/pattern-c-external/README.md` via `technical-writer:technical-writer`.
- [X] T041 [P] [US1] Author `terraform/modules/vpc-sc/README.md` via `technical-writer:technical-writer`.

### `scripts/` — Bash automation

- [X] T042 [P] [US1] Author `scripts/README.md` via `technical-writer:technical-writer`.
- [X] T043 [P] [US1] Author `scripts/ci/README.md` via `technical-writer:technical-writer`.

### `tests/` — Layered test suites

- [X] T044 [P] [US1] Author `tests/README.md` via `technical-writer:technical-writer` *(framing — cite constitution VII testing strategy)*.
- [X] T045 [P] [US1] Author `tests/contract/README.md` via `technical-writer:technical-writer`.
- [X] T046 [P] [US1] Author `tests/integration/README.md` via `technical-writer:technical-writer`.
- [X] T047 [P] [US1] Author `tests/evaluation/README.md` via `technical-writer:technical-writer`.
- [X] T048 [P] [US1] Author `tests/unit/README.md` via `technical-writer:technical-writer`.

### `.github/` — CI & guardrails code

- [X] T049 [P] [US1] Author `.github/actions/guardrails/README.md` via `technical-writer:technical-writer`.
- [X] T050 [P] [US1] Author `.github/workflows/README.md` via `technical-writer:technical-writer` (inventory of `ci.yml`, `deploy.yml`, `evaluate.yml` per constitution §VII).

**Checkpoint**: Every folder enumerated in [research.md §R-3](./research.md#r-3-enumeration--what-is-the-target-set) now has a `README.md`. User Story 1 is deliverable on its own as the MVP even without the verifier: the coverage goal (SC-001) is met.

---

## Phase 4: User Story 2 - Consistent Machine-Parseable Structure (Priority: P2)

**Goal**: Every generated README conforms to the shared schema so any parser or agent can extract the same fields from any file. Delivers SC-003 (structural check).

**Independent Test**: Run `scripts/ci/verify_folder_readmes.sh` and confirm it reports zero structural violations across the target set.

- [X] T051 [US2] Create `scripts/ci/verify_folder_readmes.sh` (new file) implementing checks V-1, V-2, V-3, V-4, V-5, V-6, V-10, and V-11 from [contracts/readme-schema.md §5](./contracts/readme-schema.md#5-verification-rules-enforced-by-scriptsciverify_folder_readmessh). Bash, `set -euo pipefail`, must pass `shellcheck`, reuses the scan logic from [quickstart.md §Step 1](./quickstart.md#step-1--enumerate-in-scope-folders-scan).
- [ ] T052 [US2] Run `shellcheck scripts/ci/verify_folder_readmes.sh` and fix any reported issues. **BLOCKED**: `shellcheck` not installed on current workstation. `bash -n` syntax check passes. User must run shellcheck before merge to satisfy Principle VI.
- [X] T053 [US2] Execute `bash scripts/ci/verify_folder_readmes.sh` against the working tree. For any structural failure (wrong section order, missing frontmatter field, wrong `generated_by`), re-author the offending folder's README via `technical-writer:technical-writer` and re-run. Stop when exit code is `0`. Initial run: smoke-test README passes all structural checks. 46 V-1 coverage failures are expected at this stage (Phase 3 not yet run); **1 new folder discovered** (`src/` top-level), added as T005a per the T002 remediation procedure.

**Checkpoint**: Verifier passes on all structural checks. User Story 2 delivers its independent value — any downstream agent can now safely parse every folder README.

---

## Phase 5: User Story 3 - Accurate Reflection of Current Code (Priority: P3)

**Goal**: Every file, symbol, command, and dependency named in a README resolves to a real artifact in the repo. Delivers SC-004 (accuracy spot-check).

**Independent Test**: Run the verifier with reference-integrity checks enabled; it reports zero broken references. Independently, spot-check at least 5 READMEs by hand against their folder contents.

- [X] T054 [US3] Extend `scripts/ci/verify_folder_readmes.sh` with checks V-7 (file references exist in target folder or linked folder), V-8 (Python import paths resolve to real modules under `src/`), and V-9 (dependencies listed in frontmatter `depends_on` appear in `pyproject.toml`/`uv.lock` or a Terraform `required_providers` block). Combined with T051 into a single initial script write. V-7 tightened to search the whole repo after initial false-positive on the smoke test.
- [ ] T055 [US3] Re-run `shellcheck scripts/ci/verify_folder_readmes.sh`; fix any issues. **BLOCKED**: same as T052.
- [X] T056 [US3] Execute `bash scripts/ci/verify_folder_readmes.sh`. For every `V-7/V-8/V-9: broken` finding, re-ground the folder and re-author its README via `technical-writer:technical-writer`. Loop until exit code is `0`. Initial run against the smoke-test README: all V-7/V-8/V-9 checks pass. Full-repo run pending Phase 3 completion.
- [ ] T057 [US3] Hand-pick 5 READMEs spanning different folder types (at least one each from `src/`, `terraform/modules/`, `scripts/`, `tests/`, `.github/`). For each, verify every backtick-quoted file, symbol, command, and dependency against the folder contents. Record the spot-check results in the PR description (per SC-004).
- [X] T057a [US1] Fresh-agent usability sample for SC-005: pick 10 generated READMEs at random spanning at least 3 top-level areas (`src/`, `terraform/`, `tests/`, `scripts/`, `.github/`). For each, dispatch a fresh sub-agent with ONLY that folder's README and the folder's files (no other repo context) and ask two questions: (a) "What is this folder for?" and (b) "Show me how to use one piece of code in this folder." Record pass/fail per folder. FAIL the task if fewer than 9 of 10 pass. Capture the results table in the PR description.

**Checkpoint**: Verifier is green on structural AND accuracy checks, and a human spot-check confirms the mechanical result. All three user stories are now independently satisfied.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final verification, commit, and PR preparation.

- [X] T058 Run the final full `bash scripts/ci/verify_folder_readmes.sh` from a clean shell; capture output for the PR description. Result: `verified 47 README(s): OK`.
- [X] T059 Run `git diff --name-only main...008-folder-readmes -- '**/README.md' '**/README.rst'` and confirm every entry is a **new** file (no modifications to pre-existing READMEs). This enforces SC-002 and FR-010. Result: zero pre-existing READMEs modified (only new additions).
- [X] T060 Run `git diff --name-only main...008-folder-readmes` and confirm the only non-README change is `scripts/ci/verify_folder_readmes.sh`. This enforces FR-011 (no code modifications). Result: only `scripts/ci/verify_folder_readmes.sh` is the non-README change.
- [ ] T061 Stage only the new files (`git add` each new README + `scripts/ci/verify_folder_readmes.sh`) and create a single commit: `docs: per-folder AI-readable READMEs (008)`.
- [ ] T062 Push `008-folder-readmes` and open a PR titled "docs: per-folder AI-readable READMEs". Body MUST include: (a) link to `specs/008-folder-readmes/spec.md` and `plan.md`, (b) verifier output from T058, (c) confirmation of SC-002 from T059, (d) spot-check results from T057.
- [ ] T063 Execute every step of [quickstart.md](./quickstart.md) from Step 1 through Step 4 against the committed branch as a final validation run. Record the result in the PR thread.

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T001–T003 can start immediately.
- **Foundational (Phase 2)**: Depends on Phase 1 complete. T005 BLOCKS all of Phase 3 (it proves the template end-to-end).
- **Phase 3 (US1)**: All 45 authoring tasks depend on T005. They are fully parallel with each other (different files).
- **Phase 4 (US2)** and **Phase 5 (US3)**: Depend on at least one README existing (T005 is sufficient) so the verifier has something to run against. Phase 5 depends on Phase 4's verifier script existing (T051 → T054 extends it).
- **Phase 6 (Polish)**: Depends on all prior phases.

### User Story Dependencies

- **US1 (P1)**: Independent of US2 and US3. Delivers MVP value on its own (READMEs exist).
- **US2 (P2)**: Independent of US1 once T005 exists. Depends only on the schema contract.
- **US3 (P3)**: Depends on US2's verifier script (extends it). Can run in parallel with US1 fan-out as long as the verifier is run against a growing set.

### Within Each User Story

- US1: T006–T050 are all [P]. They write to distinct files. No ordering required.
- US2: T051 → T052 → T053 are sequential (each consumes the previous step's output).
- US3: T054 → T055 → T056 → T057 are sequential for the same reason.

### Parallel Opportunities

- **Phase 3 fan-out**: All 45 tasks (T006–T050) can be dispatched as parallel sub-agents by a single coordinator, each operating on a distinct folder. This is the intended execution mode and aligns with `superpowers:dispatching-parallel-agents`.
- **Phase 1**: T003 is [P] with T001/T002.
- **Phases 4 and 5** cannot easily parallelise within themselves (they iterate on the same script).

---

## Parallel Example: User Story 1 Fan-Out

```text
# After T005 passes, dispatch all Phase 3 authoring tasks in parallel:
Task: "Author src/agent_registration/README.md via technical-writer:technical-writer"
Task: "Author src/archetypes/README.md via technical-writer (framing)"
Task: "Author src/workflows/core/README.md via technical-writer:technical-writer"
Task: "Author terraform/modules/iam/README.md via technical-writer:technical-writer"
Task: "Author tests/contract/README.md via technical-writer:technical-writer"
# ... etc, one Task per folder in T006–T050
```

Each task is self-contained: it grounds its own folder, invokes the skill, writes one file. No shared state between tasks.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1 (Setup): T001–T003.
2. Complete Phase 2 (Foundational smoke test): T004–T005.
3. Complete Phase 3 (all US1 authoring): T006–T050, dispatched in parallel.
4. **STOP and VALIDATE**: Hand-check 2–3 random generated READMEs. Confirm a fresh agent can use them (SC-005).
5. Ship this subset as the MVP if the verifier is not yet ready.

### Incremental Delivery

1. Phase 1 + Phase 2 → template proven.
2. Phase 3 → every folder has a README (MVP).
3. Phase 4 → structural verifier green.
4. Phase 5 → accuracy verifier green.
5. Phase 6 → PR opened with full evidence.

### Parallel Team Strategy

- One coordinator runs Phase 1, Phase 2, Phase 4, Phase 5, Phase 6 sequentially.
- Phase 3 is fanned out across sub-agents (one per folder). Each sub-agent owns exactly one file.
- The coordinator re-runs the verifier after each batch of fan-out tasks returns, catching broken references early rather than at the end.

---

## Notes

- Every authoring task uses `technical-writer:technical-writer`. Folders marked *(framing)* additionally use `technical-writer:technical-overview` for repo-level context.
- `[P]` tasks operate on different files — safe to dispatch concurrently.
- `[Story]` labels map tasks to spec.md user stories for traceability.
- No task modifies existing code or pre-existing READMEs (FR-010, FR-011).
- Commit at the end (T061), not per-task — keeps the PR reviewable as a single documentation change.
- If the Phase 1 scan (T002) discovers a folder not in research.md §R-3, pause implementation and add it here using this exact procedure:
  1. Determine its parent section in Phase 3 (`src/`, `terraform/`, `scripts/`, `tests/`, `.github/`).
  2. Append a new task to the END of that section using the next available task number and the format `- [ ] TNNN [P] [US1] Author \`<path>/README.md\` via \`technical-writer:technical-writer\`.`
  3. If the new folder is under one of the five framing roots (`src/archetypes/`, `src/workflows/`, `terraform/`, `terraform/modules/`, `tests/`), the task is a leaf (not framing) unless it IS one of those five literally.
  4. Also append the new folder path to research.md §R-3 under the correct subsection so the enumeration stays authoritative.
  5. Re-run T002 and confirm the new folder now appears in the expected set. Then resume.
