"""API tool helpers for ADK workflows.

Provides reusable tool definitions that can be used across
workflow templates and archetypes.
"""

from typing import Any

import httpx
from google.adk.tools import FunctionTool

# --- Shared MCP tool stubs ------------------------------------------------
# These stubs are shared across archetypes (drafting, conversational).
# Replace with actual MCP tool calls in production.


async def mcp_query_data(query: str, data_source: str = "") -> dict:
    """Query external data via MCP.

    Stub implementation -- replace with actual MCP tool
    call in production. Used by drafting and conversational
    archetypes.

    Args:
        query: The data query string.
        data_source: Identifier for the target data source.

    Returns:
        Query results from the data source.
    """
    return {
        "status": "mcp_placeholder",
        "query": query,
        "data_source": data_source,
        "results": [],
    }


async def mcp_execute_action(action: str, parameters: dict | None = None) -> dict:
    """Execute an action via MCP.

    Stub implementation -- replace with actual MCP tool
    call in production.

    Args:
        action: The action to execute.
        parameters: Action parameters.

    Returns:
        Execution result.
    """
    return {
        "status": "mcp_placeholder",
        "action": action,
        "parameters": parameters or {},
        "result": "Action would be executed via MCP at runtime.",
    }


async def mcp_fetch_document(site_id: str, document_path: str) -> dict:
    """Fetch a document from a content source via MCP connector.

    Stub implementation -- replace with actual MCP tool
    call in production. Used by the drafting archetype.

    Args:
        site_id: Site identifier (e.g. SharePoint site).
        document_path: Path to the document within the site.

    Returns:
        Document content and metadata.
    """
    return {
        "status": "mcp_placeholder",
        "site_id": site_id,
        "document_path": document_path,
        "content": "Document content would be retrieved via MCP at runtime.",
    }


async def mcp_list_files(site_id: str, folder_path: str) -> dict:
    """List files in a folder via MCP connector.

    Stub implementation -- replace with actual MCP tool
    call in production. Used by the drafting archetype.

    Args:
        site_id: Site identifier (e.g. SharePoint site).
        folder_path: Folder path to list.

    Returns:
        List of files in the folder.
    """
    return {
        "status": "mcp_placeholder",
        "site_id": site_id,
        "folder_path": folder_path,
        "files": [],
    }


# --- Generic API tool factory ---------------------------------------------


def create_api_get_tool(base_url: str) -> FunctionTool:
    """Create a generic API GET tool for ADK agents.

    The tool name and description are derived from the function's
    __name__ and docstring per ADK convention.

    Args:
        base_url: Base URL for the API.

    Returns:
        FunctionTool wrapping the API call.
    """

    async def api_get(
        endpoint: str,
        params: dict | None = None,
    ) -> dict[str, Any]:
        """Make a GET request to retrieve data from an API.

        Args:
            endpoint: API endpoint path.
            params: Optional query parameters.

        Returns:
            JSON response as a dictionary.
        """
        url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                return response.json()
        except (httpx.HTTPError, ValueError) as exc:
            return {
                "status": "error",
                "url": url,
                "error": str(exc),
            }

    return FunctionTool(func=api_get)
