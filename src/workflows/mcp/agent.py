"""MCP Integration Workflow Template.

Demonstrates how to connect an ADK agent to an external tool server
using the Model Context Protocol (MCP) over Server-Sent Events (SSE).

The ``McpToolset`` with ``SseConnectionParams`` lets the agent discover
and invoke tools hosted on a remote MCP server at runtime.

Prerequisites:
    Start a sample MCP server (e.g. the official simple-tool example)::

        uvx --from 'git+https://github.com/\
        modelcontextprotocol/python-sdk.git' \
            mcp-simple-tool --transport sse --port 3000

Use when: integrating with external tool servers, shared tool registries,
          or any MCP-compatible service.
"""

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import SseConnectionParams

# --- MCP Toolset ---------------------------------------------------------
# Connects to a remote MCP server over SSE.  Adjust the URL to match your
# running MCP server.

mcp_toolset = McpToolset(
    connection_params=SseConnectionParams(
        url="http://localhost:3000/sse",
    ),
)

# --- Root agent ----------------------------------------------------------

root_agent = LlmAgent(
    name="mcp_workflow",
    model="gemini-3.8-flash",
    instruction=(
        "You are a helpful assistant with access to tools provided by a "
        "remote MCP server. Use the available tools to answer the user's "
        "questions. If a tool call fails, explain the error clearly."
    ),
    description="Agent that consumes tools from a remote MCP server via SSE.",
    tools=[mcp_toolset],
)
