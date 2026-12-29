# Feature Specification: client.evals Platform Eval SDK Integration

**Feature Branch**: `018-client-evals-platform-eval`
**Created**: 2026-04-25
**Status**: Draft
**Input**: GitHub issue #37 — integrate client.evals platform eval SDK alongside custom criteria

## Context

The existing evaluation framework (`src/evaluation/`) runs domain-specific YAML test cases against
deployed agents and scores responses against custom criteria (`criteria.py`). The `client.evals`
API (GA, confirmed in `specs/012-agent-platform-assessment/research.md §R8`) provides
platform-managed rubric metrics that cover quality, tool use, hallucination, and safety — areas
our custom criteria cannot fully assess.

This feature adds a `--platform-eval` flag to `scripts/run_evaluation.py` that, when provided,
runs `client.evals` alongside the existing custom suite. The existing suite is unchanged when the
flag is absent. Both suites can run independently or together.

**Key principle**: This is a supplement, not a replacement.

---

## User Scenarios & Testing

### User Story 1 — `--platform-eval` flag runs platform eval alongside custom suite (Priority: P1)

An operator runs `python scripts/run_evaluation.py --platform-eval --agent-engine-resource-name
projects/P/locations/L/reasoningEngines/R --staging-bucket my-bucket ...` and gets both custom
criteria results and platform rubric scores printed to stdout.

**Why this priority**: The primary value is the combined output — custom domain criteria + generic
quality/safety assessment in a single command.

**Independent Test**: Import `src.evaluation.platform_eval`; confirm `run_platform_eval` and
`print_platform_results` are present and have the correct signatures. Run a contract test that
mocks `client.evals` and verifies the call shape.

**Acceptance Scenarios**:

1. **Given** `--platform-eval` is absent, **When** the script runs, **Then** behavior is identical
   to the current implementation (existing tests still pass).
2. **Given** `--platform-eval` is present and `--agent-engine-resource-name` and
   `--staging-bucket` are provided, **When** the script runs, **Then** `client.evals.run_inference`
   is called with `agent=resource_name` and a pandas DataFrame of prompts, then
   `client.evals.create_evaluation_run` is called with all 4 rubric metrics.
3. **Given** `--platform-eval` is present but `--agent-engine-resource-name` is absent,
   **When** the script runs, **Then** a clear error is printed and the script exits non-zero.

---

### User Story 2 — evaluate.yml runs platform eval when enabled (Priority: P2)

The `evaluate.yml` workflow gains a new optional `agent_engine_resource_name` input and a
platform eval step gated on `secrets.PLATFORM_EVAL_ENABLED`. Operators enable it by setting the
secret without changing code.

**Why this priority**: The flag is only useful in production if the CI workflow supports it.
Platform eval requires a live deployed agent, so it must be gated.

**Independent Test**: Read `evaluate.yml` and confirm: (a) `agent_engine_resource_name` input
exists, (b) a platform eval step is present, (c) the step has an `if:` condition referencing
`secrets.PLATFORM_EVAL_ENABLED`.

**Acceptance Scenarios**:

1. **Given** `secrets.PLATFORM_EVAL_ENABLED` is not set, **When** the workflow runs, **Then**
   the platform eval step is skipped; the existing eval step still runs.
2. **Given** `secrets.PLATFORM_EVAL_ENABLED` is set and `inputs.agent_engine_resource_name` is
   provided, **When** the workflow runs, **Then** the platform eval step executes
   `run_evaluation.py --platform-eval`.

---

### Edge Cases

- **`--platform-eval` without `--agent-engine-resource-name`**: Script exits non-zero with a
  clear message. The resource name is required for `client.evals.run_inference`.
- **`--platform-eval` without `--staging-bucket`**: Script exits non-zero — destination bucket
  is required for `create_evaluation_run`.
- **Platform eval API failure**: Print the error, exit non-zero. Do not suppress failures.
- **Empty test cases**: Existing guard (`if not test_cases: sys.exit(1)`) already covers this
  before platform eval is called.
- **pandas not installed**: `pandas` must be added to `pyproject.toml` — it is not currently a
  dependency.

---

## Requirements

### Functional Requirements

- **FR-001**: `src/evaluation/platform_eval.py` MUST export `run_platform_eval(client, agent_resource_name, prompts, staging_bucket)` and `print_platform_results(results)`.
- **FR-002**: `run_platform_eval` MUST call `client.evals.run_inference(agent=agent_resource_name, src=DataFrame({"prompt": prompts}))` then `client.evals.create_evaluation_run` with the 4 rubric metrics (`FINAL_RESPONSE_QUALITY`, `TOOL_USE_QUALITY`, `HALLUCINATION`, `SAFETY`) and a GCS destination.
- **FR-003**: `scripts/run_evaluation.py` MUST add `--platform-eval` (boolean flag), `--agent-engine-resource-name` (string, optional), and `--staging-bucket` (string, optional) arguments.
- **FR-004**: When `--platform-eval` is set without `--agent-engine-resource-name` or without `--staging-bucket`, the script MUST print a clear error and exit non-zero.
- **FR-005**: `pandas` MUST be added to `pyproject.toml` dependencies.
- **FR-006**: `.github/workflows/evaluate.yml` MUST add `agent_engine_resource_name` as an optional `workflow_dispatch` input and a platform eval step gated on `secrets.PLATFORM_EVAL_ENABLED != ''`.
- **FR-007**: Existing behavior (no `--platform-eval`) MUST be unchanged — all existing tests continue to pass.

---

## Success Criteria

- **SC-001**: `tests/contract/test_platform_eval.py` passes — mocks `client.evals`, verifies call shape for `run_inference` and `create_evaluation_run`.
- **SC-002**: Existing test suite passes unchanged (`uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py`).
- **SC-003**: `uv run ruff check .` and `uv run ruff format --check .` pass.
- **SC-004**: `evaluate.yml` YAML parses correctly (structure verified by reading).
- **SC-005**: CI green on branch push.

## Assumptions

- `vertexai.Client().evals.run_inference` and `.create_evaluation_run` are the correct method paths for the `google-cloud-aiplatform[agent_engines]` SDK.
- `vertexai.types.RubricMetric.FINAL_RESPONSE_QUALITY` (and the other three) are valid enum values in the installed SDK version.
- `pandas` is not already a transitive dependency in the venv (confirmed: not installed).
- Platform eval results returned by `create_evaluation_run` can be printed via a simple dict/object repr — no SDK-specific output method required.
- `src/evaluation/` is not changed (no modifications to `criteria.py`, `runner.py`, or test cases).
