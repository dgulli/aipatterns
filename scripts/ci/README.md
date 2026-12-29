---
path: scripts/ci
purpose: Local reproductions of GitHub Actions CI checks (constitution §VII requirement).
languages: [bash]
entry_points:
  - kind: script
    name: scripts/ci/lint.sh
    example: "bash scripts/ci/lint.sh"
  - kind: script
    name: scripts/ci/test.sh
    example: "bash scripts/ci/test.sh"
  - kind: script
    name: scripts/ci/security_scan.sh
    example: "bash scripts/ci/security_scan.sh"
  - kind: script
    name: scripts/ci/deploy.sh
    example: "bash scripts/ci/deploy.sh src/archetypes/foundational \"Foundational Agent\" dev"
  - kind: script
    name: scripts/ci/register.sh
    example: "bash scripts/ci/register.sh 1234567890 \"Foundational Agent\""
  - kind: script
    name: scripts/ci/verify_folder_readmes.sh
    example: "bash scripts/ci/verify_folder_readmes.sh"
depends_on:
  - shellcheck
  - uv
  - ruff
  - terraform
  - pytest
related:
  - scripts
  - .github/workflows
  - .
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# CI Reproduction Scripts

## Purpose

This folder holds the local equivalents of every check that runs in `.github/workflows/ci.yml`. The project constitution §VII requires that any workflow gating a pull request must be reproducible on a developer workstation, so every CI job (lint, terraform validation, security guardrails, tests, deploy, register) has a matching shell script here. Running these scripts before pushing produces the same pass/fail signal the GitHub Actions runners produce, which keeps PR feedback loops short and removes "works on my machine" surprises.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `lint.sh` | script | Runs `ruff check`, `ruff format --check`, `shellcheck` over `scripts/`, `terraform fmt -check`, and `terraform validate` for each `terraform/environments/*/` — mirrors the `lint` and `terraform` jobs in `ci.yml`. |
| `test.sh` | script | Runs `uv run pytest tests/ -v --tb=short` and forwards extra arguments — mirrors the `test` job in `ci.yml`. |
| `security_scan.sh` | script | Runs the guardrails `pattern_verifier.py` and (when `MODEL_ARMOR_TEMPLATE_ID` is set) `model_armor_check.py` — mirrors the `guardrails` job in `ci.yml`. |
| `deploy.sh` | script | Applies Terraform for the target environment, runs `scripts/deploy_agent.py`, and (when `GEMINI_APP_ID` is set) calls `scripts/register_agent.py`. Takes `<agent-dir> <display-name> [environment]`. |
| `register.sh` | script | Standalone agent registration via `scripts/register_agent.py`. Takes `<reasoning-engine-id> <display-name>`; requires `GEMINI_APP_ID`. |
| `verify_folder_readmes.sh` | script | Validates per-folder `README.md` files against `specs/008-folder-readmes/contracts/readme-schema.md`. Implements checks V-1 (file exists), V-2 (frontmatter delimiters), V-3 (required fields), V-4 (`path` matches folder), V-5 (`generated_by` literal), V-6 (section ordering), V-7 (referenced filenames resolve), V-8 (Python imports resolve), V-9 (`depends_on` entries exist), V-10 (parent README linked), and V-11 (no pre-existing README modified). |

## Usage

Run any script from the repository root. Each script uses `set -euo pipefail`, so the first failing command exits non-zero.

```bash
# Reproduce the full lint job (Python + Bash + Terraform)
bash scripts/ci/lint.sh

# Run the test suite the same way CI does
bash scripts/ci/test.sh

# Run the guardrails the security job runs
bash scripts/ci/security_scan.sh

# Validate every folder README against the schema contract
bash scripts/ci/verify_folder_readmes.sh

# Validate just one folder
bash scripts/ci/verify_folder_readmes.sh scripts/ci

# Deploy the foundational archetype to dev (terraform apply + deploy + register)
bash scripts/ci/deploy.sh src/archetypes/foundational "Foundational Agent" dev
```

`deploy.sh` and `register.sh` require `PROJECT_ID` to be set (fail fast when unset), default `REGION` to `us-central1`, and honour `GEMINI_APP_ID` (required only by `register.sh`; optional in `deploy.sh`). `security_scan.sh` honours `MODEL_ARMOR_TEMPLATE_ID`.

## Dependencies & Environment

- **External libraries**: none directly — Python work is delegated to scripts under `scripts/` and `.github/actions/guardrails/`.
- **Tools**: `uv` (drives `ruff`, `pytest`, and the Python helper scripts), `ruff`, `pytest`, `shellcheck`, `terraform`, `git` (used by `verify_folder_readmes.sh` for merge-base diffs and repo root discovery), `find`, `awk`, `grep`.
- **Env vars**: `PROJECT_ID`, `REGION`, `GEMINI_APP_ID`, `MODEL_ARMOR_TEMPLATE_ID` (all consumed only by the deploy / register / security flows).
- **GCP APIs / IAM**: `deploy.sh` and `register.sh` ultimately call Vertex AI Reasoning Engines and Gemini for Google Cloud APIs; the invoking principal needs `roles/aiplatform.user` and the registration scope on the target Gemini app.
- **Constitution**: every script in this folder begins with `#!/usr/bin/env bash` and `set -euo pipefail`, per the constitution §VII rule that local CI scripts fail fast on the first error.

## Related Folders

- Parent: [`scripts`](../) — sibling helper scripts (`deploy_agent.py`, `register_agent.py`, etc.) invoked by these CI wrappers.
- Authoritative workflows: [`.github/workflows`](../../.github/workflows/) — `ci.yml` defines the jobs these scripts mirror.
- Repository root: [`.`](../../) — `pyproject.toml`, `uv.lock`, and `terraform/` referenced by the scripts live here.
