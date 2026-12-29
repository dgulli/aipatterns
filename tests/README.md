---
path: tests
purpose: Layered test suites (contract / integration / evaluation / unit) per constitution §VII.
languages: [python]
entry_points:
  - kind: test
    name: tests/
    example: "uv run pytest"
  - kind: test
    name: tests/integration
    example: "uv run pytest tests/integration"
  - kind: test
    name: tests/contract
    example: "uv run pytest tests/contract"
depends_on:
  - pytest
  - google-adk
  - google-cloud-aiplatform
related:
  - ../
  - contract
  - integration
  - evaluation
  - unit
  - ../src
  - ../.specify/memory/constitution.md
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Tests

## Purpose

This folder holds the project's test suites, organised into the four layers defined by the AIPatterns constitution §VII "CI & Testing Strategy". Each layer targets a different failure mode: contract tests pin the shape of external API integrations without calling them, integration tests verify that components compose correctly using local tools only, evaluation tests assert the structure and behaviour of each archetype, and unit tests cover small pieces of internal logic. Together they form the test pyramid that `ci.yml` runs on every push and PR.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `conftest.py` | pytest config | Shared fixtures: forces `AUTH_DISABLED=1`, stubs `vertexai` / `google.cloud.aiplatform` so imports work without GCP credentials, and exposes a `mock_agent` fixture used by integration tests. |
| `contract/` | test layer | Request/response shape tests for external APIs (Discovery Engine registration, Model Armor sanitization). No live calls, no credentials. |
| `integration/` | test layer | Component-composition tests: Terraform module validation, pattern verifier behaviour, MCP server tool exposure, ADK workflow agent wiring, generic UI and headless integration surfaces. |
| `evaluation/` | test layer | Per-archetype tests (foundational, conversational, research, drafting, verification) covering agent type, sub-agent count, tool configuration, and behavioural properties. |
| `unit/` | test layer | Focused tests for small internal pieces (auth, common helpers, criteria, deploy, model armor check, runner). |

## Usage

Run the full suite from the repo root:

```bash
uv run pytest
```

Run a single layer:

```bash
uv run pytest tests/contract
uv run pytest tests/integration
uv run pytest tests/evaluation
uv run pytest tests/unit
```

Run a single file or test:

```bash
uv run pytest tests/integration/test_workflows.py -v
uv run pytest tests/integration/test_workflows.py::TestParallelWorkflow
```

`pyproject.toml` pins `testpaths = ["tests"]` and `pythonpath = ["."]`, so commands above work from the repository root with no extra flags.

## Dependencies & Environment

- **External libraries**: `google-adk`, `google-cloud-aiplatform[agent_engines,adk]` (stubbed in `conftest.py` for tests that do not need the real client)
- **Tools**: `uv` (mandatory package manager per constitution §VI), `pytest` (>=8.0, dev dependency group)
- **Env vars**: `AUTH_DISABLED=1` is set automatically by `conftest.py`. No GCP credentials are required for `contract/`, `integration/`, `unit/`, or the structural tests in `evaluation/`.
- **GCP APIs / IAM**: Live GCP (Vertex AI) is required only for the behavioural evaluation runs executed by the `evaluate.yml` workflow against deployed agents.

## Related Folders

- Parent: [`../`](../) — repository root.
- Children:
  - [`contract/`](contract/) — external API contract tests.
  - [`integration/`](integration/) — component composition tests.
  - [`evaluation/`](evaluation/) — archetype evaluation tests.
  - [`unit/`](unit/) — small-scope unit tests.
- System under test: [`../src/`](../src/) — application code exercised by these suites.
- Authoritative testing strategy: [`../.specify/memory/constitution.md`](../.specify/memory/constitution.md) §VII.

## Conventions & Gotchas

- **TDD is non-negotiable** (constitution §IV). Tests MUST be written before the code they cover, and MUST answer the question "what real failure would this catch?" Do not write tests that merely mirror the implementation.
- **Contract tests MUST NOT hit live services.** They validate request/response shapes only.
- **Integration tests MUST NOT require live GCP credentials.** They may shell out to local tools (e.g. the `terraform` CLI in `test_terraform_validate.py`) but credential-bearing calls belong in `evaluate.yml`, not in `ci.yml`.
- **`conftest.py` mocks `vertexai` and `google.cloud.aiplatform` at import time.** Tests that need the real SDK must un-stub it explicitly; do not assume the real client is available.
- **Every external API integration MUST have a contract test, every Terraform module and workflow template MUST have an integration test, and every archetype MUST have an evaluation test** (constitution §VII).
