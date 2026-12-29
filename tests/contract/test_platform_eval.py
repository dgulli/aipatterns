"""Contract tests for src/evaluation/platform_eval.py.

Validates the client.evals API call shape per
specs/018-client-evals-platform-eval/contracts/platform_eval_contract.md.
No live GCP credentials required.
"""

from unittest.mock import MagicMock

import pandas as pd
import pytest

from src.evaluation.platform_eval import (
    print_platform_results,
    run_platform_eval,
)

AGENT_RESOURCE_NAME = "projects/123/locations/us-central1/reasoningEngines/456"
PROMPTS = ["What is your name?", "What can you help with?"]
STAGING_BUCKET = "my-eval-bucket"


@pytest.fixture()
def mock_client():
    client = MagicMock()
    client.evals.run_inference.return_value = MagicMock(name="dataset_with_inference")
    client.evals.create_evaluation_run.return_value = MagicMock(
        name="evaluation_run_result"
    )
    return client


def test_run_platform_eval_calls_run_inference(mock_client):
    run_platform_eval(mock_client, AGENT_RESOURCE_NAME, PROMPTS, STAGING_BUCKET)

    mock_client.evals.run_inference.assert_called_once()
    _, kwargs = mock_client.evals.run_inference.call_args
    assert kwargs["agent"] == AGENT_RESOURCE_NAME
    src_df = kwargs["src"]
    assert isinstance(src_df, pd.DataFrame)
    assert list(src_df.columns) == ["prompt"]
    assert list(src_df["prompt"]) == PROMPTS


def test_run_platform_eval_calls_create_evaluation_run_with_4_metrics(mock_client):
    run_platform_eval(mock_client, AGENT_RESOURCE_NAME, PROMPTS, STAGING_BUCKET)

    mock_client.evals.create_evaluation_run.assert_called_once()
    _, kwargs = mock_client.evals.create_evaluation_run.call_args
    assert kwargs["dataset"] is mock_client.evals.run_inference.return_value
    metrics = kwargs["metrics"]
    assert len(metrics) == 4
    assert [m.name for m in metrics] == [
        "FINAL_RESPONSE_QUALITY",
        "TOOL_USE_QUALITY",
        "HALLUCINATION",
        "SAFETY",
    ]
    dest = kwargs["dest"]
    assert dest.startswith(f"gs://{STAGING_BUCKET}/eval-results/")
    assert dest.endswith("/")


def test_run_platform_eval_returns_evaluation_run_result(mock_client):
    result = run_platform_eval(
        mock_client, AGENT_RESOURCE_NAME, PROMPTS, STAGING_BUCKET
    )
    assert result is mock_client.evals.create_evaluation_run.return_value


def test_print_platform_results_does_not_raise(mock_client, capsys):
    result = mock_client.evals.create_evaluation_run.return_value
    print_platform_results(result)
    captured = capsys.readouterr()
    assert captured.out.strip() != ""


def test_run_evaluation_platform_eval_requires_resource_name():
    """FR-004: --platform-eval without required args exits non-zero."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    repo_root = Path(__file__).parents[2]
    env = {**os.environ, "PYTHONPATH": str(repo_root)}
    result = subprocess.run(
        [
            sys.executable,
            "scripts/run_evaluation.py",
            "--test-cases",
            "src/evaluation/test_cases/foundational.yaml",
            "--agent-engine-id",
            "fake-id",
            "--project-id",
            "fake-project",
            "--platform-eval",
        ],
        capture_output=True,
        text=True,
        cwd=repo_root,
        env=env,
    )
    assert result.returncode == 1
    assert "--agent-engine-resource-name" in result.stderr
    assert "--staging-bucket" in result.stderr
