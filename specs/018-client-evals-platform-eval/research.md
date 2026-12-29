# Research: client.evals Platform Eval SDK

**Branch**: `018-client-evals-platform-eval`
**Date**: 2026-04-25

---

## R1 — client.evals API method paths

**Decision**: Use `vertexai.Client(project, location).evals.run_inference(agent=..., src=df)`
then `.create_evaluation_run(dataset=..., metrics=[...], dest="gs://...")`.

**Rationale**: The issue description explicitly provides this call pattern and it comes from the
`specs/012-agent-platform-assessment/research.md §R8` assessment. The `vertexai.Client` is
already used in `scripts/run_evaluation.py` (for `client.agent_engines.get`).

**Alternatives considered**: None — the `client.evals` namespace is the only platform eval
path available; there is no standalone eval SDK separate from `google-cloud-aiplatform`.

---

## R2 — RubricMetric enum values

**Decision**: Use `types.RubricMetric.FINAL_RESPONSE_QUALITY`, `.TOOL_USE_QUALITY`,
`.HALLUCINATION`, `.SAFETY` as specified in the issue.

**Rationale**: These four metrics are listed in the assessment (§R8) as the available built-in
rubric metrics. All four should be included — they cover the gaps not addressed by custom
criteria (quality, tool use accuracy, hallucination, safety).

**Note**: If any enum value is not available in the installed SDK version, the contract test
will catch it at import time. No runtime discovery needed.

---

## R3 — pandas dependency

**Decision**: Add `pandas>=2.0` to `pyproject.toml` main dependencies (not dev).

**Rationale**: `client.evals.run_inference` takes a pandas DataFrame (`src=dataset`). pandas
is not installed in the current venv. It must be a main dependency (not dev) because the eval
script runs in the `evaluate.yml` CI workflow in the production venv.

**Version constraint**: `>=2.0` — pandas 2.0 introduced the Copy-on-Write model and is the
current stable baseline. No upper bound needed.

---

## R4 — Module placement: src/evaluation/platform_eval.py vs scripts/run_evaluation.py

**Decision**: Place `run_platform_eval` and `print_platform_results` in a new module
`src/evaluation/platform_eval.py`. Import them in `scripts/run_evaluation.py`.

**Rationale**: 
- Testability: contract tests import from `src.evaluation.platform_eval` and mock `client.evals`.
  If the function is inline in `scripts/run_evaluation.py`, testing requires importing the script
  as a module, which triggers argparse at import time.
- Consistent with existing pattern: `runner.py` and `criteria.py` are in `src/evaluation/`.
  Scripts are thin orchestrators that import from `src/`.
- The issue description shows the function as part of `run_evaluation.py` for exposition only;
  the separation is an implementation detail not specified by the issue.

---

## R5 — GCS destination: --staging-bucket CLI arg

**Decision**: Add `--staging-bucket` as a required-when-platform-eval CLI argument. Pass it to
`run_platform_eval` as `staging_bucket: str`. The GCS path is constructed as:
`gs://{staging_bucket}/eval-results/{datetime.now(tz=timezone.utc).isoformat()}/`.

**Rationale**: The issue shows `STAGING_BUCKET` as a constant, but it varies by project and
environment. A CLI arg is the correct pattern (consistent with `--project-id`, `--region`).
Using `timezone.utc` in `datetime.now` avoids a ruff `DTZ005` lint error for naive datetime.

**evaluate.yml**: Pass `vars.EVAL_STAGING_BUCKET` (a GitHub Actions variable) as
`--staging-bucket`. Operators set this once; no code change needed to reconfigure.

---

## R6 — --agent-engine-resource-name vs --agent-engine-id

**Decision**: Add `--agent-engine-resource-name` as a separate optional argument (the full
resource name, e.g., `projects/P/locations/L/reasoningEngines/R`). The existing
`--agent-engine-id` (bare ID) is for the custom eval suite's agent lookup; the platform eval
needs the full resource name for `client.evals.run_inference(agent=...)`.

**Rationale**: These are distinct identifiers. `client.agent_engines.get(id)` takes a bare ID.
`client.evals.run_inference(agent=...)` takes the full resource path. Having separate args
avoids confusion and allows the two eval paths to target different agents if needed.

---

## R7 — evaluate.yml platform eval gating

**Decision**: Gate the platform eval step on `secrets.PLATFORM_EVAL_ENABLED != ''` AND
`inputs.agent_engine_resource_name != ''`. Add `agent_engine_resource_name` as an optional
`workflow_dispatch` input (empty default).

**Rationale**: Platform eval requires a live deployed agent. The `agent_engine_resource_name`
must be provided by the operator at workflow dispatch time. The `PLATFORM_EVAL_ENABLED` secret
acts as an environment-level on/off toggle (set it in the GitHub Actions environment to enable
platform eval for that environment).

**evaluate.yml step condition**:
```yaml
if: secrets.PLATFORM_EVAL_ENABLED != '' && inputs.agent_engine_resource_name != ''
```

---

## R8 — print_platform_results implementation

**Decision**: `print_platform_results` prints a summary section header followed by key-value
pairs from the evaluation run result object. No SDK-specific output method; use `print()` with
`repr()` fallback for unknown object types.

**Rationale**: The evaluation run result structure is not fully documented for mocking purposes.
A defensive `print(f"Platform eval results: {results}")` is sufficient for the MVP — operators
can inspect GCS for detailed results. The contract test only verifies that the function is
called, not its exact output format.
