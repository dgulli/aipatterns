"""Foundational archetype agent.

A simple SequentialAgent with basic API GET tools.
Single-step workflow for straightforward data retrieval tasks.
"""

from google.adk.agents import LlmAgent, SequentialAgent

from src.archetypes.foundational.prompt import FOUNDATIONAL_PROMPT
from src.workflows.core.tools import create_api_get_tool

# --- Tools ----------------------------------------------------------------

api_get_tool = create_api_get_tool(
    base_url="https://api.example.com",
)

# --- Agent ----------------------------------------------------------------

llm_agent = LlmAgent(
    name="foundational_llm",
    model="gemini-3.8-flash",
    instruction=FOUNDATIONAL_PROMPT,
    tools=[api_get_tool],
)

root_agent = SequentialAgent(
    name="foundational_agent",
    description="Simple single-step agent for basic API interactions.",
    sub_agents=[llm_agent],
)
