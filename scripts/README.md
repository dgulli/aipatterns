---
path: scripts
purpose: Automation glue for deploying, registering, evaluating, and federating identity for ADK agents on Vertex AI Agent Runtime and Gemini Enterprise.
languages: [bash, python]
entry_points:
  - kind: script
    name: scripts/deploy_agent.py
    example: "uv run python scripts/deploy_agent.py --agent-dir src/archetypes/foundational --project-id my-gcp-project --region us-central1 --display-name 'Foundational Agent'"
  - kind: script
    name: scripts/register_agent.py
    example: "uv run python scripts/register_agent.py --project-id my-gcp-project --app-id my-gemini-app --agent-name 'Foundational Agent' --reasoning-engine-id 12345"
  - kind: script
    name: scripts/deregister_agent.py
    example: "uv run python scripts/deregister_agent.py --project-id my-gcp-project --app-id my-gemini-app --agent-id AGENT_ID"
  - kind: script
    name: scripts/run_evaluation.py
    example: "uv run python scripts/run_evaluation.py --test-cases src/evaluation/test_cases/foundational.yaml --agent-engine-id RESOURCE_ID --project-id my-gcp-project"
  - kind: script
    name: scripts/compare_adk_vs_agy.py
    example: "uv run --group agy python scripts/compare_adk_vs_agy.py --live --deepeval --project-id my-gcp-project"
  - kind: script
    name: scripts/setup-wif.sh
    example: "bash scripts/setup-wif.sh my-gcp-project dgulli/aipatterns"
depends_on:
  - uv
  - gcloud
  - gh
  - google-cloud-aiplatform
  - httpx
  - google-auth
related:
  - ../
  - scripts/ci
  - terraform
  - src
generated_by: technical-writer:technical-writer
generated_at: 2026-04-25
---

# Scripts

## Purpose

This folder holds the operational glue that takes ADK agents from source code to a running, registered, and evaluated deployment. The Python scripts wrap library code under `src/` to deploy agents to Vertex AI Agent Runtime, register them with Gemini Enterprise via the Discovery Engine API, deregister them, and run evaluation suites against deployed instances. The single Bash script bootstraps Workload Identity Federation so GitHub Actions can impersonate a service account in GCP without long-lived keys. Reproducible CI shell wrappers live in the `ci/` subfolder.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `deploy_agent.py` | python script | Deploys an ADK agent from a source directory to Vertex AI Agent Runtime using the deploy-from-source method; exports `uv` lockfile to `requirements.txt` and prints the resulting reasoning-engine resource name. |
| `register_agent.py` | python script | Registers a deployed reasoning engine with a Gemini Enterprise app through the Discovery Engine API, delegating auth and URL building to `src.agent_registration`. |
| `deregister_agent.py` | python script | Removes a previously registered agent from a Gemini Enterprise app via `src.agent_registration.deregister.deregister_agent`. |
| `run_evaluation.py` | python script | Loads YAML test cases, opens a streaming session against a deployed Agent Runtime, and runs `src.evaluation.runner.run_evaluation`; exits non-zero on any failed case. |
| `compare_adk_vs_agy.py` | python script | Benchmarks the Core 4 ADK agents against their Antigravity (AGY) SDK replicas in `src/agy_comparison/` (static AST SLOC/guardrails, live `gemini-3.8-flash` telemetry, DeepEval Gemini judge metrics, and 12-query `graph` macro-F1). |
| `setup-wif.sh` | bash script | Idempotently provisions a Workload Identity Federation pool, OIDC provider, CI service account, IAM role bindings, and (optionally) GitHub repo secrets for the `dgulli/aipatterns` repo. |
| `ci/` | subfolder | Shell wrappers (`deploy.sh`, `lint.sh`, `register.sh`, `security_scan.sh`, `test.sh`, `verify_folder_readmes.sh`) that reproduce CI steps locally. See `scripts/ci/README.md`. |

## Usage

Deploy an archetype to Agent Runtime, then register it with a Gemini Enterprise app:

```bash
# 1. Deploy the agent — captures RESOURCE_NAME on the last printed line.
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id my-gcp-project \
  --region us-central1 \
  --display-name "Foundational Agent"

# 2. Register the deployed reasoning engine with a Gemini Enterprise app.
uv run python scripts/register_agent.py \
  --project-id my-gcp-project \
  --app-id my-gemini-app \
  --agent-name "Foundational Agent" \
  --reasoning-engine-id 12345 \
  --region us-central1

# 3. Run the evaluation suite against the deployed engine.
uv run python scripts/run_evaluation.py \
  --test-cases src/evaluation/test_cases/foundational.yaml \
  --agent-engine-id 12345 \
  --project-id my-gcp-project

# 4. (One-time) Provision Workload Identity Federation for CI.
bash scripts/setup-wif.sh my-gcp-project dgulli/aipatterns
```

## Dependencies & Environment

- **External libraries**: `google-cloud-aiplatform[agent_engines,adk]` (Agent Runtime client), `httpx` (Discovery Engine REST calls), `google-auth` (token minting via `src.agent_registration.auth`).
- **Tools**: `uv` (Python runner and lockfile exporter — `deploy_agent.py` shells out to `uv export`), `gcloud` (required by `setup-wif.sh`), `gh` (optional, for setting GitHub Actions secrets from `setup-wif.sh`).
- **Env vars**: Standard Application Default Credentials must be available (`gcloud auth application-default login`) so `google-auth` and the Vertex AI client can mint tokens. `setup-wif.sh` requires an interactive `gcloud auth login` session.
- **GCP APIs / IAM**: `aiplatform.googleapis.com`, `discoveryengine.googleapis.com`, `iam.googleapis.com`, `iamcredentials.googleapis.com`, `sts.googleapis.com`, `cloudresourcemanager.googleapis.com`, `run.googleapis.com`, `modelarmor.googleapis.com`. The CI service account created by `setup-wif.sh` is granted `roles/aiplatform.user`, `roles/discoveryengine.admin`, `roles/modelarmor.user`, `roles/run.admin`, and `roles/storage.admin`.

## Related Folders

- Parent: [`../`](../) — repository root.
- Child: [`scripts/ci`](./ci/) — CI step reproductions invoked by GitHub Actions and runnable locally.
- [`terraform`](../terraform/) — infrastructure that `setup-wif.sh` complements; `terraform plan` consumes the WIF identity provisioned here.
- [`src`](../src/) — library code these scripts drive: `src.agent_registration` (auth, register, deregister) and `src.evaluation.runner` (test loading and execution).

## Conventions & Gotchas

- All Bash scripts in this folder MUST start with `set -euo pipefail` per the project constitution; `setup-wif.sh` does. Add the same prologue to any new shell script before committing.
- `deploy_agent.py` writes a transient `requirements.txt` into the agent directory and unlinks it on success. If the script crashes mid-deploy, delete the stray file before retrying.
- `setup-wif.sh` is idempotent — it checks for existing pools, providers, and service accounts before creating them — but the IAM role grants are not gated and will be re-applied on every run.
- The Vertex region defaults to `us-central1` across the Python scripts. Override with `--region` when deploying elsewhere.
