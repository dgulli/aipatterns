#!/usr/bin/env bash
set -euo pipefail

echo "=== Running pytest ==="
uv run pytest tests/ -v --tb=short "$@"

echo "=== All tests passed ==="
