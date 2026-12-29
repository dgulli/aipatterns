#!/usr/bin/env python3
"""Deregister an ADK agent from Gemini Enterprise."""

import argparse

from src.agent_registration.deregister import deregister_agent


def main() -> None:
    parser = argparse.ArgumentParser(description="Deregister agent")
    parser.add_argument("--project-id", required=True)
    parser.add_argument("--app-id", required=True)
    parser.add_argument("--agent-id", required=True)
    parser.add_argument("--endpoint-location", default="global")
    args = parser.parse_args()

    success = deregister_agent(
        project_id=args.project_id,
        app_id=args.app_id,
        agent_id=args.agent_id,
        endpoint_location=args.endpoint_location,
    )
    if not success:
        raise SystemExit("Deregistration failed")


if __name__ == "__main__":
    main()
