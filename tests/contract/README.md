---
path: tests/contract
purpose: "Contract tests: validate API request/response shapes without calling live services."
languages: [python]
entry_points:
  - kind: test
    name: tests/contract/
    example: "uv run pytest tests/contract"
depends_on:
  - pytest
related:
  - tests
  - tests/integration
  - tests/evaluation
  - tests/unit
  - src
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Contract Tests

## Purpose

This folder holds the project's contract tests. Per the AIPatterns constitution §VII, contract tests validate the request and response shapes of external API integrations without calling live services. They run fast, require no credentials, and make no network calls. Every external API integration in this repository must have a contract test here, so that drift between our payload-builder code and the upstream API surface is caught before integration or deployment.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `test_registration_api.py` | test module | Validates the Discovery Engine agent registration payload and URL builders: required fields, optional `icon` and `authorization_config` blocks, reasoning-engine resource path format, JSON serializability, and regional vs. global endpoint construction. |
| `test_model_armor_api.py` | test module | Validates Model Armor `SanitizeUserPrompt` and `SanitizeModelResponse` request builders (template path, prompt/response text fields) and the `parse_sanitization_result` helper for `MATCH_FOUND`, `NO_MATCH_FOUND`, and empty-response cases. |

## Usage

Run the full contract suite from the repository root:

```bash
uv run pytest tests/contract
```

Run a single file or class while iterating:

```bash
uv run pytest tests/contract/test_registration_api.py::TestRegistrationPayload -v
```

Both test modules define their payload-builder functions inline (`build_registration_payload`, `build_registration_url`, `build_sanitize_prompt_request`, `build_sanitize_response_request`, `parse_sanitization_result`) and assert against the resulting dicts and strings. No fixtures, no network, no GCP clients.

## Dependencies & Environment

- **External libraries**: none beyond the standard library
- **Tools**: `uv` (package manager), `pytest` (test runner)
- **Env vars**: none — contract tests must run on a clean checkout
- **GCP APIs / IAM**: none — contract tests never call live GCP services and require no credentials

## Related Folders

- Parent: [`tests`](../) — root of the layered test suite.
- Siblings:
  - [`tests/integration`](../integration/) — component-wiring and Terraform-validate tests.
  - [`tests/evaluation`](../evaluation/) — archetype structural and behavioral tests.
  - [`tests/unit`](../unit/) — focused unit tests.
- Code under contract: [`src`](../../src/) — the registration and Model Armor integration code whose payload shapes these tests pin.
