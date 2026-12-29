#!/usr/bin/env bash
# Deploy Agent Gateway resources via gcloud YAML import.
#
# Note: Agent Gateway reached GA in June 2026 with native Terraform support
# (see terraform/modules/agent-gateway/). Prefer Terraform for declarative
# deployments; this script provides an idempotent gcloud CLI alternative.
#
# Required environment variables:
#   PROJECT_ID              — GCP project ID (e.g. my-gcp-project)
#   REGION                  — GCP region (e.g. us-central1)
#   MODEL_ARMOR_TEMPLATE_ID — Model Armor template ID (short name, not full path)

set -euo pipefail

: "${PROJECT_ID:?PROJECT_ID must be set}"
: "${REGION:?REGION must be set}"
: "${MODEL_ARMOR_TEMPLATE_ID:?MODEL_ARMOR_TEMPLATE_ID must be set}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Deploying Agent Gateway to project=${PROJECT_ID} region=${REGION}"

# ── Egress gateway (Agent-to-Anywhere) ──────────────────────────────────────

echo "  [1/7] Importing egress gateway..."
gcloud network-services agent-gateways import sandbox-egress-gateway \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/egress-gateway.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── Ingress gateway (Client-to-Agent) ───────────────────────────────────────

echo "  [2/7] Importing ingress gateway..."
gcloud network-services agent-gateways import sandbox-ingress-gateway \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/ingress-gateway.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── IAP authz extension (DRY_RUN — validates SPIFFE identity without blocking) ──

echo "  [3/7] Importing IAP authz extension..."
gcloud beta service-extensions authz-extensions import sandbox-iap-request-authz-ext \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/iap-request-authz-extension.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── IAP authz policy (attaches IAP extension to egress gateway) ─────────────

echo "  [4/7] Importing IAP authz policy..."
gcloud beta network-security authz-policies import sandbox-iap-request-authz-policy \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/iap-request-authz-policy.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── Model Armor content authz extension ─────────────────────────────────────

echo "  [5/7] Importing Model Armor content authz extension..."
gcloud beta service-extensions authz-extensions import sandbox-ma-content-authz-ext \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/ma-content-authz-extension.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── Model Armor content authz policy (egress) ───────────────────────────────

echo "  [6/7] Importing Model Armor egress content authz policy..."
gcloud beta network-security authz-policies import sandbox-ma-content-authz-policy \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/ma-content-authz-policy.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

# ── Model Armor content authz policy (ingress) ──────────────────────────────

echo "  [7/7] Importing Model Armor ingress content authz policy..."
gcloud beta network-security authz-policies import sandbox-ma-content-ingress-policy \
  --source=<(PROJECT_ID="${PROJECT_ID}" REGION="${REGION}" MODEL_ARMOR_TEMPLATE_ID="${MODEL_ARMOR_TEMPLATE_ID}" \
    envsubst <"${SCRIPT_DIR}/ma-content-ingress-policy.yaml") \
  --location="${REGION}" \
  --project="${PROJECT_ID}" \
  --quiet

echo "Agent Gateway deployment complete."
echo ""
echo "Next steps:"
echo "  - Inspect IAP audit logs to verify SPIFFE identity resolution"
echo "  - Once confirmed, remove 'iamEnforcementMode: DRY_RUN' from"
echo "    iap-request-authz-extension.yaml and re-run this script"
