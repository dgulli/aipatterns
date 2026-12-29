#!/usr/bin/env python3
"""Register a Pattern C Cloud Run MCP server in Agent Registry.

Uses the Agent Registry REST API (v1 — Generally Available).
Note: Cloud Run also supports automatic registration via
`--functional-type=mcp-server`, and Terraform manages Agent Registry
resources declaratively. This script handles explicit/external MCP
server registration in CI/CD pipelines.

Usage:
    python scripts/register_mcp_server.py \
        --project-id my-gcp-project \
        --location us-central1 \
        --service-id aipatterns-mcp-server \
        --mcp-server-url "https://mcp-sharepoint-xxxxx-xx.a.run.app" \
        --display-name "AIPatterns MCP Server" \
        --description "Pattern C external MCP server for AIPatterns"
"""

import argparse
import json
import re

import httpx

from src.agent_registration.auth import get_auth_token

_MAX_DISPLAY_NAME_LEN = 63
_RESOURCE_ID_RE = re.compile(r"^[a-z]([a-z0-9-]{2,61}[a-z0-9])$")


def slugify_resource_id(display_name: str) -> str:
    """Derive a valid RFC-1034 resource ID (4-63 chars) from a display name."""
    slug = re.sub(r"[^a-z0-9]+", "-", display_name.lower()).strip("-")
    if not slug or not slug[0].isalpha():
        slug = f"svc-{slug}" if slug else "mcp-service"
    slug = slug[:63].rstrip("-")
    if len(slug) < 4:
        slug = f"{slug}-svc"[:63]
    return slug


def build_registration_url(project_id: str, location: str = "global") -> str:
    """Build the Agent Registry service registration URL (v1 GA)."""
    return (
        f"https://agentregistry.googleapis.com"
        f"/v1/projects/{project_id}/locations/{location}/services"
    )


def build_registration_payload(
    display_name: str,
    description: str,
    mcp_server_url: str,
) -> dict:
    """Build the Agent Registry v1 Service registration request body."""
    if len(display_name) > _MAX_DISPLAY_NAME_LEN:
        raise ValueError(
            f"displayName must be at most {_MAX_DISPLAY_NAME_LEN} characters, "
            f"got {len(display_name)}"
        )
    return {
        "displayName": display_name,
        "description": description,
        "interfaces": [
            {
                "protocolBinding": "JSONRPC",
                "url": mcp_server_url,
            }
        ],
        "mcpServerSpec": {
            "type": "NO_SPEC",
        },
    }


def register_mcp_server(
    project_id: str,
    mcp_server_url: str,
    display_name: str,
    description: str,
    location: str = "global",
    service_id: str | None = None,
) -> dict:
    """Register an MCP server in Agent Registry (v1).

    Returns the created Service resource from the Agent Registry API.
    """
    resolved_service_id = service_id or slugify_resource_id(display_name)
    if not _RESOURCE_ID_RE.match(resolved_service_id):
        raise ValueError(
            f"service_id must match ^[a-z]([a-z0-9-]{{2,61}}[a-z0-9])$ "
            f"(4-63 chars), got: {resolved_service_id!r}"
        )

    token = get_auth_token()
    url = build_registration_url(project_id, location)
    payload = build_registration_payload(
        display_name=display_name,
        description=description,
        mcp_server_url=mcp_server_url,
    )

    response = httpx.post(
        url,
        params={"serviceId": resolved_service_id},
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Goog-User-Project": project_id,
        },
        timeout=30,
    )

    if response.status_code == 409:
        print("MCP server already registered (409 Conflict — skipping).")
        return {}

    if response.status_code not in (200, 201):
        raise SystemExit(
            f"Error registering MCP server: {response.status_code}\n{response.text}"
        )

    result = response.json()
    print(f"Registered MCP server: {result.get('name', 'unknown')}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Register a Pattern C MCP server in Agent Registry (v1)"
    )
    parser.add_argument("--project-id", required=True)
    parser.add_argument(
        "--location",
        default="global",
        help=(
            "Agent Registry location (e.g. 'global' or a supported region "
            "such as 'us-central1')."
        ),
    )
    parser.add_argument(
        "--service-id",
        default=None,
        help=(
            "RFC-1034 service ID (4-63 lowercase chars/digits/hyphens). "
            "Derived from --display-name if omitted."
        ),
    )
    parser.add_argument("--mcp-server-url", required=True)
    parser.add_argument("--display-name", required=True)
    parser.add_argument("--description", default="")

    args = parser.parse_args()

    result = register_mcp_server(
        project_id=args.project_id,
        mcp_server_url=args.mcp_server_url,
        display_name=args.display_name,
        description=args.description or f"MCP server: {args.display_name}",
        location=args.location,
        service_id=args.service_id,
    )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
