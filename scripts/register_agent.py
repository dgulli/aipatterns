#!/usr/bin/env python3
"""Register an ADK agent with Gemini Enterprise via Discovery Engine API.

Usage:
    python scripts/register_agent.py \
        --project-id my-gcp-project \
        --app-id my-gemini-app \
        --agent-name "Foundational Agent" \
        --reasoning-engine-id 12345 \
        --region us-central1
"""

import argparse
import json
import sys

from src.agent_registration.register import register_agent


def main():
    parser = argparse.ArgumentParser(
        description="Register ADK agent with Gemini Enterprise"
    )
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--app-id", required=True)
    parser.add_argument("--agent-name", required=True)
    parser.add_argument("--description", default="")
    parser.add_argument(
        "--reasoning-engine-id",
        required=True,
    )
    parser.add_argument(
        "--region",
        default="us-central1",
    )
    parser.add_argument(
        "--endpoint-location",
        default="global",
    )
    parser.add_argument("--icon-uri", default=None)

    args = parser.parse_args()

    try:
        result = register_agent(
            project_id=args.project_id,
            app_id=args.app_id,
            display_name=args.agent_name,
            description=args.description or f"Agent: {args.agent_name}",
            reasoning_engine_id=args.reasoning_engine_id,
            reasoning_engine_location=args.region,
            endpoint_location=args.endpoint_location,
            icon_uri=args.icon_uri,
        )
    except RuntimeError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
