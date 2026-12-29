"""Platform eval integration via client.evals API.

Calls client.evals.run_inference then client.evals.create_evaluation_run
with the four standard rubric metrics. Intended to supplement the custom
evaluation suite in runner.py.
"""

from datetime import datetime, timezone

import agentplatform
import pandas as pd
from agentplatform import types


def run_platform_eval(
    client: agentplatform.Client,
    agent_resource_name: str,
    prompts: list[str],
    staging_bucket: str,
    agent_info: object | None = None,
) -> object:
    dataset_with_inference = client.evals.run_inference(
        agent=agent_resource_name,
        src=pd.DataFrame({"prompt": prompts}),
    )
    dest = (
        f"gs://{staging_bucket}/eval-results/"
        f"{datetime.now(tz=timezone.utc).isoformat()}/"
    )
    eval_kwargs: dict = {
        "dataset": dataset_with_inference,
        "metrics": [
            types.RubricMetric.FINAL_RESPONSE_QUALITY,
            types.RubricMetric.TOOL_USE_QUALITY,
            types.RubricMetric.HALLUCINATION,
            types.RubricMetric.SAFETY,
        ],
        "dest": dest,
    }
    if agent_info is not None:
        eval_kwargs["agent_info"] = agent_info
        eval_kwargs["agent"] = agent_resource_name
    return client.evals.create_evaluation_run(**eval_kwargs)


def print_platform_results(results: object) -> None:
    print("\n=== Platform Eval Results ===")
    print(results)
