"""Research archetype agent.

A ParallelAgent runs two search sub-agents (Vertex AI Search grounding
and Google Search grounding) simultaneously, then a LoopAgent iteratively
refines the synthesized report.
"""

from google.adk.agents import LlmAgent, LoopAgent, ParallelAgent, SequentialAgent
from google.adk.tools import google_search

from src.archetypes.research.prompt import (
    GOOGLE_SEARCH_PROMPT,
    SYNTHESIS_PROMPT,
    VERTEX_SEARCH_PROMPT,
)
from src.rag.vertex_ai_search import create_vertex_ai_search_tool

# --- Tools ----------------------------------------------------------------

vertex_search_tool = create_vertex_ai_search_tool(
    project_id="PLACEHOLDER_PROJECT_ID",
    data_store_id="PLACEHOLDER_DATA_STORE_ID",
)

google_search_tool = google_search

# --- Parallel search sub-agents ------------------------------------------

vertex_search_agent = LlmAgent(
    name="vertex_search_agent",
    model="gemini-3.8-flash",
    instruction=VERTEX_SEARCH_PROMPT,
    tools=[vertex_search_tool],
)

google_search_agent = LlmAgent(
    name="google_search_agent",
    model="gemini-3.8-flash",
    instruction=GOOGLE_SEARCH_PROMPT,
    tools=[google_search_tool],
)

parallel_search = ParallelAgent(
    name="parallel_search",
    description="Run enterprise and public searches in parallel.",
    sub_agents=[vertex_search_agent, google_search_agent],
)

# --- Synthesis loop -------------------------------------------------------

synthesis_agent = LlmAgent(
    name="synthesis_agent",
    model="gemini-3.8-flash",
    instruction=SYNTHESIS_PROMPT,
    tools=[],
)

refinement_loop = LoopAgent(
    name="refinement_loop",
    description=(
        "Iteratively refine the research report until comprehensive. "
        "Exits when the synthesis agent outputs RESEARCH_COMPLETE."
    ),
    sub_agents=[synthesis_agent],
    max_iterations=5,
)

# --- Root agent -----------------------------------------------------------

root_agent = SequentialAgent(
    name="research_agent",
    description=(
        "Parallel search across enterprise and public sources, "
        "followed by iterative synthesis and refinement."
    ),
    sub_agents=[parallel_search, refinement_loop],
)
