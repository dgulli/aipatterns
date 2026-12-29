#!/usr/bin/env bash
set -euo pipefail

# Deploy script: terraform apply + agent deploy + register
#
# Usage: scripts/ci/deploy.sh <agent-dir> <display-name> [environment]
#
# Example:
#   scripts/ci/deploy.sh src/archetypes/foundational "Foundational Agent" dev

AGENT_DIR="${1:?Usage: deploy.sh <agent-dir> <display-name> [env]}"
DISPLAY_NAME="${2:?Usage: deploy.sh <agent-dir> <display-name> [env]}"
ENVIRONMENT="${3:-dev}"

PROJECT_ID="${PROJECT_ID:?PROJECT_ID must be set}"
REGION="${REGION:-us-central1}"

echo "=== Deploying to ${ENVIRONMENT} ==="

echo "--- Terraform Apply ---"
cd "terraform/environments/${ENVIRONMENT}"
terraform init -input=false
terraform apply -auto-approve
cd ../../..

echo "--- Deploy Agent ---"
DEPLOY_OUTPUT=$(uv run python scripts/deploy_agent.py \
    --agent-dir "${AGENT_DIR}" \
    --project-id "${PROJECT_ID}" \
    --region "${REGION}" \
    --display-name "${DISPLAY_NAME}")

RESOURCE_NAME=$(echo "${DEPLOY_OUTPUT}" | grep "RESOURCE_NAME=" | cut -d= -f2)
echo "Deployed: ${RESOURCE_NAME}"

echo "--- Register Agent ---"
if [ -n "${GEMINI_APP_ID:-}" ]; then
    RESOURCE_ID=$(echo "${RESOURCE_NAME}" | grep -oP 'reasoningEngines/\K.*')
    uv run python scripts/register_agent.py \
        --project-id "${PROJECT_ID}" \
        --app-id "${GEMINI_APP_ID}" \
        --agent-name "${DISPLAY_NAME}" \
        --reasoning-engine-id "${RESOURCE_ID}" \
        --region "${REGION}"
else
    echo "GEMINI_APP_ID not set, skipping registration"
fi

echo "=== Deployment complete ==="
