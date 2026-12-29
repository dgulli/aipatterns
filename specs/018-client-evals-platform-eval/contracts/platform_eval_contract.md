# Contract: client.evals API call shape

**Branch**: `018-client-evals-platform-eval`
**Module**: `src/evaluation/platform_eval.py`

## run_platform_eval contract

```python
def run_platform_eval(
    client: vertexai.Client,
    agent_resource_name: str,
    prompts: list[str],
    staging_bucket: str,
) -> object:
    ...
```

### Preconditions
- `client` has an `.evals` attribute with `.run_inference` and `.create_evaluation_run` methods
- `agent_resource_name` is a full Vertex AI resource path: `projects/P/locations/L/reasoningEngines/R`
- `prompts` is a non-empty list of strings
- `staging_bucket` is a valid GCS bucket name (no `gs://` prefix)

### Call sequence (testable via mocks)

**Step 1 — run_inference**:
```python
client.evals.run_inference(
    agent=agent_resource_name,
    src=pd.DataFrame({"prompt": prompts}),
)
```
- `agent` is the full resource name string
- `src` is a pandas DataFrame with a single column `"prompt"` containing the prompts list
- Returns: `dataset_with_inference` (opaque object passed to step 2)

**Step 2 — create_evaluation_run**:
```python
client.evals.create_evaluation_run(
    dataset=dataset_with_inference,
    metrics=[
        types.RubricMetric.FINAL_RESPONSE_QUALITY,
        types.RubricMetric.TOOL_USE_QUALITY,
        types.RubricMetric.HALLUCINATION,
        types.RubricMetric.SAFETY,
    ],
    dest="gs://{staging_bucket}/eval-results/{iso_timestamp}/",
)
```
- `dataset` is the return value of `run_inference`
- `metrics` is a list of exactly 4 `types.RubricMetric` values in that order
- `dest` is a GCS URI with the staging bucket and an ISO 8601 timestamp suffix
- Returns: evaluation run result object

### Postconditions
- `run_inference` called exactly once
- `create_evaluation_run` called exactly once with all 4 metrics
- Return value of `run_platform_eval` is the return value of `create_evaluation_run`

---

## print_platform_results contract

```python
def print_platform_results(results: object) -> None:
    ...
```

### Behaviour
- Prints at least one line of output to stdout describing the results
- Does not raise exceptions for any valid `results` object
- Returns `None`
