#!/usr/bin/env bash
set -euo pipefail

echo "=== Python linting (ruff) ==="
uv run ruff check src/ scripts/ tests/

echo "=== Python formatting check (ruff) ==="
uv run ruff format --check src/ scripts/ tests/

echo "=== Bash linting (shellcheck) ==="
find scripts/ -name '*.sh' -exec shellcheck {} +

echo "=== Terraform formatting check ==="
terraform fmt -check -recursive terraform/

echo "=== Terraform validation ==="
for env_dir in terraform/environments/*/; do
    if [ -f "${env_dir}main.tf" ]; then
        echo "Validating ${env_dir}..."
        terraform -chdir="${env_dir}" init -backend=false -input=false >/dev/null 2>&1 || true
        terraform -chdir="${env_dir}" validate
    fi
done

echo "=== All lint checks passed ==="
