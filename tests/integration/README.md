---
path: tests/integration
purpose: Integration tests that validate components work together (workflows, Terraform modules, MCP server, pattern verifier, FastAPI integrations).
languages: [python]
entry_points:
  - kind: test
    name: tests/integration/
    example: "uv run pytest tests/integration"
depends_on:
  - pytest
  - google-adk
related:
  - tests
  - tests/contract
  - tests/evaluation
  - tests/unit
  - src/workflows
  - src/integrations
  - src/connectors
  - terraform/modules
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Integration Tests

## Purpose

This folder holds the integration test layer described in constitution principle VII (CI & Testing Strategy). Each test exercises real components wired together — ADK workflow agent graphs, the SharePoint MCP server module, the AST-based pattern verifier, the Terraform modules under `terraform/modules`, and the FastAPI applications in `src/integrations` — without requiring live GCP credentials. The tests catch broken composition, malformed HCL, missing tools, and unapproved Gemini model strings before they reach `deploy.yml`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `test_workflows.py` | test module | Structural tests for the five workflow templates in `src/workflows` (sequential, parallel, loop, multi-agent A2A, MCP) — verifies sub-agent types, ordering, output keys, tools, and `gemini-3.8-flash` model usage. |
| `test_terraform_validate.py` | test module | Runs `terraform init -backend=false` + `terraform validate` against every module under `terraform/modules` and the `terraform/environments/dev` root; also asserts `australia-southeast1` is the default region. Skips when the `terraform` CLI is absent. |
| `test_mcp_connector.py` | test module | Imports `src.connectors.sharepoint.server` and asserts the MCP app and its `list_sites` / `get_site_content` tool functions are exposed. |
| `test_pattern_verifier.py` | test module | AST scan that mirrors `pattern_verifier.py` guardrail logic: approved Gemini IDs pass, unapproved IDs are flagged with line numbers. |
| `test_generic_ui.py` | test module | FastAPI `TestClient` tests for `src/integrations/generic_ui/app.py` — `/session`, `/query`, `/result/{task_id}`, `/artifacts/{session_id}`, and auth gating via `AUTH_DISABLED`. Uses the `mock_agent` fixture from the parent `conftest.py`. |
| `test_headless.py` | test module | FastAPI `TestClient` tests for `src/integrations/headless/handler.py` — `/invoke`, `/result/{task_id}`, bounded task-store eviction (`_MAX_STORE_SIZE`), direct `handle_request()` calls, and service-token auth gating. |

## Usage

Run the whole integration layer from the repo root:

```bash
uv run pytest tests/integration
```

Run a single workflow class or a single test file:

```bash
uv run pytest tests/integration/test_workflows.py::TestParallelWorkflow -v
uv run pytest tests/integration/test_terraform_validate.py -v
```

`test_terraform_validate.py` auto-skips when the `terraform` binary is not on `PATH`; install Terraform >= 1.5 to exercise it locally. The FastAPI tests set `AUTH_DISABLED=1` at import time and consume the `mock_agent` fixture defined in `tests/conftest.py`, so no real Vertex AI client is constructed.

## Dependencies & Environment

- **External libraries**: `google-adk` (workflow agent classes used by `test_workflows.py`), `pytest`, `fastapi` (TestClient for the integration tests)
- **Tools**: `uv` (test runner), `terraform` CLI >= 1.5 (only required by `test_terraform_validate.py`; tests skip when absent)
- **Env vars**: `AUTH_DISABLED=1` is set inside `test_generic_ui.py` and `test_headless.py` before importing the FastAPI apps; no other variables are required.
- **GCP APIs / IAM**: None. The integration layer MUST NOT require live GCP credentials per constitution §VII.

## Related Folders

- Parent: [`tests`](../) — root test directory.
- Siblings:
  - [`tests/contract`](../contract/) — request/response shape tests for external APIs.
  - [`tests/evaluation`](../evaluation/) — archetype structural and behavioural tests.
  - [`tests/unit`](../unit/) — pure-function unit tests.
- Subjects under test:
  - [`src/workflows`](../../src/workflows/) — exercised by `test_workflows.py`.
  - [`src/integrations`](../../src/integrations/) — exercised by `test_generic_ui.py` and `test_headless.py`.
  - [`src/connectors`](../../src/connectors/) — exercised by `test_mcp_connector.py`.
  - [`terraform/modules`](../../terraform/modules/) — exercised by `test_terraform_validate.py`.
