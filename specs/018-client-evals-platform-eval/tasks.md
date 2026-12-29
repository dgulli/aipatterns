---
description: "Task list for client.evals Platform Eval SDK Integration"
---

# Tasks: client.evals Platform Eval SDK Integration

**Input**: `specs/018-client-evals-platform-eval/`
**Branch**: `018-client-evals-platform-eval`
**Spec**: spec.md | **Plan**: plan.md | **Contracts**: contracts/platform_eval_contract.md

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1 = --platform-eval flag, US2 = evaluate.yml wiring)

---

## Phase 1: Setup

**Purpose**: Add pandas dependency before any implementation

- [X] T001 Add `pandas>=2.0` to pyproject.toml main dependencies and run `uv sync`

---

## Phase 2: User Story 1 — `--platform-eval` flag (Priority: P1) 🎯 MVP

**Goal**: When `--platform-eval` is passed, `client.evals.run_inference` and `client.evals.create_evaluation_run` are called with the correct arguments; missing required args cause a clean error exit.

**Independent Test**: `uv run pytest tests/contract/test_platform_eval.py -v` passes 4 tests (no live GCP required).

### TDD — Write tests FIRST (RED before implementation)

> **NOTE: Write these tests FIRST, confirm they FAIL before writing implementation**

- [X] T002 [US1] Write 4 contract tests in tests/contract/test_platform_eval.py: `test_run_platform_eval_calls_run_inference`, `test_run_platform_eval_calls_create_evaluation_run_with_4_metrics`, `test_run_platform_eval_returns_evaluation_run_result`, `test_print_platform_results_does_not_raise` — mock `client.evals`, verify call shape per contracts/platform_eval_contract.md
- [X] T003 [US1] Confirm RED: run `uv run pytest tests/contract/test_platform_eval.py -v` and verify all 4 tests fail (ImportError expected — module not yet created)

### Implementation for User Story 1

- [X] T004 [US1] Create `src/evaluation/platform_eval.py` with `run_platform_eval(client, agent_resource_name, prompts, staging_bucket)` calling `client.evals.run_inference(agent=agent_resource_name, src=pd.DataFrame({"prompt": prompts}))` then `client.evals.create_evaluation_run(dataset=..., metrics=[FINAL_RESPONSE_QUALITY, TOOL_USE_QUALITY, HALLUCINATION, SAFETY], dest="gs://{staging_bucket}/eval-results/{datetime.now(tz=timezone.utc).isoformat()}/")`, and `print_platform_results(results)` printing results to stdout
- [X] T005 [US1] Add `--platform-eval` (store_true), `--agent-engine-resource-name` (optional str), `--staging-bucket` (optional str) to `scripts/run_evaluation.py` argparse; add validation that prints error and `sys.exit(1)` when `--platform-eval` is set without either required arg; add lazy import of `run_platform_eval`, `print_platform_results` from `src.evaluation.platform_eval` inside `if args.platform_eval:` block after existing `print_results(results)` call

**Checkpoint**: `uv run pytest tests/contract/test_platform_eval.py -v` → 4 PASSED; `uv run python scripts/run_evaluation.py --help` shows the 3 new flags; missing-arg error exits non-zero.

---

## Phase 3: User Story 2 — `evaluate.yml` wiring (Priority: P2)

**Goal**: `evaluate.yml` gains an optional `agent_engine_resource_name` workflow_dispatch input and a platform eval step gated on `secrets.PLATFORM_EVAL_ENABLED`.

**Independent Test**: `python -c "import yaml; yaml.safe_load(open('.github/workflows/evaluate.yml')); print('YAML valid')"` passes; `grep` confirms new input and `if:` condition are present.

- [X] T006 [P] [US2] Update `.github/workflows/evaluate.yml`: add `agent_engine_resource_name` as optional `workflow_dispatch` input (default `""`); add "Run platform eval" step after "Run evaluation" step with `if: secrets.PLATFORM_EVAL_ENABLED != '' && inputs.agent_engine_resource_name != ''` and run command `uv run python scripts/run_evaluation.py --platform-eval --agent-engine-resource-name "${{ inputs.agent_engine_resource_name }}" --staging-bucket "${{ vars.EVAL_STAGING_BUCKET }}" --test-cases src/evaluation/test_cases/foundational.yaml --agent-engine-id "${{ inputs.agent_engine_id }}" --project-id "${{ vars.PROJECT_ID }}" --region "${{ vars.REGION }}"`

**Checkpoint**: YAML parses cleanly; grep confirms `agent_engine_resource_name`, `PLATFORM_EVAL_ENABLED`, and `--platform-eval` appear in the file.

---

## Phase 4: Polish & Cross-Cutting Concerns

**Purpose**: Branch docs (constitution requirement) and lint validation

- [X] T007 [P] Write `docs/018-client-evals-platform-eval.md` branch docs using the `technical-writer:technical-writer` skill: summary of what was added (platform_eval.py module, 3 new CLI flags, evaluate.yml wiring), architecture before/after using Mermaid diagrams, files changed table, and quickstart verification steps (mirrors quickstart.md)
- [X] T008 [P] Check `docs/technical-overview/` for stale references — check `02-pattern-b-agent-engine.md` for any evaluation section that should reference the new client.evals integration; update if needed
- [X] T009 Run `uv run ruff check . && uv run ruff format --check .` and fix any violations; run `uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v` and confirm zero regressions in existing tests (FR-007 / SC-002)
- [X] T010 Push branch and confirm ci.yml passes in GitHub Actions (constitution §VII DOD for evaluate.yml workflow change)

---

## Dependencies

```
T001 → T002 → T003 → T004 → T005   (US1 sequential: setup → tests RED → implement)
T001 → T006                          (US2 independent of US1 implementation)
T005 → T007                          (docs written after implementation complete)
T005 → T008                          (lint after all code written)
T006 → T008
```

## Parallel Execution

Within Phase 3, after T005 completes:
- T006 [US2] and T007 [polish] can run in parallel (different files)
- T008 must run last (validates all files)

## Implementation Strategy

**MVP = Phase 1 + Phase 2**: Contract tests pass, CLI flags work, platform eval module functional. US2 (evaluate.yml) is additive and can follow.

**Incremental delivery**:
1. T001: Unblock pandas import
2. T002-T003: TDD RED — contract tests written and failing
3. T004-T005: GREEN — module and CLI flags implemented
4. T006: evaluate.yml wiring (independent, can PR separately)
5. T007-T008: polish and lint

**Total tasks**: 11
**US1 tasks**: 4 (T002–T005)
**US2 tasks**: 1 (T006)
**Setup tasks**: 1 (T001)
**Polish tasks**: 4 (T007–T010)
**Parallel opportunities**: T006 || T007 || T008 after T005; T009 after T006+T007+T008; T010 after T009
