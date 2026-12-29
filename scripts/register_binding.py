#!/usr/bin/env python3
"""Create an Agent Registry Binding connecting an agent to an MCP server.

Uses the Agent Registry REST API (v1 — Generally Available).
A Binding declares the relationship between a source agent, a target
resource (MCP server or endpoint), and an AuthProvider binding, enabling
Agent Gateway governance and the Agent Observability topology view.

Usage:
    python scripts/register_binding.py \\
        --project-id PROJECT_ID \\
        --location us-central1 \\
        --binding-id foundational-to-mcp \\
        --agent-urn AGENT_URN \\
        --mcp-server-urn MCP_URN \\
        --auth-provider projects/PROJECT_ID/locations/LOCATION/authProviders/AUTH_ID \\
        --display-name "Agent to MCP Server"
"""

import argparse
import re

import httpx

from src.agent_registration.auth import get_auth_token

_BINDING_API = "https://agentregistry.googleapis.com/v1/projects/{project}/locations/{location}/bindings"
_MAX_DISPLAY_NAME_LEN = 63
_RESOURCE_ID_RE = re.compile(r"^[a-z]([a-z0-9-]{2,61}[a-z0-9])$")


def slugify_binding_id(display_name: str) -> str:
    """Derive a valid RFC-1034 bindingId (4-63 chars) from a display name."""
    slug = re.sub(r"[^a-z0-9]+", "-", display_name.lower()).strip("-")
    if not slug or not slug[0].isalpha():
        slug = f"bnd-{slug}" if slug else "agent-binding"
    slug = slug[:63].rstrip("-")
    if len(slug) < 4:
        slug = f"{slug}-bnd"[:63]
    return slug


def create_binding(
    project_id: str,
    location: str,
    agent_urn: str,
    mcp_server_urn: str,
    display_name: str,
    auth_provider: str,
    description: str = "",
    binding_id: str | None = None,
    scopes: list[str] | None = None,
) -> dict:
    """Create a Binding in Agent Registry (v1) connecting agent → MCP server.

    Returns the created Binding resource, or {} if already exists (409).
    Raises SystemExit on other errors.
    """
    if len(display_name) > _MAX_DISPLAY_NAME_LEN:
        raise SystemExit(
            f"displayName must be at most {_MAX_DISPLAY_NAME_LEN} characters, "
            f"got {len(display_name)}: {display_name!r}"
        )
    if not auth_provider:
        raise SystemExit("auth_provider is required by Agent Registry v1 Bindings.")

    resolved_binding_id = binding_id or slugify_binding_id(display_name)
    if not _RESOURCE_ID_RE.match(resolved_binding_id):
        raise SystemExit(
            f"bindingId must match ^[a-z]([a-z0-9-]{{2,61}}[a-z0-9])$ "
            f"(4-63 chars), got: {resolved_binding_id!r}"
        )

    token = get_auth_token()
    url = _BINDING_API.format(project=project_id, location=location)
    auth_provider_binding: dict = {"authProvider": auth_provider}
    if scopes:
        auth_provider_binding["scopes"] = scopes

    payload = {
        "displayName": display_name,
        "description": description or f"Agent → MCP server binding: {display_name}",
        "source": {"identifier": agent_urn},
        "target": {"identifier": mcp_server_urn},
        "authProviderBinding": auth_provider_binding,
    }
    response = httpx.post(
        url,
        params={"bindingId": resolved_binding_id},
        json=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "X-Goog-User-Project": project_id,
        },
        timeout=30,
    )

    if response.status_code == 409:
        print("Binding already exists (409 Conflict — skipping).")
        return {}

    if response.status_code not in (200, 201):
        raise SystemExit(
            f"Error creating binding: {response.status_code}\n{response.text}"
        )

    result = response.json()
    print(f"Created binding: {result.get('name', 'unknown')}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create an Agent Registry Binding (agent → MCP server)"
    )
    parser.add_argument("--project-id", required=True)
    parser.add_argument(
        "--location",
        default="us-central1",
        help="Agent Registry location (default: us-central1)",
    )
    parser.add_argument(
        "--binding-id",
        default=None,
        help=(
            "RFC-1034 binding ID (4-63 lowercase chars/digits/hyphens). "
            "Derived from --display-name if omitted."
        ),
    )
    parser.add_argument(
        "--agent-urn",
        required=True,
        help=(
            "Source agent URN "
            "(urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER"
            ":locations:REGION:reasoningEngines:AGENT_ID)"
        ),
    )
    parser.add_argument(
        "--mcp-server-urn",
        required=True,
        help="Target MCP server URN (urn:mcp:...)",
    )
    parser.add_argument(
        "--auth-provider",
        required=True,
        help=(
            "Required AuthProvider resource name "
            "(projects/{project}/locations/{location}/authProviders/{id})"
        ),
    )
    parser.add_argument(
        "--scope",
        action="append",
        dest="scopes",
        default=None,
        help="Optional OAuth2 scope for the AuthProvider (repeatable).",
    )
    parser.add_argument(
        "--display-name",
        default="Agent → MCP Server Binding",
        help="Human-readable binding name",
    )
    parser.add_argument("--description", default="")

    args = parser.parse_args()
    create_binding(
        project_id=args.project_id,
        location=args.location,
        agent_urn=args.agent_urn,
        mcp_server_urn=args.mcp_server_urn,
        display_name=args.display_name,
        auth_provider=args.auth_provider,
        description=args.description,
        binding_id=args.binding_id,
        scopes=args.scopes,
    )


if __name__ == "__main__":
    main()
