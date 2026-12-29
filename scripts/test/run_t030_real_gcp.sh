#!/usr/bin/env bash
#
# T030 — Upgrade-path no-op plan real-GCP test for feature 010-shared-vpc-support.
#
# Proves SC-002: applying staging with the pre-010 module code and then re-planning
# with the 010 module code against the same real GCP state produces "No changes"
# (zero resource churn). This is the authoritative test for backwards compatibility.
#
# Usage:
#   TF_VAR_project_id=<service-project> scripts/test/run_t030_real_gcp.sh
#
# Optional env vars:
#   TF_IMPERSONATE_SA     default: terraform-automation@<project>.iam.gserviceaccount.com
#   REGION                default: us-central1
#   TEST_VPC_NAME         default: t030-test-vpc
#   FEATURE_BRANCH        default: 010-shared-vpc-support
#   MAIN_BRANCH           default: main
#   WORKTREE_PATH         default: /tmp/t030-worktree-<pid>
#   KEEP_VPC              if set, do NOT delete the test VPC on cleanup
#
# Requires:
#   - ADC authenticated (gcloud auth application-default login)
#   - iam.serviceAccountTokenCreator on $TF_IMPERSONATE_SA
#   - The feature branch's changes MUST be committed (T030 compares committed
#     state between MAIN_BRANCH and FEATURE_BRANCH). The script aborts if the
#     current branch has uncommitted tracked changes.
#
# The script:
#   1. Verifies prereqs (auth, git state, tools)
#   2. Creates a temporary VPC in the service project
#   3. Creates a scratch git worktree on MAIN_BRANCH
#   4. Runs `terraform apply` (single-project mode) in that worktree
#   5. Switches the worktree to FEATURE_BRANCH
#   6. Re-runs `terraform init -upgrade && terraform plan -detailed-exitcode`
#   7. Asserts exit code 0 (== "No changes")
#   8. Destroys terraform resources and deletes the temp VPC
#
# Cleanup is handled by an EXIT trap so resources tear down even on failure.

set -euo pipefail

# ----- Config -----
: "${TF_VAR_project_id:?TF_VAR_project_id must be set to the service project ID (e.g. my-gcp-project)}"
# Set TF_IMPERSONATE_SA="" (empty string) to use the caller's own credentials
# instead of impersonating a service account. Useful when running as a project
# owner who already holds all required roles directly.
TF_IMPERSONATE_SA="${TF_IMPERSONATE_SA-terraform-automation@${TF_VAR_project_id}.iam.gserviceaccount.com}"
REGION="${REGION:-us-central1}"
TEST_VPC_NAME="${TEST_VPC_NAME:-t030-test-vpc}"
FEATURE_BRANCH="${FEATURE_BRANCH:-010-shared-vpc-support}"
MAIN_BRANCH="${MAIN_BRANCH:-main}"
WORKTREE_PATH="${WORKTREE_PATH:-/tmp/t030-worktree-$$}"

REPO_ROOT="$(git rev-parse --show-toplevel)"
NETWORK_SELF_LINK="projects/${TF_VAR_project_id}/global/networks/${TEST_VPC_NAME}"

VPC_CREATED=""
TERRAFORM_APPLIED=""

log()  { echo "[$(date +%H:%M:%S)] $*" >&2; }
die()  { log "ERROR: $*"; exit 1; }
hr()   { echo "────────────────────────────────────────────────────────────" >&2; }

# ----- Cleanup trap -----
cleanup() {
  local ec=$?
  hr
  log "Cleanup starting (script exit code $ec)..."

  if [[ -n "$TERRAFORM_APPLIED" ]] && [[ -d "${WORKTREE_PATH}/terraform/environments/staging" ]]; then
    log "Running terraform destroy..."
    local impersonate_env=()
    if [[ -n "$TF_IMPERSONATE_SA" ]]; then
      impersonate_env=(env "GOOGLE_IMPERSONATE_SERVICE_ACCOUNT=${TF_IMPERSONATE_SA}")
    fi
    ( cd "${WORKTREE_PATH}/terraform/environments/staging" && \
      "${impersonate_env[@]}" terraform destroy -auto-approve -input=false \
        -var="project_id=${TF_VAR_project_id}" \
        -var="host_project_id=" \
        -var="network_self_link=${NETWORK_SELF_LINK}" \
        -var="region=${REGION}" ) \
      || log "terraform destroy failed — may need manual cleanup in ${TF_VAR_project_id}"
  fi

  if [[ -d "$WORKTREE_PATH" ]]; then
    log "Removing scratch worktree ${WORKTREE_PATH}..."
    git worktree remove --force "$WORKTREE_PATH" 2>/dev/null || rm -rf "$WORKTREE_PATH"
  fi

  if [[ -n "$VPC_CREATED" ]] && [[ -z "${KEEP_VPC:-}" ]]; then
    log "Deleting test VPC ${TEST_VPC_NAME}..."
    local delete_flag=()
    if [[ -n "$TF_IMPERSONATE_SA" ]]; then
      delete_flag=(--impersonate-service-account="$TF_IMPERSONATE_SA")
    fi
    gcloud compute networks delete "$TEST_VPC_NAME" \
      --project="$TF_VAR_project_id" --quiet \
      "${delete_flag[@]}" \
      2>/dev/null || log "VPC delete failed — clean up manually if needed"
  elif [[ -n "$VPC_CREATED" ]]; then
    log "KEEP_VPC set — leaving ${TEST_VPC_NAME} in place"
  fi

  hr
  log "Cleanup done. Script exit code: $ec"
  exit $ec
}
trap cleanup EXIT

# ----- Pre-flight -----
hr
log "T030 real-GCP upgrade-path test"
log "Service project:    ${TF_VAR_project_id}"
log "Impersonation SA:   ${TF_IMPERSONATE_SA}"
log "Region:             ${REGION}"
log "Test VPC:           ${TEST_VPC_NAME}"
log "Main branch:        ${MAIN_BRANCH}"
log "Feature branch:     ${FEATURE_BRANCH}"
log "Scratch worktree:   ${WORKTREE_PATH}"
hr

log "Checking tooling..."
command -v gcloud    >/dev/null || die "gcloud CLI required"
command -v terraform >/dev/null || die "terraform CLI required"
command -v git       >/dev/null || die "git required"

log "Checking git state..."
cd "$REPO_ROOT"

MAIN_SHA="$(git rev-parse "$MAIN_BRANCH")"
BRANCH_SHA="$(git rev-parse "$FEATURE_BRANCH")"
if [[ "$MAIN_SHA" == "$BRANCH_SHA" ]]; then
  die "${MAIN_BRANCH} and ${FEATURE_BRANCH} point at the same commit (${MAIN_SHA:0:8}) — nothing to test. Commit your feature changes first."
fi
log "Branch delta verified: ${MAIN_SHA:0:8} (${MAIN_BRANCH}) != ${BRANCH_SHA:0:8} (${FEATURE_BRANCH})"

# Note: uncommitted changes in the primary worktree are tolerated. The scratch
# worktree gets fresh checkouts from commit SHAs below, so primary-tree dirt
# does not affect what terraform sees in the worktree.

if [[ -n "$TF_IMPERSONATE_SA" ]]; then
  log "Checking service account impersonation (${TF_IMPERSONATE_SA})..."
  if ! gcloud auth print-access-token \
         --impersonate-service-account="$TF_IMPERSONATE_SA" >/dev/null 2>&1; then
    die "Cannot impersonate ${TF_IMPERSONATE_SA}. Verify iam.serviceAccountTokenCreator. Or set TF_IMPERSONATE_SA='' to use your own credentials."
  fi
  export GOOGLE_IMPERSONATE_SERVICE_ACCOUNT="$TF_IMPERSONATE_SA"
else
  log "TF_IMPERSONATE_SA is empty — using caller's own credentials ($(gcloud config get-value account))"
fi

if [[ -e "$WORKTREE_PATH" ]]; then
  die "Worktree path ${WORKTREE_PATH} already exists. Remove it or set WORKTREE_PATH."
fi

# When TF_IMPERSONATE_SA is empty, gcloud uses the caller's own credentials.
gcloud_impersonate_flag=()
if [[ -n "$TF_IMPERSONATE_SA" ]]; then
  gcloud_impersonate_flag=(--impersonate-service-account="$TF_IMPERSONATE_SA")
fi

# ----- Enable service project APIs (idempotent) -----
hr
log "Enabling compute.googleapis.com + dns.googleapis.com on ${TF_VAR_project_id}..."
gcloud services enable compute.googleapis.com dns.googleapis.com \
  --project="$TF_VAR_project_id" \
  "${gcloud_impersonate_flag[@]}"

# ----- Create or reuse the test VPC -----
hr
if gcloud compute networks describe "$TEST_VPC_NAME" \
     --project="$TF_VAR_project_id" \
     "${gcloud_impersonate_flag[@]}" \
     >/dev/null 2>&1; then
  log "VPC ${TEST_VPC_NAME} already exists in ${TF_VAR_project_id} — reusing (will NOT delete on cleanup unless this run created it)"
else
  log "Creating VPC ${TEST_VPC_NAME} in ${TF_VAR_project_id}..."
  gcloud compute networks create "$TEST_VPC_NAME" \
    --subnet-mode=custom \
    --project="$TF_VAR_project_id" \
    "${gcloud_impersonate_flag[@]}"
  VPC_CREATED=1
fi

# ----- Scratch worktree on main (detached HEAD at main SHA) -----
# Using the SHA (not branch name) avoids "branch already checked out" errors
# if main happens to be checked out in another worktree.
hr
log "Creating scratch worktree at ${WORKTREE_PATH} (detached at ${MAIN_SHA:0:8}, ${MAIN_BRANCH})..."
git worktree add --detach "$WORKTREE_PATH" "$MAIN_SHA"

# ----- Apply on main -----
hr
log "terraform apply on ${MAIN_BRANCH} code (single-project mode)..."
cd "${WORKTREE_PATH}/terraform/environments/staging"
terraform init -backend=false -input=false -upgrade

terraform apply -auto-approve -input=false \
  -var="project_id=${TF_VAR_project_id}" \
  -var="host_project_id=" \
  -var="network_self_link=${NETWORK_SELF_LINK}" \
  -var="region=${REGION}"

TERRAFORM_APPLIED=1

# ----- Switch worktree to feature branch SHA (detached) -----
# Using the SHA avoids conflicting with the primary worktree, which is likely
# checked out on ${FEATURE_BRANCH} itself.
hr
log "Switching scratch worktree to ${BRANCH_SHA:0:8} (${FEATURE_BRANCH})..."
git -C "$WORKTREE_PATH" checkout --detach "$BRANCH_SHA"

# ----- Re-plan -----
hr
log "terraform init -upgrade on ${FEATURE_BRANCH} code..."
terraform init -input=false -upgrade

log "terraform plan -detailed-exitcode — expecting 'No changes' (exit code 0)..."
set +e
terraform plan -input=false -detailed-exitcode \
  -var="project_id=${TF_VAR_project_id}" \
  -var="host_project_id=" \
  -var="network_self_link=${NETWORK_SELF_LINK}" \
  -var="region=${REGION}"
PLAN_EC=$?
set -e

hr
case "$PLAN_EC" in
  0)
    log "✅ PASS — terraform plan reported no changes."
    log "T030 / SC-002 (upgrade-path no-op plan) VERIFIED."
    ;;
  2)
    log "❌ FAIL — terraform plan shows changes. Upgrade is NOT a no-op."
    die "T030 assertion failed (detailed-exitcode returned 2)."
    ;;
  *)
    die "terraform plan errored with exit code ${PLAN_EC}."
    ;;
esac

# Explicit destroy now so cleanup trap doesn't do it again
hr
log "Destroying test resources..."
terraform destroy -auto-approve -input=false \
  -var="project_id=${TF_VAR_project_id}" \
  -var="host_project_id=" \
  -var="network_self_link=${NETWORK_SELF_LINK}" \
  -var="region=${REGION}"

TERRAFORM_APPLIED=""  # signal cleanup trap: already destroyed

hr
log "🎉 T030 complete — pass."
