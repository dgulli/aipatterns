# Contributing to AIPatterns

Contributions, architectural discussions, and improvements to the patterns and documentation are welcome.

## Standards

This repository follows the engineering principles in [`.specify/memory/constitution.md`](.specify/memory/constitution.md):

- **GCP-First & Terraform-First** — All infrastructure is managed declaratively via Terraform (`>= 1.5`).
- **Python (`>= 3.11`) managed with `uv`** — Use `pyproject.toml` and `uv.lock`; do not add `requirements.txt`.
- **Meaningful Tests** — Prefer contract and integration tests that catch real failures over hollow mocks.
- **Mermaid Diagrams** — Use Mermaid syntax for all architecture diagrams.

## Local Verification

Before opening a pull request, run the full local CI suite:

```bash
uv sync --dev
bash scripts/ci/lint.sh
bash scripts/ci/security_scan.sh
bash scripts/ci/test.sh
bash scripts/ci/verify_folder_readmes.sh
```

## Pull Request Checklist

- All `ruff check`, `ruff format --check`, `shellcheck`, `terraform fmt`, and `terraform validate` checks pass.
- `pattern_verifier.py` passes (approved Gemini models only, no hardcoded secrets).
- Any new directory containing `.py`, `.sh`, or `.tf` files includes a schema-compliant `README.md` (`scripts/ci/verify_folder_readmes.sh`).
- Relevant chapters in `docs/technical-overview/` are updated if architecture, modules, or APIs change.
- No real GCP project IDs, organization domains, credentials, or internal links are included.

## License

By contributing, you agree that your contributions will be licensed under the [Apache License 2.0](LICENSE).
