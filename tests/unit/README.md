---
path: tests/unit
purpose: Fast pytest unit tests for pure helpers in src/ and supporting scripts — no live GCP calls, no agent runs.
languages: [python]
entry_points:
  - kind: test
    name: tests/unit/
    example: "uv run pytest tests/unit"
depends_on:
  - pytest
related:
  - tests
  - tests/contract
  - tests/integration
  - tests/evaluation
  - src
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Unit Tests

## Purpose

This folder holds the fast, hermetic unit tests for AIPatterns. Each test exercises a single pure helper or small utility from `src/` (or a supporting script under `scripts/` and `.github/actions/`) without touching Vertex AI, Discovery Engine, or any other live GCP service. These tests run in milliseconds and are the first thing executed in CI; broader behavior lives in `tests/contract`, `tests/integration`, and `tests/evaluation`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `test_auth.py` | test module | Exercises `build_registration_url` from `src.agent_registration.auth`, covering the global, US, and EU Discovery Engine endpoints and required path segments. |
| `test_common.py` | test module | Exercises `agent_resource_name`, `_get_project_id`, and `_get_region` from `src.integrations.common`, including lazy env-var reads and default fallbacks. Stubs `vertexai.client` so no SDK import is needed. |
| `test_criteria.py` | test module | Exercises `evaluate_response` from `src.evaluation.criteria` for every criteria type (`contains`, `not_contains`, `regex`, `min_length`) plus combined and edge-case inputs. |
| `test_deploy.py` | test module | Exercises `export_requirements` from `scripts.deploy_agent`, mocking `subprocess.run` to verify the success path writes a requirements file and the failure path raises `SystemExit`. |
| `test_model_armor_check.py` | test module | Exercises `get_config` and `TEST_PROMPTS` from `.github/actions/guardrails/model_armor_check.py`, covering default values, env-var overrides, and prompt list shape. |
| `test_runner.py` | test module | Exercises `load_test_cases`, `run_evaluation`, and `print_results` from `src.evaluation.runner` against the real `src/evaluation/test_cases/foundational.yaml` and against in-memory mock query functions (including failing and timing-out ones). |
| `__init__.py` | package init | Empty marker so pytest can collect the folder as a package. |

## Usage

Run the full unit suite from the repo root:

```bash
uv run pytest tests/unit
```

Run a single file or a single test class:

```bash
uv run pytest tests/unit/test_criteria.py -v
uv run pytest tests/unit/test_runner.py::TestRunEvaluation -v
```

Shared fixtures and path setup are provided by `tests/conftest.py` (one level up); these tests rely on it to make `src/` and `scripts/` importable.

## Dependencies & Environment

- **External libraries**: None beyond `pytest`. `test_common.py` stubs `vertexai.client` in `sys.modules` so the real `google-cloud-aiplatform` SDK is not required at collection time.
- **Tools**: `uv` (package manager), `pytest` (test runner).
- **Env vars**: None required. Several tests use `monkeypatch` to set env vars (`PROJECT_ID`, `REGION`, `AGENT_ENGINE_ID`, `GOOGLE_CLOUD_PROJECT`, `MODEL_ARMOR_REGION`, `MODEL_ARMOR_TEMPLATE_ID`) inside the test process only.
- **GCP APIs / IAM**: None. These tests never make network calls.

## Related Folders

- Parent: [`tests`](../) — top-level pytest tree.
- Siblings:
  - [`tests/contract`](../contract/) — schema and contract tests.
  - [`tests/integration`](../integration/) — workflow and end-to-end tests that wire real ADK agents together.
  - [`tests/evaluation`](../evaluation/) — quality and evaluation harness runs.
- Subjects under test: [`src`](../../src/) — in particular `src/agent_registration`, `src/integrations`, and `src/evaluation`, plus `scripts/deploy_agent.py` and `.github/actions/guardrails/model_armor_check.py`.

## Conventions & Gotchas

- Per the project constitution (§IV), unit tests must verify behavior, not mirror implementation structure. Keep new tests focused on observable inputs and outputs of a helper, not on its internal call graph.
- Tests in this folder MUST NOT make network calls or import live SDK clients. If a helper needs a heavy SDK at import time, stub it in `sys.modules` first (see `test_common.py` for the `vertexai.client` pattern) or move the test to `tests/integration`.
- `test_model_armor_check.py` mutates `sys.path` to import a script that is not a Python package. Do not copy that pattern for code that already lives under `src/` — import normally instead.
- `test_runner.py` reads the real `src/evaluation/test_cases/foundational.yaml`. If that file is renamed or its `test_id` values change, update the test alongside the data.
