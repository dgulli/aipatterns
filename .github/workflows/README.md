---
path: .github/workflows
purpose: GitHub Actions workflows for CI, deployment, and agent evaluation per constitution §VII.
languages: [yaml]
entry_points:
  - kind: workflow
    name: ci.yml
    example: "on: [push, pull_request] to main"
  - kind: workflow
    name: deploy.yml
    example: "workflow_dispatch"
  - kind: workflow
    name: evaluate.yml
    example: "workflow_dispatch"
depends_on:
  - actions/checkout
  - astral-sh/setup-uv
  - hashicorp/setup-terraform
  - google-github-actions/auth
related:
  - .github
  - .github/actions/guardrails
  - scripts/ci
  - terraform
  - src
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# GitHub Actions Workflows

## Purpose

This folder holds the three GitHub Actions workflows mandated by the AIPatterns constitution §VII: `ci.yml` (lint, guardrails, tests, terraform validate/fmt), `deploy.yml` (terraform apply, agent deploy, Gemini Enterprise registration), and `evaluate.yml` (agent evaluation against deployed Agent Engine resources). Each workflow has a corresponding local reproduction script under `scripts/ci/` so developers can run the same checks before pushing.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `ci.yml` | workflow | Runs on push and PR to `main`. Jobs: `lint` (ruff + shellcheck), `terraform` (fmt + validate), `guardrails` (pattern verifier), `test` (pytest), and a conditional `terraform-plan` job for PRs when WIF credentials are configured. |
| `deploy.yml` | workflow | Manual `workflow_dispatch` with `agent_dir`, `display_name`, and `environment` inputs. Jobs: `deploy-infra` (terraform apply), `deploy-agent` (`scripts/deploy_agent.py`), and `register-agent` (`scripts/register_agent.py`, gated on `vars.GEMINI_APP_ID`). |
| `evaluate.yml` | workflow | Manual `workflow_dispatch` with `test_cases` and `agent_engine_id` inputs. Runs `scripts/run_evaluation.py` against a deployed Agent Engine resource. |

## Usage

`ci.yml` triggers automatically on every push and pull request targeting `main`; no manual action is required. `deploy.yml` and `evaluate.yml` are manual-only and triggered from the GitHub Actions UI or the `gh` CLI.

Trigger a deploy from the CLI:

```bash
gh workflow run deploy.yml \
  --ref main \
  -f agent_dir=src/archetypes/foundational \
  -f display_name="Foundational Agent" \
  -f environment=dev
```

Trigger an evaluation run:

```bash
gh workflow run evaluate.yml \
  --ref main \
  -f test_cases=src/evaluation/test_cases/foundational.yaml \
  -f agent_engine_id=<reasoning-engine-id>
```

Reproduce the CI suite locally before pushing:

```bash
bash scripts/ci/run_ci.sh
```

The local reproduction scripts under `scripts/ci/` mirror the jobs in `ci.yml` (ruff, shellcheck, terraform fmt/validate, pattern verifier, pytest) so a clean run locally indicates the GitHub Actions run will also pass.

## Dependencies & Environment

- **External actions**: `actions/checkout@v4`, `astral-sh/setup-uv@v4`, `hashicorp/setup-terraform@v3`, `google-github-actions/auth@v2`
- **Tools**: `uv`, `ruff`, `shellcheck`, `terraform` (>= 1.5), `pytest`
- **Runner image**: `ubuntu-latest` for every job
- **Env vars**: `PROJECT_ID` (`vars.GCP_PROJECT_ID`), `REGION` (`us-central1`) — defined inline in each workflow
- **Secrets**: `WIF_PROVIDER` (Workload Identity Federation provider resource), `CI_SERVICE_ACCOUNT` (GCP service account email used by WIF). Required for `deploy.yml` and `evaluate.yml`; `ci.yml`'s `terraform-plan` job is gated on `WIF_PROVIDER` being present and skips cleanly otherwise.
- **Repository variables**: `GEMINI_APP_ID` — when set, enables the `register-agent` job in `deploy.yml`.
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`), Discovery Engine API (for Gemini Enterprise registration), and Terraform-managed APIs in the target environment. The CI service account requires roles sufficient to apply terraform in `terraform/environments/<env>` and to create reasoning engines.

## Related Folders

- Parent: [`.github`](../) — repo-level GitHub configuration.
- [`.github/actions/guardrails`](../actions/guardrails/) — the pattern verifier invoked by the `guardrails` job in `ci.yml`.
- [`scripts/ci`](../../scripts/ci/) — local reproductions of every CI job, per the constitution rule that every workflow has a local script.
- [`terraform`](../../terraform/) — the `environments/` subfolders applied by `deploy.yml` and validated by `ci.yml`.
- [`src`](../../src/) — the agent and archetype source consumed by `deploy.yml` and exercised by `ci.yml`'s `test` job.

## Conventions & Gotchas

- Constitution §VII requires every workflow to have a corresponding local script under `scripts/ci/`. Do not add a workflow without also adding its local reproduction.
- Workflows MUST NOT use `continue-on-error: true` to mask failing steps. Conditional skipping (e.g. the `terraform-plan` job's `WIF_PROVIDER` check) is acceptable; silent failure is not.
- A task that creates or modifies a workflow is not complete until the run is verified green in the actual GitHub Actions environment — passing locally is necessary but not sufficient.
- `deploy.yml` reads `terraform/environments/<environment>/terraform.tfvars`; ensure that file exists in the target environment before dispatching.
- The `register-agent` job is skipped unless the repository variable `GEMINI_APP_ID` is set; this is intentional so the workflow degrades gracefully in environments without Gemini Enterprise.
