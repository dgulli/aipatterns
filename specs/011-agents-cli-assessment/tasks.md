---
description: "Task list for 011-agents-cli-assessment — documentation-only feature; implementation is narrow (install agents-cli skills into coding-assistant configs)"
---

# Tasks: Assess `google/agents-cli` for simplifying AIPatterns

**Input**: Design documents from `/specs/011-agents-cli-assessment/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

**Tests**: NONE. This is a documentation-only assessment. Verification is manual (run `quickstart.md`'s 30-min reproduction against a live `agents-cli v0.1.1` scaffold). No automated tests are added or required by this feature.

**Scope reminder**: The assessment itself is already written (see `research.md`). The only concrete implementation action is adopting the seven `google-agents-cli-*` skills into developer coding-assistant configs. Verification tasks confirm `research.md` claims still hold when run against a fresh scaffold.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable — different files, no dependencies
- **[Story]**: Maps task to a user story from spec.md
- File paths are absolute from repo root

---

## Phase 1: Setup (Shared)

**Purpose**: Nothing to scaffold — this branch adds no source tree. Phase intentionally empty.

*(No tasks in this phase.)*

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Nothing to block user-story verification. Phase intentionally empty.

*(No tasks in this phase.)*

---

## Phase 3: User Story 1 — Lifecycle scripts assessment holds up (Priority: P1)

**Goal**: Confirm `research.md §R2` claims (flag comparison for `deploy_agent.py`, `register_agent.py`, `deregister_agent.py`, `run_evaluation.py`) match live `agents-cli v0.1.1`.

**Independent Test**: Executing `quickstart.md §4` produces output consistent with `research.md §R2`. If any flag mapping is wrong, open a revision issue and amend `research.md` in a follow-up branch.

### Verification for User Story 1

- [X] T001 [US1] Follow `specs/011-agents-cli-assessment/quickstart.md` §§1-2 to install `agents-cli` in `/tmp/agents-cli-assessment/` and scaffold a reference project `aipatterns-ref` with `--deployment-target agent_runtime --region australia-southeast1 --prototype`
- [X] T002 [US1] Follow `specs/011-agents-cli-assessment/quickstart.md` §4: run `python scripts/deploy_agent.py --help` (ours) and `uv run -m app.app_utils.deploy --help` (reference scaffold), side-by-side compare flag surfaces against `specs/011-agents-cli-assessment/research.md` §R2 "`scripts/deploy_agent.py` vs `agents-cli deploy`" table; file a one-line finding note in PR description if any row is incorrect
- [X] T003 [US1] Run `uvx google-agents-cli publish gemini-enterprise --help` and confirm `research.md` §R2 "`register_agent.py` vs `agents-cli publish gemini-enterprise`" table is accurate (auto-detect from `deployment_metadata.json`, A2A mode, etc.)
- [X] T004 [US1] Run `uvx google-agents-cli eval run --help` and `uvx google-agents-cli eval compare --help`; confirm `research.md` §R2 "`run_evaluation.py` + `src/evaluation/` vs `agents-cli eval run|compare`" table — specifically the claim that `src/evaluation/criteria.py` custom criteria are not portable without rewriting

**Checkpoint**: US1 acceptance scenarios (spec.md) hold: every flag mapping in `research.md` is verified against live CLI output.

---

## Phase 4: User Story 2 — Terraform coverage holds up (Priority: P1)

**Goal**: Confirm `research.md §R3`'s per-module `FULL | PARTIAL | NONE` coverage claims.

**Independent Test**: Executing `quickstart.md §3` grep commands produces "NONE — matches R3" for the five checks (PSC subnet with `purpose = "PRIVATE"`, VPC-SC perimeter, Model Armor template, KMS crypto key, Secure Web Proxy).

### Verification for User Story 2

- [X] T005 [US2] Follow `specs/011-agents-cli-assessment/quickstart.md` §3: `find /tmp/agents-cli-assessment/aipatterns-ref/deployment/terraform -name '*.tf' -type f | sort` and record the full list
- [X] T006 [US2] Run each of the five `grep -rEn '...'` commands in `quickstart.md` §3; each MUST return "NONE — matches R3" or an explicit match list that you then document as a revision to `research.md` §R3
- [X] T007 [US2] For each of the 11 our modules (`terraform/modules/{artifact-registry,cloud-dns,iam,kms,model-armor,networking,observability,pattern-b-agent-engine,pattern-c-external,secure-web-proxy,vpc-sc}`), compare its primary `google_*` resource types against the reference scaffold's terraform output; confirm `research.md` §R3 coverage matrix entry (`FULL | PARTIAL | NONE`) matches
- [X] T008 [US2] Confirm `research.md` SC-003 answer: the reference scaffold contains no `host_project_id` variable, no cross-project subnet placement, and no cross-project Vertex AI SA IAM — i.e. Shared VPC from feature 010 is not supported by `agents-cli v0.1.1`

**Checkpoint**: US2 acceptance scenarios hold: Terraform coverage claims are evidence-backed.

---

## Phase 5: User Story 3 — Archetype mapping holds up (Priority: P2)

**Goal**: Confirm `research.md §R4`'s archetype-to-scaffold-template mapping.

**Independent Test**: `uvx google-agents-cli scaffold create --help` shows `--agent` values matching `research.md §R4`'s "closest scaffold template" column.

### Verification for User Story 3

- [X] T009 [US3] Run `uvx google-agents-cli scaffold create --help` and list all valid `--agent` template values
- [X] T010 [US3] For each of the five archetypes under `src/archetypes/{conversational,drafting,foundational,research,verification}`, confirm the `research.md` §R4 mapping is either (a) a real `--agent` template or (b) an explicit "no equivalent — keep as-is"
- [X] T011 [US3] Confirm `research.md` §R4 claim about `--agent adk_a2a` being the closest match for feature `003-multi-agent-a2a-complete`'s A2A wiring — skim the scaffolded output if time permits

**Checkpoint**: US3 acceptance scenarios hold.

---

## Phase 6: User Story 4 — CI/CD runner claim holds up (Priority: P2)

**Goal**: Confirm `research.md §R6`'s claim that `agents-cli infra cicd --cicd-runner` supports only `github_actions` and `cloud_build` (no `gitlab_ci`).

**Independent Test**: `quickstart.md §5` prints the two valid runner values and no others.

### Verification for User Story 4

- [X] T012 [US4] Follow `specs/011-agents-cli-assessment/quickstart.md` §5: run `uvx google-agents-cli infra cicd --help` and confirm the `--cicd-runner` choices are exactly `github_actions` and `cloud_build`; no `gitlab_ci`
- [X] T013 [US4] If the above set changes (e.g. `gitlab_ci` added in a newer release), record this as a §R9 revisit trigger satisfied and file a follow-up issue to re-assess the CI/CD part of `research.md`

**Checkpoint**: US4 acceptance scenarios hold.

---

## Phase 7: User Story 5 — Adopt the skills (Priority: P3 — the only concrete implementation action)

**Goal**: Execute the single "Adopt partially" action from `research.md §Summary`: install the seven `google-agents-cli-*` skills into developer coding-assistant configs.

**Independent Test**: Running `uvx google-agents-cli info` in a developer's terminal, followed by invoking their coding assistant, confirms the skills are loaded (e.g. Claude Code `/skills` listing shows `google-agents-cli-adk-code` etc.).

### Implementation for User Story 5

- [X] T014 [US5] Decide the installation path for the AIPatterns team — `uvx google-agents-cli setup` (full CLI on PATH + skills) OR `npx skills add google/agents-cli` (skills only, no CLI on PATH). Default recommendation: the skills-only path keeps PATH clean and matches the `research.md §Summary` scope of "skills adoption only". The decision is recorded in `docs/tdd.md` in T015.
- [X] T015 [US5] Add an "agents-cli skills integration" section to `docs/tdd.md` (the constitution-mandated TDD location per §Development Workflow, satisfying FR-014). The section contains: (a) the chosen install command from T014 as a one-liner code block, (b) a pointer to `specs/011-agents-cli-assessment/research.md`, (c) a one-sentence revisit-trigger summary drawn from `research.md §R9`. This is the only tracked-file change on this branch outside `specs/011-agents-cli-assessment/`.
- [X] T016 [US5] Install the skills locally as a smoke test (`uvx google-agents-cli setup` OR `npx skills add google/agents-cli`) and confirm the seven skills (`workflow`, `adk-code`, `scaffold`, `eval`, `deploy`, `publish`, `observability`) are listed by your coding assistant. Record the invocation output in the PR description (redact any local paths as needed).

**Checkpoint**: US5 complete. The assessment's recommendation has been executed.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Close out the branch.

- [X] T017 Commit the feature-branch artifacts (`specs/011-agents-cli-assessment/*` plus any `docs/` edit from T015) and push `010-shared-vpc-support`-style: `git add … && git commit && git push -u origin 011-agents-cli-assessment`
- [ ] T018 Open PR titled `docs: assess google/agents-cli for AIPatterns simplification (011)`. Body links to `research.md`, states the one-line recommendation, and lists the concrete action taken (T014-T016 outcome).
- [ ] T019 [P] Confirm CI `ci.yml` is green on the branch (docs-only changes; lint + folder-readme-verifier must still pass). `gh pr checks` for the PR.
- [ ] T020 Request review. After merge, close any open "evaluate agents-cli" ticket / Slack thread / memo with a pointer to `specs/011-agents-cli-assessment/research.md`.

---

## Dependencies & Execution Order

### Phase dependencies

- **Phase 1 + 2**: Empty — no blockers.
- **Phase 3 (US1), Phase 4 (US2), Phase 5 (US3), Phase 6 (US4)**: All verification phases. Independent of each other. All depend on `quickstart.md §§1-2` (scaffold setup) having been run once — any of T001 (US1 setup), T005 (US2 find) implicitly depends on the scaffold existing. Easiest: run T001 first, then T002-T013 in parallel across developers if desired.
- **Phase 7 (US5)**: Can be executed without any verification phase — it's a standalone action. Ordering preference: run after verification so you know the assessment held up before acting on it.
- **Phase 8 (Polish)**: Depends on all verification + US5 being complete.

### Parallel opportunities

**Within Phase 3**: T002, T003, T004 are independent `--help` invocations — fully parallel after T001 scaffold exists.
**Within Phase 4**: T005 and T006 run sequentially (find then grep), but T007's 11 module comparisons are parallelizable.
**Across phases**: US1-US4 verification can run in parallel once the scaffold exists. US5 (T014-T016) can run in parallel with the verifications.
**Within Phase 8**: T019 runs independently while you draft T018's PR body.

---

## Parallel Example: Post-Scaffold Verification

```bash
# After T001 scaffold exists, run all help-surface checks in parallel:
Task: "T002 — deploy flag comparison"
Task: "T003 — publish help"
Task: "T004 — eval help"
Task: "T012 — infra cicd runner list"
```

---

## Implementation Strategy

### MVP (the minimum that ships value)

The MVP is simply the assessment itself — `research.md` is already written and merges value on its own. Phases 3-6 (verifications T001-T013) are optional rigor: skip them if you trust the assessment and the revisit triggers (§R9) are well-stated. Phase 7 (US5 adopt skills) is the one concrete implementation action and can land in the same PR or a follow-up.

Recommended execution for a solo developer:

1. Run T001 + T005 (scaffold + find) → 5 min
2. Run T002, T003, T004, T012 in any order → 10 min total
3. Run T006 greps → 2 min
4. T007, T010, T011 are scanning tasks — do them if diligent, skip if rushed
5. T014-T016 adopt skills → 5 min
6. T017-T020 push + PR → 10 min

Total: ~30-40 minutes end-to-end.

### Incremental Delivery

Alternative: merge this branch as-is (just the assessment), then file a follow-up ticket for T014-T016 (adopt skills) as a separate small PR. This is cleaner commit-wise if you want the assessment to land as pure documentation.

### Stop here?

If the recommendation ("adopt skills only") needs a decision from someone other than you, stop after Phase 6 verification. Tag the reviewer on the PR for US5 to be executed after sign-off.

---

## Notes

- **No automated tests** — verification is 100% manual (run commands, read output, compare). Constitution §IV TDD mandate is N/A (this feature adds no Python code).
- **File-path touches**: T015 is the only task that edits a tracked repo file (a developer-onboarding doc). Every other task is a `/tmp/` scaffold operation, a git/PR operation, or a local-CLI invocation.
- **`agents-cli` version gate**: Every task assumes `google-agents-cli v0.1.1`. If a newer version is on PyPI when you run, note the version in the PR description and confirm no §R9 revisit triggers have been satisfied.
- **Respect committed patterns**: Per FR-013, NO task on this branch modifies `terraform/`, `scripts/deploy_agent.py`, `scripts/register_agent.py`, `scripts/run_evaluation.py`, `src/archetypes/`, or `.github/workflows/`. The entire feature ships as documentation + one developer-facing doc edit.
