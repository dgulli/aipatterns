---
description: "Task list for Agent Registry Auto-Registration and Binding"
---

# Tasks: Agent Registry Auto-Registration and Binding

**Input**: `specs/020-agent-registry/`  
**Branch**: `020-agent-registry`  
**Spec**: spec.md | **Plan**: plan.md | **Contracts**: contracts/binding_contract.md

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1 = API enablement, US2 = Binding)

---

## Phase 1: Setup

**Purpose**: No new project structure needed — this adds to existing Terraform and scripts

*(No setup tasks — existing project structure used as-is)*

---

## Phase 2: Foundational — Terraform API enablement and IAM upgrade

**Purpose**: Must be complete before either user story can be verified or tested against live GCP

**⚠️ CRITICAL**: US1 verification and US2 binding creation both depend on this phase

- [X] T001 Add `google_project_service` for `agentregistry.googleapis.com` to `terraform/modules/iam/main.tf` with `disable_on_destroy = false` and `disable_dependent_services = false`
- [X] T002 Upgrade CI pipeline SA in `terraform/modules/iam/main.tf` from `roles/agentregistry.editor` to `roles/agentregistry.admin` (required for Binding CRUD)
- [X] T003 Run `terraform fmt -recursive terraform/ && terraform validate` in each environment and confirm zero errors

**Checkpoint**: Terraform validates cleanly; API enablement + IAM upgrade committed

---

## Phase 3: User Story 1 — Agent Runtime Visible in Agent Registry (Priority: P1) 🎯 MVP

**Goal**: Enabling `agentregistry.googleapis.com` causes Vertex AI Agent Runtime (Reasoning Engine) deployments to be automatically ingested by Agent Registry. No SDK code changes.

**Independent Test**: `gcloud alpha agent-registry agents list --project=my-gcp-project --location=australia-southeast1` returns the deployed Reasoning Engine as an agent resource.

- [X] T004 [US1] Verify in the Agent Registry documentation (already done in research.md) that auto-registration of Vertex AI Agent Engine is confirmed with just API enablement — no SDK call needed; document any retroactive-registration caveats in `specs/020-agent-registry/research.md`
- [X] T005 [US1] Add `terraform apply` verification step to `specs/020-agent-registry/quickstart.md` confirming the API is enabled and agents appear in the registry (manual verification step — no automated test needed for this story as there's no Python to TDD)

**Checkpoint**: `terraform apply` enables the API; `gcloud alpha agent-registry agents list` returns the Reasoning Engine

---

## Phase 4: User Story 2 — Agent→MCP Server Binding (Priority: P2)

**Goal**: A new `scripts/register_binding.py` creates a Binding resource connecting the foundational agent (source) to the Pattern C MCP server (target), wired into `deploy.yml` as a `create-binding` job.

**Independent Test**: `uv run pytest tests/contract/test_register_binding.py -v` → 3 PASSED (no live GCP required)

### TDD — Write tests FIRST (RED before implementation)

> **NOTE: Write these tests FIRST, confirm they FAIL before writing implementation**

- [X] T006 [US2] Write 3 contract tests in `tests/contract/test_register_binding.py`: `test_register_binding_posts_to_correct_url`, `test_register_binding_handles_409_conflict_gracefully`, `test_register_binding_raises_on_non_2xx` — mock `httpx.post`, verify binding REST API call shape per `contracts/binding_contract.md`
- [X] T007 [US2] Confirm RED: run `uv run pytest tests/contract/test_register_binding.py -v` and verify all 3 tests fail (`ImportError` expected — module not yet created)

### Implementation for User Story 2

- [X] T008 [US2] Create `scripts/register_binding.py` with `create_binding(project_id, location, agent_urn, mcp_server_urn, display_name, description)` calling `POST /v1alpha/{parent}/bindings` via `httpx` with Bearer token from `src/agent_registration/auth.get_auth_token()`; handle 409 Conflict gracefully; `main()` with argparse accepting `--project-id`, `--location`, `--agent-urn`, `--mcp-server-urn`, `--display-name`, `--description`
- [X] T009 [US2] Confirm GREEN: run `uv run pytest tests/contract/test_register_binding.py -v` and verify all 3 tests pass
- [X] T010 [US2] Add `create-binding` job to `.github/workflows/deploy.yml` after `deploy-agent` and `register-mcp-server` jobs; gate on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`; pass agent URN constructed from `needs.deploy-agent.outputs.resource_name` and MCP server URN from `vars.MCP_SERVER_URN`; add comment documenting that `MCP_SERVER_URN` must be set to the Agent Registry URN (`urn:mcp:...`) of the registered MCP server after initial registration

**Checkpoint**: `uv run pytest tests/contract/test_register_binding.py -v` → 3 PASSED; `deploy.yml` has `create-binding` job; `uv run python scripts/register_binding.py --help` shows all flags

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Docs, lint, CI validation

- [X] T011 [P] Write `docs/020-agent-registry.md` using the `technical-writer:technical-writer` skill: cover what was added (API enablement, IAM upgrade, register_binding.py, deploy.yml wiring), architecture before/after with Mermaid diagrams, files changed table, and quickstart verification steps
- [X] T012 [P] Check `docs/technical-overview/` for stale references — update `01-infrastructure.md` (new API service), `08-security.md` (agentregistry.admin role), and `appendix-glossary.md` (Binding, Agent Registry) as needed
- [X] T013 Run `uv run ruff check . && uv run ruff format --check .` and fix any violations; run `uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v` and confirm zero regressions
- [ ] T014 Push branch and confirm `ci.yml` passes in GitHub Actions

---

## Dependencies

```
T001 → T002 → T003             (Terraform: API → IAM → validate; sequential)
T003 → T004 → T005             (US1: Terraform applied → verify docs)
T003 → T006 → T007 → T008 → T009 → T010   (US2: sequential TDD + impl)
T010 → T011                    (docs after deploy.yml wired)
T009 → T013                    (lint after all code written)
T013 → T014                    (push after lint passes)
```

## Parallel Opportunities

After T003 (Terraform validates):
- T004 [US1 docs] and T006 [US2 test writing] can run in parallel (different files)
- T011 [branch docs] and T012 [tech overview] can run in parallel (different files)

## Implementation Strategy

**MVP = Phase 2 + Phase 3**: API enabled, Reasoning Engine auto-registered, verifiable via gcloud.

**Incremental delivery**:
1. T001–T003: Terraform foundation
2. T004–T005: US1 verification (API + auto-registration documented)
3. T006–T009: US2 contract tests + binding implementation (TDD RED→GREEN)
4. T010: deploy.yml wiring
5. T011–T014: docs + lint + CI

**Total tasks**: 14  
**US1 tasks**: 2 (T004–T005)  
**US2 tasks**: 5 (T006–T010)  
**Foundational tasks**: 3 (T001–T003)  
**Polish tasks**: 4 (T011–T014)  
**Parallel opportunities**: T004||T006 after T003; T011||T012 after T010
