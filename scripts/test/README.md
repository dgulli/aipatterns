---
path: scripts/test
purpose: Real-GCP integration test scripts that apply staging, verify behavior, and destroy — for feature validation beyond offline CI checks.
languages: [bash]
entry_points:
  - kind: script
    name: scripts/test/run_t030_real_gcp.sh
    example: "TF_VAR_project_id=my-gcp-project bash scripts/test/run_t030_real_gcp.sh"
  - kind: script
    name: scripts/test/run_shared_vpc_real_gcp.sh
    example: "TF_VAR_project_id=my-gcp-project TF_VAR_host_project_id=my-host-project bash scripts/test/run_shared_vpc_real_gcp.sh"
depends_on:
  - terraform
  - shellcheck
related:
  - scripts
  - scripts/ci
  - terraform/environments/staging
  - specs/010-shared-vpc-support
generated_by: technical-writer:technical-writer
generated_at: 2026-04-22
---

# Real-GCP Integration Test Scripts

## Purpose

This folder holds one-shot shell scripts that apply the `terraform/environments/staging/` stack against a real GCP sandbox, assert specific behaviour via `gcloud`, and destroy the resulting resources. They are used for manual validation of feature branches whose correctness cannot be proven by offline `terraform validate` or `terraform plan` alone — primarily the Shared VPC support delivered in feature `010-shared-vpc-support`. Scripts here are complementary to, not a replacement for, the offline checks under `scripts/ci/`: pass those first, then run these to exercise the same code against live Google Cloud.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `run_t030_real_gcp.sh` | script | Upgrade-path no-op plan test. Creates a scratch `git worktree` on `main`, runs `terraform apply` (single-project mode) in the service project, switches the worktree to the feature branch, runs `terraform plan -detailed-exitcode`, and asserts exit code 0 ("No changes"). Proves SC-002 from `specs/010-shared-vpc-support/spec.md`. |
| `run_shared_vpc_real_gcp.sh` | script | Full Shared VPC apply test. Grants the service project's `terraform-automation` SA four cross-project roles on the host project, enables Shared VPC, associates the service project, creates a dedicated `ai-platform-shared-test` VPC, runs `terraform apply` (Shared VPC mode), verifies resource placement via `gcloud`, then destroys. Proves SC-001. |

## Usage

Run from the repository root. Both scripts are idempotent and use `set -euo pipefail` plus an `EXIT` trap so interrupted runs still clean up.

```bash
# Upgrade-path no-op plan (single-project mode, one project)
export TF_VAR_project_id=my-gcp-project
bash scripts/test/run_t030_real_gcp.sh
```

The `run_t030_real_gcp.sh` script requires the feature branch's changes to be **committed** — it compares the committed state of `main` against the committed state of the feature branch. The script aborts with a clear message if the working tree has uncommitted tracked changes or if both branches point at the same commit.

```bash
# Full Shared VPC apply + verify + destroy (two projects)
export TF_VAR_project_id=my-gcp-project
export TF_VAR_host_project_id=my-host-project
bash scripts/test/run_shared_vpc_real_gcp.sh
```

The `run_shared_vpc_real_gcp.sh` script performs the host-project bootstrap itself (cross-project IAM grants, Shared VPC enablement, service-project association, test-VPC creation). The running principal must hold `roles/resourcemanager.projectIamAdmin` and `roles/compute.networkAdmin` on the host project, plus `roles/compute.xpnAdmin` at organisation level (or `roles/compute.xpnHost` on the host project), for the bootstrap steps to succeed.

### Cleanup knobs (both scripts)

- `KEEP_VPC=1` leaves the test VPC in place after the run.
- `SKIP_DESTROY=1` skips the final `terraform destroy` — resources remain for manual inspection.
- `KEEP_IAM_GRANTS` defaults to set in `run_shared_vpc_real_gcp.sh`; unset it to revert the four cross-project grants on cleanup (only safe if the grants did not pre-exist).

## Dependencies & Environment

- **Tools**: `gcloud`, `terraform` (>= 1.5), `git`, `python3` (used for small JSON parsing in the Shared VPC verification step), `shellcheck` (development only).
- **Env vars**: `TF_VAR_project_id` (required, service project), `TF_VAR_host_project_id` (required for the Shared VPC script only), `TF_IMPERSONATE_SA`, `REGION`, `TEST_VPC_NAME`, `FEATURE_BRANCH`, `MAIN_BRANCH`, `WORKTREE_PATH`, `KEEP_VPC`, `KEEP_IAM_GRANTS`, `SKIP_DESTROY`. Project IDs are never written to repo files — the scripts read them from env only.
- **GCP APIs / IAM**: Both scripts impersonate `terraform-automation@<service-project>.iam.gserviceaccount.com`; the running user needs `roles/iam.serviceAccountTokenCreator` on that service account. `run_shared_vpc_real_gcp.sh` additionally needs `roles/resourcemanager.projectIamAdmin`, `roles/compute.networkAdmin`, and `roles/compute.xpnAdmin` (or `roles/compute.xpnHost` on the host project) against the host project.

## Related Folders

- Parent: [`scripts`](../README.md) — top-level automation scripts.
- Sibling: [`scripts/ci`](../ci/README.md) — offline CI reproductions that run before these real-GCP tests.
- Stack under test: [`terraform/environments/staging`](../../terraform/environments/staging/README.md) — both scripts apply this root module.
- Specification: [`specs/010-shared-vpc-support`](../../specs/010-shared-vpc-support/) — SC-001 and SC-002 are the contracts these scripts verify.

## Conventions & Gotchas

- Project IDs NEVER appear in repo files. The scripts read `TF_VAR_project_id` and `TF_VAR_host_project_id` from the environment, and tfvars files are already excluded by the repository `.gitignore`.
- `EXIT` traps handle cleanup. Ctrl-C and partial failures still run `terraform destroy`, delete the test VPC (unless `KEEP_VPC` is set), and remove scratch worktrees. A failed cleanup is reported but does not mask the original error.
- `run_t030_real_gcp.sh` uses `git worktree add` rather than `git checkout` so the developer's primary worktree is never disturbed. Uncommitted changes on the feature branch make the script abort, because the scratch worktree would check out the same committed code as `main` and the comparison would be meaningless.
- Bootstrap steps in `run_shared_vpc_real_gcp.sh` are idempotent (check-then-do). Re-running after a partial failure only performs the steps that are still needed.
