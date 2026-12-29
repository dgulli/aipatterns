#!/usr/bin/env python3
"""Run agent evaluation suite.

Usage:
    python scripts/run_evaluation.py \
        --test-cases src/evaluation/test_cases/foundational.yaml \
        --agent-engine-id RESOURCE_ID \
        --project-id my-gcp-project \
        --region us-central1
"""

import argparse
import sys

from src.evaluation.runner import (
    load_test_cases,
    print_results,
    run_evaluation,
)
from src.integrations.common import (
    extract_session_id,
    extract_stream_text,
    resolve_agent_resource_name,
)


def create_agent_query_fn(
    project_id: str,
    region: str,
    agent_engine_id: str,
):
    """Create a query function for a deployed agent."""
    import agentplatform

    client = agentplatform.Client(
        project=project_id,
        location=region,
    )
    resource_name = resolve_agent_resource_name(
        agent_engine_id,
        project=project_id,
        region=region,
    )
    remote_agent = client.runtimes.get(name=resource_name)

    session_id: str | None = None

    def query(prompt: str) -> str:
        nonlocal session_id
        if session_id is None:
            session = remote_agent.create_session(
                user_id="eval-runner",
            )
            session_id = extract_session_id(session)

        response = remote_agent.stream_query(
            user_id="eval-runner",
            session_id=session_id,
            message=prompt,
        )

        return extract_stream_text(response)

    return query


def main():
    parser = argparse.ArgumentParser(
        description="Run agent evaluation suite",
    )
    parser.add_argument(
        "--test-cases",
        required=True,
        help="Path to YAML test case file",
    )
    parser.add_argument(
        "--agent-engine-id",
        required=True,
    )
    parser.add_argument("--project-id", required=True)
    parser.add_argument(
        "--region",
        default="us-central1",
    )
    parser.add_argument(
        "--platform-eval",
        action="store_true",
        help="Run client.evals platform eval alongside custom suite",
    )
    parser.add_argument(
        "--agent-engine-resource-name",
        default=None,
        help=(
            "Full Vertex AI resource name for the agent "
            "(projects/P/locations/L/reasoningEngines/R)"
        ),
    )
    parser.add_argument(
        "--staging-bucket",
        default=None,
        help="GCS bucket name (no gs:// prefix) for eval result storage",
    )

    args = parser.parse_args()

    if args.platform_eval:
        missing = []
        if not args.agent_engine_resource_name:
            missing.append("--agent-engine-resource-name")
        if not args.staging_bucket:
            missing.append("--staging-bucket")
        if missing:
            print(
                f"Error: --platform-eval requires: {', '.join(missing)}",
                file=sys.stderr,
            )
            sys.exit(1)

    test_cases = load_test_cases(args.test_cases)
    if not test_cases:
        print("No test cases found")
        sys.exit(1)

    query_fn = create_agent_query_fn(
        args.project_id,
        args.region,
        args.agent_engine_id,
    )

    print(f"Running {len(test_cases)} test cases...")
    results = run_evaluation(query_fn, test_cases)
    all_passed = print_results(results)

    if args.platform_eval:
        import agentplatform

        from src.evaluation.platform_eval import (
            print_platform_results,
            run_platform_eval,
        )

        eval_client = agentplatform.Client(
            project=args.project_id,
            location=args.region,
        )
        prompts = [tc["input_prompt"] for tc in test_cases]
        platform_results = run_platform_eval(
            eval_client,
            args.agent_engine_resource_name,
            prompts,
            args.staging_bucket,
        )
        print_platform_results(platform_results)

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()
