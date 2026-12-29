# Feature Specification: Pattern C MCP Server — Agent Registry Registration

**Branch**: `014-pattern-c-mcp-registration` | **Date**: 2026-04-25  
**Issue**: item #35  
**Research basis**: `specs/012-agent-platform-assessment/research.md §R4`

---

## Overview

Agent Registry (Public Preview) is GCP's centralized catalog for MCP servers, tools, and agents.
Agents deployed to Agent Runtime are **auto-registered**. Our Pattern C Cloud Run MCP server
is **not** auto-registered and requires an explicit registration step after deploy.

This feature adds the infrastructure enablement, IAM grant, registration script, and CI workflow
step to bring Pattern C into the Agent Registry.

---

## Goals

- The AIPatterns Pattern C MCP server (Cloud Run) is discoverable in Agent Registry after deploy.
- CI can register (and re-register) the server automatically on every deploy.
- Registration follows the same auth and scripting patterns already established for `register_agent.py`.

## Non-Goals

- Does **not** replace `scripts/register_agent.py` (Gemini Enterprise / Discovery Engine API).
- Does **not** add tool-spec introspection to the registration (Phase 1 ships `NO_SPEC`).
- Does **not** uncomment the Pattern C Terraform module in dev/staging environments (prerequisite
  for production use; tracked separately).

---

## User Stories

### US1 — Enable Agent Registry API (P1)

**As** the CI pipeline,  
**I want** `agentregistry.googleapis.com` to be enabled in dev and staging,  
**so that** registration calls are not rejected with "API not enabled".

**Acceptance criteria**:
- `google_project_service "agent_registry"` resource exists in
  `terraform/environments/dev/main.tf` and `terraform/environments/staging/main.tf`.
- `terraform validate` passes on both environments.

---

### US2 — IAM grant for CI pipeline (P1)

**As** the CI pipeline service account (`ci-pipeline-sa`),  
**I want** `roles/agentregistry.editor` on the project,  
**so that** I can call `POST /v1alpha/.../services` without a 403.

**Acceptance criteria**:
- `google_project_iam_member "ci_agent_registry_editor"` exists in
  `terraform/modules/iam/main.tf`.
- `terraform validate` passes.

---

### US3 — Registration script (P1, TDD)

**As** an operator running a deploy,  
**I want** to call `scripts/register_mcp_server.py --mcp-server-url <url>`,  
**so that** the Pattern C server appears in Agent Registry.

**Acceptance criteria**:
- Contract test for the payload builder is written and passes (RED before GREEN).
- Script accepts `--project-id`, `--location`, `--mcp-server-url`, `--display-name`,
  `--description`.
- Script calls `POST https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/services`.
- Script prints the created service resource name on success.
- Script exits non-zero on HTTP error.
- Unit test covers payload construction without live GCP calls.

---

### US4 — CI workflow step (P1)

**As** the CI pipeline,  
**I want** `deploy.yml` to call `register_mcp_server.py` after the infrastructure deploy,  
**so that** Agent Registry is updated on every deploy without manual intervention.

**Acceptance criteria**:
- A `register-mcp-server` job exists in `deploy.yml`, running after `deploy-infra`.
- The job is conditional on `vars.MCP_SERVER_URL != ''` (skip gracefully when
  Pattern C module is not yet activated in an environment).
- The job uses the same WIF auth pattern as other jobs.

---

## Success Criteria

| Criterion | Measurable outcome |
|-----------|-------------------|
| API enabled | `gcloud services list --enabled` includes `agentregistry.googleapis.com` in dev/staging after `terraform apply` |
| IAM correct | `ci-pipeline-sa` can call Agent Registry API without 403 |
| Script works | `register_mcp_server.py --help` exits 0; payload contract test passes |
| CI green | All jobs in `ci.yml` pass after this branch merges |
| Workflow wired | `register-mcp-server` job appears in `deploy.yml`; skips cleanly when `MCP_SERVER_URL` not set |

---

## Edge Cases

1. **Duplicate registration** — calling the script twice for the same display name should not
   crash; the response will be a new service resource (Agent Registry allows multiple registrations
   with the same display name but different resource IDs).
2. **Pattern C module commented out** — the job in `deploy.yml` MUST be conditional so it skips
   without error when `MCP_SERVER_URL` is not set.
3. **Invalid URL** — the script does not validate URL format beyond non-empty check; Agent Registry
   returns a 400 with a descriptive error.
4. **API in preview** — the `v1alpha` version string is pinned in the URL; a version bump would
   require a script update.
