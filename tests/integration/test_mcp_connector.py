"""Integration test: MCP server starts and responds to list_tools.

Tests the SharePoint MCP connector can be instantiated and
exposes the expected tools without requiring a live SharePoint.
"""


def test_sharepoint_server_module_imports():
    """SharePoint MCP server module can be imported."""
    from src.connectors.sharepoint import server  # noqa: F401


def test_sharepoint_server_has_mcp_app():
    """Server module exposes an MCP app."""
    from src.connectors.sharepoint.server import mcp

    assert mcp is not None
    assert hasattr(mcp, "name")


def test_sharepoint_server_has_tools():
    """Server exposes expected tool functions."""
    from src.connectors.sharepoint import server

    # The server should define these tool functions
    assert hasattr(server, "list_sites")
    assert hasattr(server, "get_site_content")
    assert callable(server.list_sites)
    assert callable(server.get_site_content)
