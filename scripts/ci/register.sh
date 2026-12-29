#!/usr/bin/env bash
set -euo pipefail

# Standalone agent registration script
#
# Usage: scripts/ci/register.sh <reasoning-engine-id> <display-name>

REASONING_ENGINE_ID="${1:?Usage: register.sh <engine-id> <name>}"
DISPLAY_NAME="${2:?Usage: register.sh <engine-id> <name>}"

PROJECT_ID="${PROJECT_ID:?PROJECT_ID must be set}"
REGION="${REGION:-us-central1}"
GEMINI_APP_ID="${GEMINI_APP_ID:?GEMINI_APP_ID must be set}"

echo "=== Registering ${DISPLAY_NAME} ==="

uv run python scripts/register_agent.py \
    --project-id "${PROJECT_ID}" \
    --app-id "${GEMINI_APP_ID}" \
    --agent-name "${DISPLAY_NAME}" \
    --reasoning-engine-id "${REASONING_ENGINE_ID}" \
    --region "${REGION}"

echo "=== Registration complete ==="
