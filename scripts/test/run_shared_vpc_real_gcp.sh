#!/usr/bin/env bash
#
# T024 / T036 — Real-GCP Shared VPC apply test for feature 010-shared-vpc-support.
#
# Applies staging/ in Shared VPC mode against a real host + service project pair,
# verifies resource placement via gcloud, then destroys. Intended for manual
# validation of the terraform's cross-project behavior (plan-only assertions live
# in tests/integration/test_shared_vpc_placement.py).
#
# This script bundles the prerequisite bootstrap (cross-project IAM grants,
# Shared VPC host enablement, service-project association, dedicated test VPC
# creation) so the caller can run a single command end-to-end. The running
# principal must have sufficient permissions to perform the bootstrap:
#
#   On the HOST project:
#     - roles/resourcemanager.projectIamAdmin (to grant the SA cross-project IAM)
#     - roles/compute.networkAdmin            (to create the dedicated VPC)
#     - organization-level roles/compute.xpnAdmin
#       OR roles/compute.xpnHost on the host project (to enable Shared VPC host)
#
#   On the SERVICE project:
#     - iam.serviceAccountTokenCreator on $TF_IMPERSONATE_SA
#
# Typical caller: admin@<org>, or a user the admin has granted the above to.
# The actual terraform apply is performed via impersonation of the service
# project's terraform-automation SA (matches production CI pattern).
#
# Usage:
#   TF_VAR_project_id=<service-project> TF_VAR_host_project_id=<host-project> \
#     scripts/test/run_shared_vpc_real_gcp.sh
#
# Optional env vars:
#   TF_IMPERSONATE_SA   default: terraform-automation@<service-project>.iam.gserviceaccount.com
#   REGION              default: us-central1
#   TEST_VPC_NAME       default: ai-platform-shared-test
#   KEEP_VPC            if set, do NOT delete the test VPC on cleanup
#   KEEP_IAM_GRANTS     if set (default), do NOT revert the cross-project IAM grants
#                       (set to empty to revert — risky if grants pre-existed)
#   SKIP_DESTROY        if set, skip `terraform destroy` (inspect resources manually)
#
# Safe to re-run: all bootstrap steps are idempotent (check-then-grant).

set -euo pipefail

# ----- Config -----
: "${TF_VAR_project_id:?TF_VAR_project_id (service project) must be set}"
: "${TF_VAR_host_project_id:?TF_VAR_host_project_id must be set}"

# Use `-` (not `:-`) so explicit empty value is respected: setting
# TF_IMPERSONATE_SA='' tells the script to use the caller's own credentials
# end-to-end (useful when running as a project owner with direct perms).
TF_IMPERSONATE_SA="${TF_IMPERSONATE_SA-terraform-automation@${TF_VAR_project_id}.iam.gserviceaccount.com}"
REGION="${REGION:-us-central1}"
TEST_VPC_NAME="${TEST_VPC_NAME:-ai-platform-shared-test}"
KEEP_IAM_GRANTS="${KEEP_IAM_GRANTS:-1}"
KEEP_VPC="${KEEP_VPC:-}"
SKIP_DESTROY="${SKIP_DESTROY:-}"
# Set SKIP_SHARED_VPC_SETUP=1 to skip formal Shared VPC host enablement
# and service-project association (steps 2 and 3). Useful when the caller
# lacks organization-level roles/compute.xpnAdmin (which project owners do
# not inherit — it must be granted at the org or folder level by an org admin).
# With this flag set, terraform apply still validates cross-project resource
# placement correctness (the point of T024/T036), but an agent actually
# deployed against the resulting infra would not be able to route via the
# network attachment at runtime without formal Shared VPC enablement.
SKIP_SHARED_VPC_SETUP="${SKIP_SHARED_VPC_SETUP:-}"

REPO_ROOT="$(git rev-parse --show-toplevel)"
NETWORK_SELF_LINK="projects/${TF_VAR_host_project_id}/global/networks/${TEST_VPC_NAME}"

HOST_ROLES=(
  "roles/compute.networkAdmin"
  # compute.securityAdmin is required on Shared VPC hosts specifically for
  # firewall CRUD — compute.networkAdmin grants only read on firewalls per
  # https://cloud.google.com/compute/docs/access/iam#compute.networkAdmin
  "roles/compute.securityAdmin"
  "roles/dns.admin"
  "roles/resourcemanager.projectIamAdmin"
  "roles/serviceusage.serviceUsageAdmin"
)

# Tracking for cleanup
VPC_CREATED=""
TERRAFORM_APPLIED=""
GRANTED_ROLES=()    # roles we added (for potential revert)
SHARED_VPC_ENABLED_BY_US=""
SERVICE_PROJECT_ASSOCIATED_BY_US=""

log()  { echo "[$(date +%H:%M:%S)] $*" >&2; }
warn() { log "WARN: $*"; }
die()  { log "ERROR: $*"; exit 1; }
hr()   { echo "────────────────────────────────────────────────────────────" >&2; }

# ----- Cleanup trap -----
cleanup() {
  local ec=$?
  hr
  log "Cleanup starting (script exit code $ec)..."

  if [[ -n "$TERRAFORM_APPLIED" ]] && [[ -z "$SKIP_DESTROY" ]]; then
    log "Running terraform destroy..."
    local destroy_env=()
    if [[ -n "$TF_IMPERSONATE_SA" ]]; then
      destroy_env=(env "GOOGLE_IMPERSONATE_SERVICE_ACCOUNT=${TF_IMPERSONATE_SA}")
    fi
    ( cd "${REPO_ROOT}/terraform/environments/staging" && \
      "${destroy_env[@]}" terraform destroy -auto-approve -input=false \
        -var="project_id=${TF_VAR_project_id}" \
        -var="host_project_id=${TF_VAR_host_project_id}" \
        -var="network_self_link=${NETWORK_SELF_LINK}" \
        -var="region=${REGION}" ) \
      || warn "terraform destroy failed — inspect manually"
  fi

  if [[ -n "$VPC_CREATED" ]] && [[ -z "$KEEP_VPC" ]]; then
    log "Deleting test VPC ${TEST_VPC_NAME}..."
    gcloud compute networks delete "$TEST_VPC_NAME" \
      --project="$TF_VAR_host_project_id" --quiet \
      2>/dev/null || warn "VPC delete failed — clean up manually"
  elif [[ -n "$VPC_CREATED" ]]; then
    log "KEEP_VPC set — leaving ${TEST_VPC_NAME} in place"
  fi

  if [[ -n "$SERVICE_PROJECT_ASSOCIATED_BY_US" ]] && [[ -z "$KEEP_IAM_GRANTS" ]]; then
    log "Disassociating ${TF_VAR_project_id} from Shared VPC host ${TF_VAR_host_project_id}..."
    gcloud compute shared-vpc associated-projects remove "$TF_VAR_project_id" \
      --host-project="$TF_VAR_host_project_id" \
      2>/dev/null || warn "service project disassociation failed"
  fi

  if [[ -n "$SHARED_VPC_ENABLED_BY_US" ]] && [[ -z "$KEEP_IAM_GRANTS" ]]; then
    log "Disabling Shared VPC on ${TF_VAR_host_project_id}..."
    gcloud compute shared-vpc disable "$TF_VAR_host_project_id" \
      2>/dev/null || warn "Shared VPC disable failed"
  fi

  if [[ -z "$KEEP_IAM_GRANTS" ]] && [[ ${#GRANTED_ROLES[@]} -gt 0 ]]; then
    log "Reverting ${#GRANTED_ROLES[@]} IAM grant(s) on ${TF_VAR_host_project_id}..."
    local role
    for role in "${GRANTED_ROLES[@]}"; do
      gcloud projects remove-iam-policy-binding "$TF_VAR_host_project_id" \
        --member="serviceAccount:${TF_IMPERSONATE_SA}" \
        --role="$role" --quiet >/dev/null 2>&1 \
        || warn "Failed to revert ${role}"
    done
  fi

  hr
  log "Cleanup done. Script exit code: $ec"
  exit $ec
}
trap cleanup EXIT

# ----- Pre-flight -----
hr
log "Shared VPC real-GCP apply test (T024 / T036)"
log "Service project:    ${TF_VAR_project_id}"
log "Host project:       ${TF_VAR_host_project_id}"
log "Impersonation SA:   ${TF_IMPERSONATE_SA}"
log "Region:             ${REGION}"
log "Test VPC:           ${TEST_VPC_NAME}"
hr

log "Checking tooling..."
command -v gcloud    >/dev/null || die "gcloud CLI required"
command -v terraform >/dev/null || die "terraform CLI required"
command -v python3   >/dev/null || die "python3 required (for verification step)"

if [[ -n "$TF_IMPERSONATE_SA" ]]; then
  log "Checking impersonation rights on ${TF_IMPERSONATE_SA}..."
  if ! gcloud auth print-access-token \
         --impersonate-service-account="$TF_IMPERSONATE_SA" >/dev/null 2>&1; then
    die "Cannot impersonate ${TF_IMPERSONATE_SA}. Grant your user iam.serviceAccountTokenCreator, or set TF_IMPERSONATE_SA='' to use your own credentials."
  fi
else
  log "TF_IMPERSONATE_SA is empty — using caller's own credentials ($(gcloud config get-value account))"
fi
# Note: bootstrap gcloud commands (steps 1-4 below) always run as the caller.
# They manipulate host-project IAM/Shared VPC/VPC — operations that need
# admin-level rights the terraform-automation SA doesn't (and shouldn't) hold.
# Only terraform apply (step 5) uses impersonation, via GOOGLE_IMPERSONATE_SERVICE_ACCOUNT.

# ----- Step 1: Grant cross-project IAM on host project (idempotent) -----
# Only needed when apply runs via service-account impersonation. When
# TF_IMPERSONATE_SA is empty (caller uses own creds), the caller already
# has the perms it needs via its direct IAM on the host project.
hr
if [[ -z "$TF_IMPERSONATE_SA" ]]; then
  log "Step 1/5: Skipped — no service account to grant roles to (caller uses own credentials)."
  log "         The running principal must already hold compute.networkAdmin, dns.admin,"
  log "         resourcemanager.projectIamAdmin, and serviceusage.serviceUsageAdmin (or roles/owner)"
  log "         on ${TF_VAR_host_project_id}."
else
  log "Step 1/5: Ensuring ${TF_IMPERSONATE_SA} has required roles on ${TF_VAR_host_project_id}..."
  EXISTING_ROLES="$(gcloud projects get-iam-policy "$TF_VAR_host_project_id" \
    --flatten='bindings[].members' \
    --filter="bindings.members:serviceAccount:${TF_IMPERSONATE_SA}" \
    --format='value(bindings.role)' 2>/dev/null | sort -u || true)"
  for role in "${HOST_ROLES[@]}"; do
    if echo "$EXISTING_ROLES" | grep -qx "$role"; then
      log "  ✓ ${role} already granted"
    else
      log "  + Granting ${role}..."
      if gcloud projects add-iam-policy-binding "$TF_VAR_host_project_id" \
           --member="serviceAccount:${TF_IMPERSONATE_SA}" \
           --role="$role" --condition=None >/dev/null 2>&1; then
        GRANTED_ROLES+=("$role")
      else
        die "Failed to grant ${role} on ${TF_VAR_host_project_id}. The running principal needs roles/resourcemanager.projectIamAdmin on the host project."
      fi
    fi
  done

  # Allow IAM propagation before downstream operations.
  log "Sleeping 30s for IAM propagation..."
  sleep 30
fi

# ----- Step 2: Enable Shared VPC on host (idempotent) -----
hr
if [[ -n "$SKIP_SHARED_VPC_SETUP" ]]; then
  log "Step 2/5: Skipped (SKIP_SHARED_VPC_SETUP set). Host project will not be formally"
  log "         marked as a Shared VPC host. terraform apply still validates placement."
else
  log "Step 2/5: Ensuring Shared VPC is enabled on ${TF_VAR_host_project_id}..."
  # shared-vpc get-host-project returns {} if this project is itself a host,
  # or a host-project pointer if it's a service project. Instead, list
  # service projects associated to the host project — succeeds only if it IS a host.
  if gcloud compute shared-vpc associated-projects list "$TF_VAR_host_project_id" \
       >/dev/null 2>&1; then
    log "  ✓ ${TF_VAR_host_project_id} is already a Shared VPC host"
  else
    log "  + Enabling Shared VPC host on ${TF_VAR_host_project_id}..."
    if gcloud compute shared-vpc enable "$TF_VAR_host_project_id" 2>&1; then
      SHARED_VPC_ENABLED_BY_US=1
    else
      die "Failed to enable Shared VPC host. Per Google docs, this requires roles/compute.xpnAdmin at org or folder level — project owner does NOT inherit this role. Either (a) ask an org admin to grant you compute.xpnAdmin on the org/folder, or (b) re-run with SKIP_SHARED_VPC_SETUP=1 to validate terraform apply placement without formal Shared VPC enablement."
    fi
  fi
fi

# ----- Step 3: Associate service project (idempotent) -----
hr
if [[ -n "$SKIP_SHARED_VPC_SETUP" ]]; then
  log "Step 3/5: Skipped (SKIP_SHARED_VPC_SETUP set)."
else
  log "Step 3/5: Ensuring ${TF_VAR_project_id} is associated as a Shared VPC service project..."
  if gcloud compute shared-vpc associated-projects list "$TF_VAR_host_project_id" \
       --format='value(id)' 2>/dev/null | grep -qx "$TF_VAR_project_id"; then
    log "  ✓ ${TF_VAR_project_id} is already associated"
  else
    log "  + Associating ${TF_VAR_project_id}..."
    if gcloud compute shared-vpc associated-projects add "$TF_VAR_project_id" \
         --host-project="$TF_VAR_host_project_id" 2>&1; then
      SERVICE_PROJECT_ASSOCIATED_BY_US=1
    else
      die "Failed to associate ${TF_VAR_project_id} as a service project. Same org-level permission requirement as Step 2 applies."
    fi
  fi
fi

# ----- Step 4: Create dedicated test VPC in host project (idempotent) -----
hr
log "Step 4/5: Ensuring VPC ${TEST_VPC_NAME} exists in ${TF_VAR_host_project_id}..."
if gcloud compute networks describe "$TEST_VPC_NAME" \
     --project="$TF_VAR_host_project_id" >/dev/null 2>&1; then
  log "  ✓ VPC ${TEST_VPC_NAME} already exists — reusing (will NOT delete on cleanup unless this run created it)"
else
  log "  + Creating VPC ${TEST_VPC_NAME} (custom subnet mode)..."
  gcloud compute networks create "$TEST_VPC_NAME" \
    --subnet-mode=custom \
    --project="$TF_VAR_host_project_id"
  VPC_CREATED=1
fi

# ----- Step 5: terraform apply (Shared VPC mode) -----
hr
log "Step 5/5: terraform apply in Shared VPC mode..."
if [[ -n "$TF_IMPERSONATE_SA" ]]; then
  export GOOGLE_IMPERSONATE_SERVICE_ACCOUNT="$TF_IMPERSONATE_SA"
fi

cd "${REPO_ROOT}/terraform/environments/staging"
terraform init -backend=false -input=false -upgrade

terraform apply -auto-approve -input=false \
  -var="project_id=${TF_VAR_project_id}" \
  -var="host_project_id=${TF_VAR_host_project_id}" \
  -var="network_self_link=${NETWORK_SELF_LINK}" \
  -var="region=${REGION}"

TERRAFORM_APPLIED=1

# ----- Verification via gcloud -----
hr
log "Verifying resource placement via gcloud..."
PASS_COUNT=0
FAIL_COUNT=0

assert_equals() {
  local label="$1" expected="$2" actual="$3"
  if [[ "$actual" == "$expected" ]]; then
    log "  ✓ ${label}: ${actual}"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    log "  ✗ ${label}: expected '${expected}', got '${actual}'"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

assert_contains() {
  local label="$1" needle="$2" haystack="$3"
  if [[ "$haystack" == *"$needle"* ]]; then
    log "  ✓ ${label}: contains '${needle}'"
    PASS_COUNT=$((PASS_COUNT + 1))
  else
    log "  ✗ ${label}: '${haystack}' missing '${needle}'"
    FAIL_COUNT=$((FAIL_COUNT + 1))
  fi
}

# 1. PSC subnet in host project, correct purpose + network
SUBNET_JSON="$(gcloud compute networks subnets describe psc-agent-engine-subnet \
  --region="$REGION" --project="$TF_VAR_host_project_id" --format=json)"
assert_equals "subnet.purpose" "PRIVATE" \
  "$(echo "$SUBNET_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("purpose",""))')"
assert_contains "subnet.network self-link references host project" \
  "projects/${TF_VAR_host_project_id}/global/networks/${TEST_VPC_NAME}" \
  "$(echo "$SUBNET_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("network",""))')"

# 2. DNS zone in host project
DNS_JSON="$(gcloud dns managed-zones describe agent-engine-internal \
  --project="$TF_VAR_host_project_id" --format=json)"
assert_equals "dns-zone.visibility" "private" \
  "$(echo "$DNS_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("visibility",""))')"
assert_equals "dns-zone.dnsName" "agents.internal." \
  "$(echo "$DNS_JSON" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("dnsName",""))')"

# 3. Network attachment in SERVICE project, references host subnet
NA_JSON="$(gcloud compute network-attachments describe agent-engine-network-attachment \
  --region="$REGION" --project="$TF_VAR_project_id" --format=json)"
NA_SUBNET="$(echo "$NA_JSON" | python3 -c 'import json,sys; v=json.load(sys.stdin); print(v.get("subnetworks",[""])[0])')"
assert_contains "network-attachment.subnetworks[0] points at host subnet" \
  "projects/${TF_VAR_host_project_id}/" "$NA_SUBNET"

# 4. Cross-project IAM: Vertex AI SA has networkUser + dns.peer on host
VERTEX_AI_SA_ROLES="$(gcloud projects get-iam-policy "$TF_VAR_host_project_id" \
  --flatten='bindings[].members' \
  --filter='bindings.members~"serviceAccount:service-.*@gcp-sa-aiplatform.iam.gserviceaccount.com"' \
  --format='value(bindings.role)' | sort -u)"
assert_contains "host IAM: Vertex AI SA has roles/compute.networkUser" \
  "roles/compute.networkUser" "$VERTEX_AI_SA_ROLES"
assert_contains "host IAM: Vertex AI SA has roles/dns.peer" \
  "roles/dns.peer" "$VERTEX_AI_SA_ROLES"

hr
log "Verification result: ${PASS_COUNT} passed, ${FAIL_COUNT} failed"
if [[ $FAIL_COUNT -gt 0 ]]; then
  die "Placement verification FAILED. Inspect resources manually before cleanup."
fi

# Explicit destroy (cleanup trap is belt-and-braces)
if [[ -z "$SKIP_DESTROY" ]]; then
  hr
  log "Destroying terraform-managed resources..."
  terraform destroy -auto-approve -input=false \
    -var="project_id=${TF_VAR_project_id}" \
    -var="host_project_id=${TF_VAR_host_project_id}" \
    -var="network_self_link=${NETWORK_SELF_LINK}" \
    -var="region=${REGION}"
  TERRAFORM_APPLIED=""  # signal cleanup trap: already destroyed
fi

hr
log "🎉 Shared VPC real-GCP test PASS (T024 / T036 verified)"
log "    Resources created: $((PASS_COUNT)) placement assertions validated"
log "    Cleanup: $([ -n "$SKIP_DESTROY" ] && echo "SKIP_DESTROY set — inspect manually" || echo "destroyed by this script")"
