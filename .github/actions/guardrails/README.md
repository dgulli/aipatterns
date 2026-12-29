---
path: .github/actions/guardrails
purpose: CI guardrail scripts that enforce approved Gemini models and ban hardcoded secrets per constitution VII, plus a Model Armor template smoke check.
languages: [python]
entry_points:
  - kind: cli
    name: pattern_verifier.py
    example: "uv run python .github/actions/guardrails/pattern_verifier.py"
  - kind: cli
    name: model_armor_check.py
    example: "uv run python .github/actions/guardrails/model_armor_check.py"
  - kind: workflow
    name: .github/workflows/ci.yml
    example: "uv run python .github/actions/guardrails/pattern_verifier.py"
depends_on:
  - httpx
  - google-auth
related:
  - .github
  - .github/workflows
  - src
  - scripts
  - .specify/memory/constitution.md
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# CI Security Guardrails

## Purpose

This folder holds the security guardrail scripts the CI pipeline runs to enforce the project constitution (`VII. CI & Testing Strategy` -> `CI Guardrails`). `pattern_verifier.py` walks every Python file under `src/` and `scripts/`, parses it with the standard library `ast` module, and fails the build if it finds an unapproved Gemini model ID or a hardcoded secret pattern. `model_armor_check.py` exercises the configured Model Armor template against a fixed set of test prompts to confirm the template still blocks prompt-injection style inputs and allows benign ones. Both scripts are invoked from `.github/workflows/ci.yml` and have no production runtime role - they exist solely to gate merges to `main`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `pattern_verifier.py` | script | AST-based scanner that walks `src/` and `scripts/` for unapproved Gemini model strings and potential hardcoded secrets. |
| `model_armor_check.py` | script | Sends a fixed list of test prompts to the configured Model Armor template and verifies the block/allow result matches the expectation. |

## Usage

Run the pattern verifier locally before pushing - it requires no credentials and exits non-zero on any violation:

```bash
uv run python .github/actions/guardrails/pattern_verifier.py
```

The verifier hardcodes the approved list `gemini-3.8-flash`, `gemini-3.5-flash-lite`, `gemini-4-hydrogen`, `gemini-3.1-pro-preview` (matching the constitution). It scans the `SCAN_DIRS` constants `src/` and `scripts/` and reports any string literal that starts with `gemini-` and is not on the list. It also flags string literals longer than 20 characters that contain `PRIVATE_KEY`, `api_key=`, `password=`, or `secret=` (case-insensitive). Both checks operate on the parsed AST, so commented-out code is ignored.

Run the Model Armor check against a real template (requires GCP credentials and the template to exist):

```bash
GOOGLE_CLOUD_PROJECT=my-gcp-project \
MODEL_ARMOR_REGION=us-central1 \
MODEL_ARMOR_TEMPLATE_ID=agent-guardrails \
uv run python .github/actions/guardrails/model_armor_check.py
```

If the Model Armor client cannot be constructed (for example, in a dry-run CI environment without credentials), `model_armor_check.py` prints a skip message and exits 0 so the rest of the pipeline can proceed.

In CI, the `guardrails` job in `.github/workflows/ci.yml` invokes the verifier directly:

```bash
uv run python .github/actions/guardrails/pattern_verifier.py
```

## Dependencies & Environment

- **External libraries**: `pattern_verifier.py` uses only the Python standard library (`ast`, `pathlib`, `sys`). `model_armor_check.py` uses `httpx` and `google.auth` to call the Model Armor REST API directly.
- **Tools**: `uv` (to run scripts via `uv run python`).
- **Env vars**: `model_armor_check.py` requires `GOOGLE_CLOUD_PROJECT` (fails fast when unset), defaults `MODEL_ARMOR_REGION` to `us-central1`, and defaults `MODEL_ARMOR_TEMPLATE_ID` to `agent-guardrails`.
- **GCP APIs / IAM**: Model Armor API (`modelarmor.googleapis.com`) for `model_armor_check.py`; the caller needs permission to call `SanitizeUserPrompt` against the configured template. `pattern_verifier.py` requires no GCP access.

## Related Folders

- Parent: [`.github`](../../) - GitHub Actions configuration root.
- Consumer: [`.github/workflows`](../../workflows/) - `ci.yml` runs `pattern_verifier.py` in the `guardrails` job after `lint` and before `test`.
- Targets: [`src`](../../../src/) and [`scripts`](../../../scripts/) - the folders the pattern verifier walks.
- Authority: [`.specify/memory/constitution.md`](../../../.specify/memory/constitution.md) - section `VII. CI & Testing Strategy` defines the guardrail requirements; section `Model Currency` defines the approved model list.

## Conventions & Gotchas

- The approved model set lives in the `APPROVED_MODELS` constant at the top of `pattern_verifier.py`. Per the constitution's `Model Currency` rule, when a new Gemini generation reaches GA you MUST update this list (and the corresponding agent files) within one sprint - otherwise the verifier will block the migration commit it is meant to enable.
- The secret scan is intentionally conservative: it matches lowercase substrings inside string literals longer than 20 characters. Short test fixtures and dictionary keys will not trip it, but a real key embedded in a long config string will. Do not weaken the threshold; route real secrets through GCP Secret Manager instead.
- `pattern_verifier.py` silently skips files with a `SyntaxError`. Do not rely on it to lint syntactically broken Python - that is `ruff`'s job in the preceding `lint` job.
- `model_armor_check.py` returning exit code 0 does not always mean "the template is healthy" - it also returns 0 when the client cannot be built at all. Read the printed output, not just the exit code, when debugging template issues.
