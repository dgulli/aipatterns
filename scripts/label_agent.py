"""CLI to backfill or re-apply FinOps labels on an existing Agent Runtime.

``scripts/deploy_agent.py`` accepts ``--label key=value`` directly at deploy
time via ``AgentRuntimeConfig.labels``. Use this script as a standalone helper
to backfill or update FinOps labels on already-deployed Reasoning Engines via
REST PATCH without redeploying agent code.
"""

import argparse

import google.auth
import google.auth.transport.requests
import httpx


def patch_labels(
    agent_id: str,
    project: str,
    region: str,
    labels: dict[str, str],
) -> str:
    """PATCH labels onto a Reasoning Engine via the Vertex AI REST API.

    Returns:
        The agent_id on success.

    Raises:
        RuntimeError: If the PATCH request fails.
    """
    credentials, _ = google.auth.default(
        scopes=["https://www.googleapis.com/auth/cloud-platform"]
    )
    auth_req = google.auth.transport.requests.Request()
    credentials.refresh(auth_req)

    url = (
        f"https://{region}-aiplatform.googleapis.com/v1"
        f"/projects/{project}/locations/{region}/reasoningEngines/{agent_id}"
    )
    headers = {
        "Authorization": f"Bearer {credentials.token}",
        "Content-Type": "application/json",
    }
    params = {"updateMask": "labels"}
    body = {"labels": labels}

    response = httpx.patch(url, headers=headers, params=params, json=body)
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(
            f"Failed to patch labels on Reasoning Engine {agent_id}: {exc}"
        ) from exc

    return agent_id


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="Apply FinOps labels to a deployed Vertex AI Reasoning Engine."
    )
    parser.add_argument("--agent-id", required=True, help="Reasoning Engine ID")
    parser.add_argument("--project", required=True, help="GCP project ID")
    parser.add_argument("--region", required=True, help="GCP region")
    parser.add_argument("--team", required=True, help="team label value")
    parser.add_argument("--environment", required=True, help="environment label value")
    parser.add_argument("--cost-center", required=True, help="cost-center label value")
    parser.add_argument(
        "--business-unit", required=True, help="business-unit label value"
    )

    args = parser.parse_args(argv)

    labels = {
        "team": args.team,
        "environment": args.environment,
        "cost-center": args.cost_center,
        "business-unit": args.business_unit,
        "managed-by": "terraform",
    }

    agent_id = patch_labels(
        agent_id=args.agent_id,
        project=args.project,
        region=args.region,
        labels=labels,
    )
    print(f"Labels applied to Reasoning Engine {agent_id}")


if __name__ == "__main__":
    main()
