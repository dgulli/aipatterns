"""SharePoint MCP server using FastMCP.

Provides tools for agents to access SharePoint content via
the Microsoft Graph API. Uses Workload Identity Federation
to exchange GCP OIDC tokens for Entra ID access tokens.

Deploy to Cloud Run with streamable HTTP transport.
"""

import logging
import os
from typing import TypedDict

from fastmcp import FastMCP

from .otel_setup import configure_otel

configure_otel("sharepoint-mcp-server")


class SiteInfo(TypedDict):
    id: str
    name: str
    webUrl: str


class ContentItem(TypedDict):
    name: str
    type: str
    webUrl: str
    size: int


logger = logging.getLogger(__name__)

mcp = FastMCP(
    name="sharepoint-connector",
    instructions=(
        "Access SharePoint sites and content. "
        "Use list_sites to discover available sites, "
        "then get_site_content to retrieve documents."
    ),
)

GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"


def _get_tenant_id() -> str:
    return os.environ.get("AZURE_TENANT_ID", "")


def _get_client_id() -> str:
    return os.environ.get("AZURE_CLIENT_ID", "")


def _get_azure_token() -> str:
    """Exchange GCP OIDC token for Azure access token.

    Uses Workload Identity Federation: GCP service account →
    Entra ID federated credential → Microsoft Graph token.
    """
    try:
        import httpx
        from azure.identity import (
            ClientAssertionCredential,
        )
    except ImportError as exc:
        raise RuntimeError(
            "azure-identity is required: pip install azure-identity"
        ) from exc

    try:

        def _get_gcp_token():
            resp = httpx.get(
                "http://metadata.google.internal"
                "/computeMetadata/v1/instance"
                "/service-accounts/default/identity",
                params={
                    "audience": "api://AzureADTokenExchange",
                },
                headers={"Metadata-Flavor": "Google"},
            )
            return resp.text

        credential = ClientAssertionCredential(
            tenant_id=_get_tenant_id(),
            client_id=_get_client_id(),
            func=_get_gcp_token,
        )
        token = credential.get_token(
            "https://graph.microsoft.com/.default",
        )
        return token.token
    except Exception as exc:
        logger.warning("Azure token exchange failed: %s", exc)
        fallback = os.environ.get("AZURE_ACCESS_TOKEN", "")
        if not fallback:
            raise RuntimeError(
                "Azure token exchange failed and no AZURE_ACCESS_TOKEN env var set"
            ) from exc
        return fallback


def _graph_headers() -> dict:
    """Build headers for Microsoft Graph API calls."""
    token = _get_azure_token()
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


@mcp.tool()
def list_sites(search_query: str = "") -> list[SiteInfo]:
    """List available SharePoint sites.

    Args:
        search_query: Optional search term to filter sites.

    Returns:
        List of site dicts with id, name, webUrl.
    """
    import httpx

    url = f"{GRAPH_BASE_URL}/sites"
    params = {"search": search_query} if search_query else None
    resp = httpx.get(url, params=params, headers=_graph_headers())
    resp.raise_for_status()
    data = resp.json()
    return [
        {
            "id": site["id"],
            "name": site.get("displayName", ""),
            "webUrl": site.get("webUrl", ""),
        }
        for site in data.get("value", [])
    ]


@mcp.tool()
def get_site_content(
    site_id: str,
    path: str = "/",
) -> list[ContentItem]:
    """Get content from a SharePoint site.

    Args:
        site_id: SharePoint site ID.
        path: Path within the site's drive.

    Returns:
        List of items with name, type, webUrl.
    """
    import httpx

    url = f"{GRAPH_BASE_URL}/sites/{site_id}/drive/root:{path}:/children"

    resp = httpx.get(url, headers=_graph_headers())
    resp.raise_for_status()
    data = resp.json()
    return [
        {
            "name": item.get("name", ""),
            "type": ("folder" if "folder" in item else "file"),
            "webUrl": item.get("webUrl", ""),
            "size": item.get("size", 0),
        }
        for item in data.get("value", [])
    ]


@mcp.tool()
def get_file_content(
    site_id: str,
    item_id: str,
) -> str:
    """Get the text content of a file from SharePoint.

    Args:
        site_id: SharePoint site ID.
        item_id: File item ID.

    Returns:
        File content as text.
    """
    import httpx

    url = f"{GRAPH_BASE_URL}/sites/{site_id}/drive/items/{item_id}/content"

    resp = httpx.get(
        url,
        headers=_graph_headers(),
        follow_redirects=True,
    )
    resp.raise_for_status()
    return resp.text[:10000]  # Limit response size


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    mcp.run(
        transport="streamable-http",
        host="0.0.0.0",
        port=port,
    )
