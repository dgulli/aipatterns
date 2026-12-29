---
description: "Task list for Agent Gateway — Private Preview deployment for sandbox"
---

# Tasks: Agent Gateway Deployment (019)

**Input**: `specs/019-agent-gateway/`  
**Branch**: `019-agent-gateway`  
**Spec**: spec.md | **Plan**: plan.md | **Research**: research.md

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1 = Terraform prereqs, US2 = YAML + deploy script, US3 = logging sink, US4 = CI job)

---

## Phase 1: Setup

**Purpose**: No new project structure needed — adds to existing Terraform modules, scripts/, and tests/

*(No setup tasks — existing project structure used as-is)*

---

## Phase 2: Foundational — Create scripts/agent-gateway/ directory

**Purpose**: The YAML files and deploy.sh all live in `scripts/agent-gateway/`. Create it before writing files.

- [X] T001 Create `scripts/agent-gateway/` directory by writing the first YAML file (directory is created implicitly)

---

## Phase 3: User Story 1 — Terraform prerequisite infrastructure (Priority: P1)

**Goal**: Enable the two Network Services APIs and grant the correct IAM permissions to the CI deployer SA and gateway service SA in the sandbox Terraform environment.

**Independent Test**: `terraform validate` on `terraform/environments/sandbox/` passes after these changes.

### TDD — Write tests FIRST (RED before implementation)

> **NOTE: Write these tests FIRST, confirm they FAIL before writing implementation**

- [X] T002 [US1] Write integration test `tests/integration/test_sandbox_gateway.py` with `test_gateway_yaml_files_exist_and_have_required_fields`: import `yaml`, glob `scripts/agent-gateway/*.yaml`, assert all 6 files exist and each has a non-empty `name` field — test must FAIL (files don't exist yet)
- [X] T003 [US1] Confirm RED: run `uv run pytest tests/integration/test_sandbox_gateway.py -v` and verify test fails (`AssertionError` expected — YAML files not yet created)

### Implementation for User Story 1

- [X] T004 [US1] Add two `google_project_service` resources to `terraform/environments/sandbox/main.tf`: `networkservices.googleapis.com` and `networksecurity.googleapis.com`, both with `disable_on_destroy = false` and `disable_dependent_services = false`
- [X] T005 [US1] Add `google_project_iam_custom_role` resource named `agent_gateway_deployer` to `terraform/environments/sandbox/main.tf` with the 21 fine-grained permissions listed in research.md; bind it to the CI deployer SA using a `google_project_iam_member` resource — use `data "google_service_account" "ci_pipeline" { account_id = "ci-pipeline-sa"; project = var.project_id }` to look up the existing SA (no new variable needed); member = `"serviceAccount:${data.google_service_account.ci_pipeline.email}"`
- [X] T006 [US1] Verify `data "google_service_account" "ci_pipeline"` lookup works in sandbox/main.tf (no variable change needed — C1 remediation: data source replaces the planned `ci_deployer_sa` variable)
- [X] T007 [US1] Add three `google_project_iam_member` resources to `terraform/environments/sandbox/main.tf` for the gateway service SA (`service-${data.google_project.project.number}@gcp-sa-dep.iam.gserviceaccount.com`): `roles/modelarmor.calloutUser`, `roles/serviceusage.serviceUsageConsumer`, `roles/modelarmor.user` — add `data "google_project" "project"` if not already present (check — iam module may already have it but sandbox/main.tf needs its own for these inline resources)
- [X] T008 [US1] Run `terraform fmt -recursive terraform/ && terraform validate` in `terraform/environments/sandbox/` and confirm zero errors

**Checkpoint**: `terraform validate` passes in sandbox; `terraform fmt -check` passes

---

## Phase 4: User Story 2 — Agent Gateway YAML files and deploy script (Priority: P1)

**Goal**: Six YAML resource files + `deploy.sh` that imports them idempotently using `gcloud alpha/beta`.

**Independent Test**: `shellcheck scripts/agent-gateway/deploy.sh` passes; `test_gateway_yaml_files_exist_and_have_required_fields` passes (GREEN).

### Implementation for User Story 2

- [X] T009 [US2] Create `scripts/agent-gateway/egress-gateway.yaml` with `name: sandbox-egress-gateway`, `protocols: [MCP]`, `googleManaged.governedAccessPath: AGENT_TO_ANYWHERE`, and `registries` entry referencing `//agentregistry.googleapis.com/projects/${PROJECT_ID}/locations/${REGION}`
- [X] T010 [US2] Create `scripts/agent-gateway/ingress-gateway.yaml` with `name: sandbox-ingress-gateway`, `protocols: [MCP]`, `googleManaged.governedAccessPath: CLIENT_TO_AGENT` (no `registries` — not used for ingress)
- [X] T011 [US2] Create `scripts/agent-gateway/iap-request-authz-extension.yaml` with `name: sandbox-iap-request-authz-ext`, `service: iap.googleapis.com`, `failOpen: true`, `metadata` containing `iamEnforcementMode: DRY_RUN`
- [X] T012 [US2] Create `scripts/agent-gateway/iap-request-authz-policy.yaml` with `name: sandbox-iap-request-authz-policy`, `target.resources` referencing the egress gateway full resource path (`projects/${PROJECT_ID}/locations/${REGION}/agentGateways/sandbox-egress-gateway`), `policyProfile: REQUEST_AUTHZ`, `action: CUSTOM`, `customProvider.authzExtension.resources` referencing the IAP extension
- [X] T013 [US2] Create `scripts/agent-gateway/ma-content-authz-extension.yaml` with `name: sandbox-ma-content-authz-ext`, `service: modelarmor.${REGION}.rep.googleapis.com`, `failOpen: true`, `timeout: 1s`, `metadata.model_armor_settings` JSON with `response_template_id` and `request_template_id` referencing `projects/${PROJECT_ID}/locations/${REGION}/templates/${MODEL_ARMOR_TEMPLATE_ID}`
- [X] T014 [US2] Create `scripts/agent-gateway/ma-content-authz-policy.yaml` with `name: sandbox-ma-content-authz-policy`, `target.resources` referencing the egress gateway, `policyProfile: CONTENT_AUTHZ`, `action: CUSTOM`, `customProvider.authzExtension.resources` referencing the MA extension
- [X] T015 [US2] Create `scripts/agent-gateway/deploy.sh` with shebang `#!/usr/bin/env bash` and `set -euo pipefail`; validate `PROJECT_ID`, `REGION`, `MODEL_ARMOR_TEMPLATE_ID` are set; use `envsubst` to substitute variables into each YAML before passing to gcloud; run in order: (1) `gcloud alpha network-services agent-gateways import sandbox-egress-gateway --source=<(envsubst <egress-gateway.yaml) --location="$REGION"`, (2) import ingress gateway, (3) `gcloud beta service-extensions authz-extensions import sandbox-iap-request-authz-ext --source=<(envsubst <iap-request-authz-extension.yaml) --location="$REGION"`, (4) `gcloud beta network-security authz-policies import sandbox-iap-request-authz-policy --source=<(envsubst <iap-request-authz-policy.yaml) --location="$REGION"`, (5) import MA extension, (6) import MA policy; note: process substitution `<()` requires bash shebang
- [X] T016 [US2] Confirm GREEN: run `uv run pytest tests/integration/test_sandbox_gateway.py -v` — verify `test_gateway_yaml_files_exist_and_have_required_fields` passes (all 6 YAML files exist and have `name` fields)
- [X] T017 [US2] Confirm shellcheck: run `shellcheck scripts/agent-gateway/deploy.sh` — verify no warnings or errors

**Checkpoint**: `shellcheck` passes; `test_gateway_yaml_files_exist_and_have_required_fields` PASSED

---

## Phase 5: User Story 3 — Cloud Logging sink for gateway audit trail (Priority: P2)

**Goal**: Add a `google_logging_project_sink` to the observability module that captures gateway traffic logs.

**Independent Test**: `terraform validate` in `terraform/modules/observability/` passes.

### Implementation for User Story 3

- [X] T018 [US3] Add `google_logging_project_sink` resource `agent_gateway_logs` to `terraform/modules/observability/main.tf` with `name = "agent-gateway-logs"`, `destination = "logging.googleapis.com/projects/${var.project_id}/locations/${var.region}/buckets/_Default"`, `filter = "resource.type=\"networkservices.googleapis.com/Gateway\""`, `unique_writer_identity = true`
- [X] T019 [US3] Run `terraform fmt -recursive terraform/modules/observability/ && terraform validate` in `terraform/modules/observability/` and confirm zero errors

**Checkpoint**: `terraform validate` passes in observability module

---

## Phase 6: User Story 4 — CI deploy-gateway job (Priority: P1)

**Goal**: Add `deploy-gateway` job to `deploy.yml` that runs `scripts/agent-gateway/deploy.sh` after `deploy-agent`, gated on `vars.SANDBOX_PROJECT_ID != ''`.

**Independent Test**: `deploy.yml` is valid YAML with the new job present and conditional.

### Implementation for User Story 4

- [X] T020 [US4] Add `deploy-gateway` job to `.github/workflows/deploy.yml` after the `create-binding` job; job has `needs: [deploy-agent]`, `if: vars.SANDBOX_PROJECT_ID != ''`, `runs-on: ubuntu-latest`, `environment: ${{ inputs.environment }}`; steps: checkout, `google-github-actions/auth@v2` with WIF, then `run: bash scripts/agent-gateway/deploy.sh` with `env: PROJECT_ID: ${{ vars.SANDBOX_PROJECT_ID }}`, `REGION: australia-southeast1`, `MODEL_ARMOR_TEMPLATE_ID: ${{ vars.MODEL_ARMOR_TEMPLATE_ID }}`
- [X] T021 [US4] Validate YAML: run `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"` and confirm no parse error

**Checkpoint**: deploy.yml is valid YAML with deploy-gateway job present

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Second integration test, lint, docs

- [X] T022 [P] Add second integration test `test_deploy_script_passes_shellcheck` to `tests/integration/test_sandbox_gateway.py`: subprocess-call `shellcheck scripts/agent-gateway/deploy.sh` and assert return code 0
- [X] T023 [P] Write `docs/019-agent-gateway.md` using the `technical-writer:technical-writer` skill: cover what was added (APIs, IAM custom role, gateway SA grants, YAML files, deploy script, CI job, logging sink), Mermaid before/after architecture, files changed table, upgrade path from DRY_RUN to enforcement, verification steps from quickstart.md
- [X] T024 [P] Update `docs/technical-overview/` as needed: `01-infrastructure.md` (new APIs, logging sink in observability module), `08-security.md` (gateway SA IAM grants, DRY_RUN IAP enforcement model, Agent Gateway in threat model)
- [X] T025 Run `uv run ruff check . && uv run ruff format --check . && shellcheck scripts/agent-gateway/deploy.sh` and fix any violations
- [X] T026 Run `uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v` and confirm zero regressions

---

## Dependencies

```
T001                          (directory creation — implicit via first file write)
T001 → T002 → T003            (tests before YAML files exist — RED check)
T004 → T005 → T006 → T007 → T008   (Terraform sandbox: APIs → custom role → data source verify → gateway SA → validate)
T003 → T009 → T010 → T011 → T012 → T013 → T014 → T015   (US2: YAML files + deploy.sh)
T015 → T016 → T017            (confirm GREEN + shellcheck after all files created)
T018 → T019                   (US3: logging sink → validate)
T016 → T020 → T021            (US4: CI job after YAML confirmed)
T017 → T022                   (shellcheck integration test after deploy.sh created)
T016 → T023                   (docs after YAML confirmed correct)
T021 → T025 → T026            (lint after CI job added; full test suite last)
```

## Parallel Opportunities

- T002 (test) and T004 (Terraform API resources) can run in parallel after T001 (different files)
- T009–T014 (YAML files) can all run in parallel (different files, no interdependencies)
- T023 (branch docs) and T024 (tech overview) can run in parallel (different files)
- T022 (shellcheck test) and T023/T024 (docs) can run in parallel

## Implementation Strategy

**MVP = Phase 3 + Phase 4**: Terraform validates cleanly, YAML files exist with correct structure, deploy.sh passes shellcheck.

**Incremental delivery**:
1. T001–T003: Test setup (RED)
2. T004–T008: Terraform prerequisites
3. T009–T017: YAML files + deploy script (GREEN)
4. T018–T019: Logging sink
5. T020–T021: CI job
6. T022–T026: Tests, docs, lint, validation

**Total tasks**: 26  
**US1 tasks**: 7 (T002–T008)  
**US2 tasks**: 9 (T009–T017)  
**US3 tasks**: 2 (T018–T019)  
**US4 tasks**: 2 (T020–T021)  
**Foundational**: 1 (T001)  
**Polish**: 5 (T022–T026)
