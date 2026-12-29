# Implementation Plan: client.evals Platform Eval SDK Integration

**Branch**: `018-client-evals-platform-eval` | **Date**: 2026-04-25 | **Spec**: `specs/018-client-evals-platform-eval/spec.md`

## Summary

Add `--platform-eval` flag to `scripts/run_evaluation.py` that, when provided, calls
`client.evals.run_inference` and `client.evals.create_evaluation_run` via a new
`src/evaluation/platform_eval.py` module. Wire into `evaluate.yml` gated on
`secrets.PLATFORM_EVAL_ENABLED`. Add `pandas` dependency. Contract test for the API call shape.

## Technical Context

**Language/Version**: Python 3.11
**Primary Dependencies**: `google-cloud-aiplatform[agent_engines,adk]>=1.112` (already installed), `pandas>=2.0` (new)
**Storage**: N/A (GCS path is the output destination, not read here)
**Testing**: pytest, contract test with unittest.mock
**Target Platform**: GCP Vertex AI Agent Platform (client.evals namespace)
**Project Type**: Python script + module addition
**Performance Goals**: N/A
**Constraints**: No live GCP credentials in CI contract tests; live eval requires deployed agent
**Scale/Scope**: One new module, one script update, one workflow update, one contract test

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | ✅ | Uses Vertex AI client.evals API |
| II. Terraform Best Practices | N/A | No Terraform changes |
| III. Simplicity Over Abstraction | ✅ | Thin module, no new abstractions beyond what the task requires |
| IV. TDD (Python) | ✅ | Contract test written before implementation |
| V. Deployability First | ✅ | evaluate.yml step is gated; no breakage if PLATFORM_EVAL_ENABLED not set |
| VI. Python and Bash | ✅ | Python only; `uv` manages deps via pyproject.toml |
| VII. CI & Testing Strategy | ✅ | Contract test in tests/contract/; existing tests unchanged |

No constitution violations.

## Project Structure

### Documentation (this feature)

```text
specs/018-client-evals-platform-eval/
├── plan.md              # This file
├── spec.md
├── research.md
├── quickstart.md
├── contracts/
│   └── platform_eval_contract.md
└── tasks.md             # /speckit.tasks output
```

### Source Code (files changed)

```text
pyproject.toml                                     # Add pandas>=2.0
src/evaluation/platform_eval.py                    # NEW: run_platform_eval, print_platform_results
scripts/run_evaluation.py                          # Add --platform-eval, --agent-engine-resource-name, --staging-bucket
.github/workflows/evaluate.yml                    # Add agent_engine_resource_name input + platform eval step
tests/contract/test_platform_eval.py               # NEW: contract test for client.evals call shape
docs/018-client-evals-platform-eval.md             # Branch docs (constitution req)
```

## Implementation Notes

### src/evaluation/platform_eval.py

New module with two functions:
- `run_platform_eval(client, agent_resource_name, prompts, staging_bucket)` — builds DataFrame, calls run_inference, calls create_evaluation_run with 4 rubric metrics
- `print_platform_results(results)` — prints results section to stdout

Uses `datetime.now(tz=timezone.utc).isoformat()` (not naive datetime — avoids DTZ005 ruff warning).

### scripts/run_evaluation.py additions

Three new args: `--platform-eval` (store_true), `--agent-engine-resource-name` (optional str), `--staging-bucket` (optional str).

Validation: if `--platform-eval` is set, both `--agent-engine-resource-name` and `--staging-bucket` must be provided; else print error and sys.exit(1).

Platform eval call placed after existing `print_results(results)` call. Imports `run_platform_eval` and `print_platform_results` from `src.evaluation.platform_eval` inside the `if args.platform_eval:` block (lazy import — no overhead when flag is absent).

### evaluate.yml additions

New optional `workflow_dispatch` input `agent_engine_resource_name` (default `""`).

New step "Run platform eval" after "Run evaluation" step, gated on:
```yaml
if: secrets.PLATFORM_EVAL_ENABLED != '' && inputs.agent_engine_resource_name != ''
```

Uses `vars.EVAL_STAGING_BUCKET` for the `--staging-bucket` arg.

## Complexity Tracking

No violations.
