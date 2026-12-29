"""Conversational archetype agent.

A multi-agent orchestrator using LlmAgent with sub_agents for A2A routing.
The root agent acts as a conversational router, delegating to specialist
sub-agents based on user intent. References MCP tools for data access.

Session persistence and cross-session memory are managed automatically by
``AdkApp`` (see ``app.py``): when deployed to Agent Runtime, ``AdkApp.set_up()``
reads ``GOOGLE_CLOUD_AGENT_ENGINE_ID`` and ``GOOGLE_CLOUD_AGENT_ENGINE_LOCATION``
to wire ``VertexAiSessionService`` and ``VertexAiMemoryBankService``, and falls
back to in-memory services during local development and CI.
"""

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool

from src.archetypes.conversational.prompt import (
    DATA_LOOKUP_PROMPT,
    ROUTER_PROMPT,
    TASK_EXECUTOR_PROMPT,
)
from src.workflows.core.tools import mcp_execute_action, mcp_query_data

# --- Tools (shared MCP stubs from core/tools.py) -------------------------

data_query_tool = FunctionTool(func=mcp_query_data)

execute_action_tool = FunctionTool(func=mcp_execute_action)

# --- Specialist sub-agents ------------------------------------------------

data_lookup_agent = LlmAgent(
    name="data_lookup_agent",
    model="gemini-3.8-flash",
    instruction=DATA_LOOKUP_PROMPT,
    tools=[data_query_tool],
)

task_executor_agent = LlmAgent(
    name="task_executor_agent",
    model="gemini-3.8-flash",
    instruction=TASK_EXECUTOR_PROMPT,
    tools=[execute_action_tool],
)

# --- Root agent (conversational router) -----------------------------------

root_agent = LlmAgent(
    name="conversational_agent",
    model="gemini-3.8-flash",
    description=(
        "Conversational front-door agent that routes user requests "
        "to specialist sub-agents via A2A protocol."
    ),
    instruction=ROUTER_PROMPT,
    sub_agents=[data_lookup_agent, task_executor_agent],
)
