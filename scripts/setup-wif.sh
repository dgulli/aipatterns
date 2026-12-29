#!/usr/bin/env bash
set -euo pipefail

# Setup Workload Identity Federation for GitHub Actions CI/CD.
#
# Prerequisites:
#   - gcloud CLI installed and authenticated (run: gcloud auth login)
#   - Owner or Editor role on the target project
#   - gh CLI installed (for setting GitHub secrets)
#
# Usage:
#   ./scripts/setup-wif.sh <PROJECT_ID> <GITHUB_REPO>
#
# Example:
#   ./scripts/setup-wif.sh my-gcp-project my-org/AIPatterns

PROJECT_ID="${1:?Usage: $0 <PROJECT_ID> <GITHUB_REPO> (e.g. my-gcp-project my-org/AIPatterns)}"
GITHUB_REPO="${2:?Usage: $0 <PROJECT_ID> <GITHUB_REPO> (e.g. my-gcp-project my-org/AIPatterns)}"
POOL_NAME="github-actions"
PROVIDER_NAME="github"
SA_NAME="ci-pipeline-sa"
SA_EMAIL="${SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"

echo "=== WIF Setup for GitHub Actions ==="
echo "Project:    ${PROJECT_ID}"
echo "GitHub:     ${GITHUB_REPO}"
echo "SA:         ${SA_EMAIL}"
echo ""

# --- Step 1: Verify gcloud auth ---
echo "--- Checking gcloud auth ---"
ACCOUNT=$(gcloud config get-value account 2>/dev/null)
if [ -z "$ACCOUNT" ]; then
    echo "ERROR: Not authenticated. Run: gcloud auth login"
    exit 1
fi
echo "Authenticated as: ${ACCOUNT}"

# --- Step 2: Set project ---
echo "--- Setting project ---"
gcloud config set project "${PROJECT_ID}"

# --- Step 3: Enable required APIs ---
echo "--- Enabling APIs ---"
gcloud services enable \
    iam.googleapis.com \
    iamcredentials.googleapis.com \
    cloudresourcemanager.googleapis.com \
    sts.googleapis.com \
    aiplatform.googleapis.com \
    discoveryengine.googleapis.com \
    run.googleapis.com \
    modelarmor.googleapis.com

# --- Step 4: Get project number ---
echo "--- Getting project number ---"
PROJECT_NUMBER=$(gcloud projects describe "${PROJECT_ID}" \
    --format="value(projectNumber)")
echo "Project number: ${PROJECT_NUMBER}"

# --- Step 5: Create WIF pool (idempotent) ---
echo "--- Creating WIF pool ---"
if gcloud iam workload-identity-pools describe "${POOL_NAME}" \
    --project="${PROJECT_ID}" \
    --location="global" &>/dev/null; then
    echo "Pool '${POOL_NAME}' already exists"
else
    gcloud iam workload-identity-pools create "${POOL_NAME}" \
        --project="${PROJECT_ID}" \
        --location="global" \
        --display-name="GitHub Actions"
    echo "Created pool '${POOL_NAME}'"
fi

# --- Step 6: Create OIDC provider (idempotent) ---
echo "--- Creating OIDC provider ---"
if gcloud iam workload-identity-pools providers describe "${PROVIDER_NAME}" \
    --project="${PROJECT_ID}" \
    --location="global" \
    --workload-identity-pool="${POOL_NAME}" &>/dev/null; then
    echo "Provider '${PROVIDER_NAME}' already exists"
else
    gcloud iam workload-identity-pools providers create-oidc "${PROVIDER_NAME}" \
        --project="${PROJECT_ID}" \
        --location="global" \
        --workload-identity-pool="${POOL_NAME}" \
        --display-name="GitHub" \
        --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
        --attribute-condition="assertion.repository=='${GITHUB_REPO}'" \
        --issuer-uri="https://token.actions.githubusercontent.com"
    echo "Created provider '${PROVIDER_NAME}'"
fi

# --- Step 7: Create service account (idempotent) ---
echo "--- Creating service account ---"
if gcloud iam service-accounts describe "${SA_EMAIL}" &>/dev/null; then
    echo "Service account '${SA_NAME}' already exists"
else
    gcloud iam service-accounts create "${SA_NAME}" \
        --display-name="CI Pipeline Service Account"
    echo "Created service account '${SA_NAME}'"
fi

# --- Step 8: Grant roles ---
echo "--- Granting IAM roles ---"
for role in \
    roles/aiplatform.user \
    roles/discoveryengine.admin \
    roles/modelarmor.user \
    roles/run.admin \
    roles/storage.admin; do
    echo "  Granting ${role}..."
    gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="${role}" \
        --quiet >/dev/null
done
echo "All roles granted"

# --- Step 9: Allow WIF to impersonate SA ---
echo "--- Configuring WIF impersonation ---"
MEMBER="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL_NAME}/attribute.repository/${GITHUB_REPO}"

gcloud iam service-accounts add-iam-policy-binding "${SA_EMAIL}" \
    --project="${PROJECT_ID}" \
    --role="roles/iam.workloadIdentityUser" \
    --member="${MEMBER}" \
    --quiet >/dev/null
echo "WIF impersonation configured"

# --- Step 10: Output values for GitHub secrets ---
WIF_PROVIDER="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/${POOL_NAME}/providers/${PROVIDER_NAME}"

echo ""
echo "=== Setup complete ==="
echo ""
echo "Add these as GitHub repository secrets:"
echo "  https://github.com/${GITHUB_REPO}/settings/secrets/actions"
echo ""
echo "  WIF_PROVIDER:      ${WIF_PROVIDER}"
echo "  CI_SERVICE_ACCOUNT: ${SA_EMAIL}"
echo ""

# --- Step 11: Optionally set GitHub secrets via gh CLI ---
if command -v gh &>/dev/null; then
    read -p "Set GitHub secrets automatically via gh CLI? (y/N) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        gh secret set WIF_PROVIDER --body "${WIF_PROVIDER}" --repo "${GITHUB_REPO}"
        gh secret set CI_SERVICE_ACCOUNT --body "${SA_EMAIL}" --repo "${GITHUB_REPO}"
        echo "GitHub secrets set successfully"
    else
        echo "Skipped — set secrets manually in the GitHub UI"
    fi
else
    echo "gh CLI not found — set secrets manually in the GitHub UI"
fi

echo ""
echo "Next: push a commit to trigger CI and verify terraform plan runs."
