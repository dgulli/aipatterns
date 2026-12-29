"""Drafting archetype agent.

A SequentialAgent combining a drafting sub-agent with a review sub-agent.
References SharePoint MCP connector for document data access.
"""

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.tools import FunctionTool

from src.archetypes.drafting.prompt import DRAFTING_PROMPT, REVIEW_PROMPT
from src.workflows.core.tools import mcp_fetch_document, mcp_list_files

# --- Tools (shared MCP stubs from core/tools.py) -------------------------

sharepoint_fetch_tool = FunctionTool(
    func=mcp_fetch_document,
)

sharepoint_list_tool = FunctionTool(
    func=mcp_list_files,
)

# --- Sub-agents -----------------------------------------------------------

drafting_agent = LlmAgent(
    name="drafter",
    model="gemini-3.8-flash",
    instruction=DRAFTING_PROMPT,
    tools=[sharepoint_fetch_tool, sharepoint_list_tool],
)

review_agent = LlmAgent(
    name="reviewer",
    model="gemini-3.8-flash",
    instruction=REVIEW_PROMPT,
    tools=[],
)

# --- Root agent -----------------------------------------------------------

root_agent = SequentialAgent(
    name="drafting_agent",
    description=(
        "Sequential workflow: draft a document from SharePoint data, "
        "then review for completeness and consistency."
    ),
    sub_agents=[drafting_agent, review_agent],
)
