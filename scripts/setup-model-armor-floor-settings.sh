#!/usr/bin/env bash
#
# setup-model-armor-floor-settings.sh
#
# DEPRECATED: Prefer declarative Terraform management via
# `google_model_armor_floorsetting` in `terraform/modules/model-armor/main.tf`
# (which configures both AI_PLATFORM and GOOGLE_MCP_SERVER floor settings with
# Cloud Logging enabled). This CLI fallback is retained for ad-hoc verification.
#
# Enables Model Armor floor settings for inline Vertex AI sanitization
# and turns on Cloud Logging for audit trail.
#
# Usage:
#   setup-model-armor-floor-settings.sh <PROJECT_ID>
#   setup-model-armor-floor-settings.sh --dry-run <PROJECT_ID>
#
# Prerequisites:
#   - gcloud CLI authenticated with roles/modelarmor.floorSettingsAdmin
#   - Model Armor API enabled (modelarmor.googleapis.com)

set -euo pipefail

DRY_RUN=false
PROJECT_ID=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --dry-run)
            DRY_RUN=true
            shift
            ;;
        *)
            PROJECT_ID="$1"
            shift
            ;;
    esac
done

if [[ -z "$PROJECT_ID" ]]; then
    echo "Usage: $0 [--dry-run] <PROJECT_ID>"
    exit 1
fi

run_cmd() {
    if [[ "$DRY_RUN" == "true" ]]; then
        echo "[DRY RUN] $*"
    else
        echo "Running: $*"
        "$@"
    fi
}

echo "=== Model Armor Floor Settings Setup ==="
echo "Project: $PROJECT_ID"
echo "Dry run: $DRY_RUN"
echo

# Step 1: Enable floor settings with INSPECT_AND_BLOCK enforcement
echo "--- Step 1: Enable floor settings (INSPECT_AND_BLOCK) ---"
run_cmd gcloud model-armor floorsettings update \
    --full-uri="projects/${PROJECT_ID}/locations/global/floorSetting" \
    --vertex-ai-enforcement-type=INSPECT_AND_BLOCK

echo

# Step 2: Enable Cloud Logging for sanitization audit trail
echo "--- Step 2: Enable Cloud Logging for Model Armor ---"
if [[ "$DRY_RUN" == "true" ]]; then
    echo "[DRY RUN] curl -X PATCH ... modelarmor.googleapis.com/.../floorSetting?updateMask=aiPlatformFloorSetting.enableCloudLogging"
else
    TOKEN=$(gcloud auth print-access-token)
    curl -s -X PATCH \
        -d '{"aiPlatformFloorSetting":{"enableCloudLogging": true}}' \
        -H "Content-Type: application/json" \
        -H "Authorization: Bearer ${TOKEN}" \
        "https://modelarmor.googleapis.com/v1/projects/${PROJECT_ID}/locations/global/floorSetting?updateMask=aiPlatformFloorSetting.enableCloudLogging"
    echo
fi

echo
echo "=== Done ==="
echo "All Gemini generateContent calls in project ${PROJECT_ID} will now be"
echo "screened by Model Armor floor settings (INSPECT_AND_BLOCK mode)."
echo "Cloud Logging is enabled for sanitization audit trail."
