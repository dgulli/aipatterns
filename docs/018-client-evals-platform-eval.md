# Branch: 018-client-evals-platform-eval

This branch adds a `--platform-eval` flag to `scripts/run_evaluation.py` that runs
`client.evals.run_inference` and `client.evals.create_evaluation_run` alongside the existing
custom evaluation suite. The platform eval step is gated in `evaluate.yml` on a
`PLATFORM_EVAL_ENABLED` secret, so it only runs in environments where a deployed agent is
available.

---

## What this branch introduces and why

The existing evaluation framework (`src/evaluation/`) runs domain-specific YAML test cases and
scores responses against custom criteria defined in `criteria.py`. Custom criteria cover
domain-specific correctness well but cannot fully assess generic quality properties such as
hallucination risk, safety, and tool use fidelity.

The Vertex AI Agent Platform exposes `client.evals` — a GA API that provides four
platform-managed rubric metrics: `FINAL_RESPONSE_QUALITY`, `TOOL_USE_QUALITY`, `HALLUCINATION`,
and `SAFETY`. Running both suites together gives operators a complete picture of agent behaviour
in a single command.

This branch adds:

- `src/evaluation/platform_eval.py` — a thin module with two functions:
  `run_platform_eval` and `print_platform_results`
- Three new CLI flags on `scripts/run_evaluation.py`: `--platform-eval`, `--agent-engine-resource-name`,
  and `--staging-bucket`
- A "Run platform eval" step in `.github/workflows/evaluate.yml`, gated on
  `secrets.PLATFORM_EVAL_ENABLED` and `inputs.agent_engine_resource_name`
- Four contract tests in `tests/contract/test_platform_eval.py` verifying the
  `client.evals` API call shape without live GCP credentials
- `pandas>=2.0` as a main dependency (required by `run_inference`)

> **Note**: Platform eval requires a deployed agent. The `--platform-eval` flag is safe to
> omit in environments where no agent is deployed.

---

## Architecture: before and after

### Before (evaluation flow without platform eval)

```mermaid
flowchart TD
    CLI["run_evaluation.py\n--test-cases\n--agent-engine-id"]
    LT["load_test_cases()"]
    QF["create_agent_query_fn()"]
    RE["run_evaluation()"]
    PR["print_results()"]
    CLI --> LT --> QF --> RE --> PR
```

### After (with --platform-eval flag)

```mermaid
flowchart TD
    CLI["run_evaluation.py\n--test-cases\n--agent-engine-id\n--platform-eval\n--agent-engine-resource-name\n--staging-bucket"]
    LT["load_test_cases()"]
    QF["create_agent_query_fn()"]
    RE["run_evaluation()"]
    PR["print_results()"]
    PE["run_platform_eval()\nclient.evals.run_inference\nclient.evals.create_evaluation_run"]
    PPR["print_platform_results()"]
    GCS[("GCS bucket\neval-results/timestamp/")]

    CLI --> LT --> QF --> RE --> PR
    PR --> PE
    PE -->|"4 rubric metrics"| GCS
    PE --> PPR
```

### evaluate.yml platform eval step

```mermaid
flowchart LR
    Dispatch["workflow_dispatch\nagent_engine_resource_name?"] --> Gate{"PLATFORM_EVAL_ENABLED\n!= '' AND\nresource_name != ''"}
    Gate -->|yes| PEStep["Run platform eval step\nrun_evaluation.py --platform-eval"]
    Gate -->|no| Skip["Step skipped"]
```

---

## Files changed

| File | Change |
|------|--------|
| `pyproject.toml` | Added `pandas>=2.0` to main dependencies |
| `src/evaluation/platform_eval.py` | New module: `run_platform_eval`, `print_platform_results` |
| `scripts/run_evaluation.py` | Added `--platform-eval`, `--agent-engine-resource-name`, `--staging-bucket`; validation; lazy import |
| `.github/workflows/evaluate.yml` | Added `agent_engine_resource_name` input; added "Run platform eval" step with `if:` gate |
| `tests/contract/test_platform_eval.py` | New: 4 contract tests for `client.evals` call shape |
| `docs/018-client-evals-platform-eval.md` | This file |

---

## Verification steps

### Step 1: Verify pandas is installed

```bash
uv run python -c "import pandas; print(pandas.__version__)"
```

Expected: a version string such as `3.0.2`.

### Step 2: Run contract tests

```bash
uv run pytest tests/contract/test_platform_eval.py -v
```

Expected output:

```
tests/contract/test_platform_eval.py::test_run_platform_eval_calls_run_inference PASSED
tests/contract/test_platform_eval.py::test_run_platform_eval_calls_create_evaluation_run_with_4_metrics PASSED
tests/contract/test_platform_eval.py::test_run_platform_eval_returns_evaluation_run_result PASSED
tests/contract/test_platform_eval.py::test_print_platform_results_does_not_raise PASSED
```

### Step 3: Confirm existing tests pass

```bash
uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v
```

Expected: all previously passing tests still pass; no regressions.

### Step 4: Verify CLI flags

```bash
PYTHONPATH=. uv run python scripts/run_evaluation.py --help
```

Expected: output includes `--platform-eval`, `--agent-engine-resource-name`, and `--staging-bucket`.

### Step 5: Verify error handling

```bash
PYTHONPATH=. uv run python scripts/run_evaluation.py \
  --test-cases src/evaluation/test_cases/foundational.yaml \
  --agent-engine-id fake-id \
  --project-id fake-project \
  --platform-eval
echo "Exit: $?"
```

Expected: prints `Error: --platform-eval requires: --agent-engine-resource-name, --staging-bucket`
and exits with code `1`.

### Step 6: Verify evaluate.yml structure

```bash
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/evaluate.yml')); print('YAML valid')"
grep -n "agent_engine_resource_name\|PLATFORM_EVAL_ENABLED\|platform-eval" .github/workflows/evaluate.yml
```

Expected: `YAML valid` on the first command; four matching lines on the second.

### Step 7: Lint

```bash
uv run ruff check . && uv run ruff format --check .
```

Expected: no output (no errors).
