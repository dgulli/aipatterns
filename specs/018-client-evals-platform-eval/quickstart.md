# Quickstart Verification: client.evals Platform Eval

**Branch**: `018-client-evals-platform-eval`
**Date**: 2026-04-25

---

## Prerequisites

- `uv sync` completed (pandas now installed)
- On branch `018-client-evals-platform-eval`

---

## Step 1 — Verify pandas is installed

```bash
uv run python -c "import pandas; print(pandas.__version__)"
```

**Expected**: A version string like `2.x.x`.

---

## Step 2 — Contract test passes (no live GCP)

```bash
uv run pytest tests/contract/test_platform_eval.py -v
```

**Expected**:
- `test_run_platform_eval_calls_run_inference` — PASSED
- `test_run_platform_eval_calls_create_evaluation_run_with_4_metrics` — PASSED
- `test_run_platform_eval_returns_evaluation_run_result` — PASSED
- `test_print_platform_results_does_not_raise` — PASSED

---

## Step 3 — Existing tests unchanged

```bash
uv run pytest tests/ -v --ignore=tests/integration/test_sandbox_environment.py
```

**Expected**: All previously passing tests still pass. No regressions.

---

## Step 4 — CLI help shows new flags

```bash
uv run python scripts/run_evaluation.py --help
```

**Expected output includes**:
```
--platform-eval       Run client.evals platform eval alongside custom suite
--agent-engine-resource-name AGENT_ENGINE_RESOURCE_NAME
--staging-bucket STAGING_BUCKET
```

---

## Step 5 — Error when --platform-eval without required args

```bash
uv run python scripts/run_evaluation.py \
  --test-cases src/evaluation/test_cases/foundational.yaml \
  --agent-engine-id fake-id \
  --project-id fake-project \
  --platform-eval
```

**Expected**: Prints an error message about missing `--agent-engine-resource-name` and/or
`--staging-bucket`, exits non-zero.

---

## Step 6 — evaluate.yml structure check

```bash
python -c "import yaml; yaml.safe_load(open('.github/workflows/evaluate.yml')); print('YAML valid')"
```

**Expected**: `YAML valid`

```bash
grep -n "agent_engine_resource_name\|PLATFORM_EVAL_ENABLED\|platform-eval" .github/workflows/evaluate.yml
```

**Expected**: Lines showing the new input, the `if:` gate, and `--platform-eval` in the run command.

---

## Step 7 — Ruff

```bash
uv run ruff check . && uv run ruff format --check .
```

**Expected**: No output (no errors).
