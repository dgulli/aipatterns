#!/usr/bin/env bash
set -euo pipefail

echo "=== Pattern Verification ==="
uv run python .github/actions/guardrails/pattern_verifier.py

echo "=== Model Armor Check ==="
if [ -n "${MODEL_ARMOR_TEMPLATE_ID:-}" ]; then
    uv run python .github/actions/guardrails/model_armor_check.py
else
    echo "MODEL_ARMOR_TEMPLATE_ID not set, skipping live check"
fi

echo "=== All security scans passed ==="
