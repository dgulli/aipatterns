# Tasks: GitLab CI adaptation

**Input**: Design documents from `/specs/006-gitlab-ci-adaptation/`
**Closes**: #8

**Tests**: Not applicable — this is CI configuration, not Python code.
Validation is that the YAML is syntactically valid.

## Format: `[ID] [P?] [Story] Description`

---

## Phase 1: Setup

- [x] T001 Read .github/workflows/ci.yml, deploy.yml, evaluate.yml to understand current pipeline structure
- [x] T002 [P] Read scripts/ci/*.sh to confirm they are platform-agnostic

**Checkpoint**: Current CI pipeline understood.

---

## Phase 2: US1 — GitLab CI pipeline (.gitlab-ci.yml)

**Goal**: Create .gitlab-ci.yml mirroring all 3 GitHub Actions
workflows with equivalent stages.

- [x] T003 [US1] Create .gitlab-ci.yml with CI stages: lint (ruff + shellcheck + terraform fmt), guardrails (pattern verifier), test (pytest), terraform-validate, terraform-plan (conditional on GCP credentials) in .gitlab-ci.yml
- [x] T004 [P] [US1] Add deploy stages to .gitlab-ci.yml: terraform-apply, deploy-agent, register-agent — all with when:manual trigger and environment variables
- [x] T005 [P] [US1] Add evaluate stage to .gitlab-ci.yml: run evaluation suite with when:manual trigger
- [x] T006 [US1] Verify .gitlab-ci.yml is valid YAML syntax

**Checkpoint**: .gitlab-ci.yml has all stages matching GitHub Actions.

---

## Phase 3: US2 — Deploy pipeline stages

**Goal**: Deploy stages use scripts/ci/*.sh and accept the same
parameters as the GitHub Actions deploy workflow.

- [x] T007 [US2] Add GitLab CI variables documentation (GCP_SERVICE_ACCOUNT_KEY, PROJECT_ID, REGION, GEMINI_APP_ID) as comments in .gitlab-ci.yml
- [x] T008 [US2] Ensure deploy stages use scripts/ci/deploy.sh and scripts/ci/register.sh in .gitlab-ci.yml

**Checkpoint**: Deploy stages call existing scripts with GitLab
CI variables.

---

## Phase 4: US3 — Documentation

**Goal**: README documents both CI platforms.

- [x] T009 [US3] Update README.md CI/CD section to document both GitHub Actions and GitLab CI, including how to configure GitLab CI/CD variables in README.md
- [x] T010 [P] [US3] Add a CI scripts mapping table showing which script maps to which stage on each platform in README.md

**Checkpoint**: README covers both platforms.

---

## Phase 5: Polish

- [x] T011 Commit and push to branch
- [x] T012 Create PR closing #8

---

## Dependencies

```
Phase 1: Read code
  ↓
Phase 2: US1 .gitlab-ci.yml (CI stages)
  ↓
Phase 3: US2 Deploy stages
  ↓
Phase 4: US3 Documentation
  ↓
Phase 5: Polish
```

US2 depends on US1 (adds to the same file). US3 is independent
but logically comes after the CI file is written.

---

## Notes

- scripts/ci/*.sh are already platform-agnostic
- GitLab uses stages (sequential) not jobs with needs (parallel)
- GCP auth: service account key JSON in CI/CD variable
- Manual triggers: `when: manual` in GitLab (vs workflow_dispatch)
- uv installed via pip (not a GitHub Action)
- terraform via hashicorp/terraform Docker image or apt
