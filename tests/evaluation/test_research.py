"""Evaluation test: Research archetype structure.

Validates that the research archetype has parallel sub-agents with
search grounding tools and a refinement loop. No live GCP calls.
"""

from google.adk.agents import LoopAgent, ParallelAgent, SequentialAgent

from src.archetypes.research.agent import root_agent


class TestResearchArchetypeStructure:
    """Verify the research archetype agent structure."""

    def test_root_agent_exists(self):
        assert root_agent is not None

    def test_root_agent_is_sequential(self):
        assert isinstance(root_agent, SequentialAgent)

    def test_root_agent_name(self):
        assert root_agent.name == "research_agent"

    def test_has_two_sub_agents(self):
        assert len(root_agent.sub_agents) == 2

    def test_first_sub_agent_is_parallel(self):
        parallel = root_agent.sub_agents[0]
        assert isinstance(parallel, ParallelAgent)

    def test_parallel_has_two_search_agents(self):
        parallel = root_agent.sub_agents[0]
        assert len(parallel.sub_agents) == 2

    def test_parallel_contains_vertex_search_agent(self):
        parallel = root_agent.sub_agents[0]
        names = [a.name for a in parallel.sub_agents]
        assert "vertex_search_agent" in names

    def test_parallel_contains_google_search_agent(self):
        parallel = root_agent.sub_agents[0]
        names = [a.name for a in parallel.sub_agents]
        assert "google_search_agent" in names

    def test_vertex_agent_has_search_tool(self):
        parallel = root_agent.sub_agents[0]
        vertex = [a for a in parallel.sub_agents if a.name == "vertex_search_agent"][0]
        assert len(vertex.tools) >= 1

    def test_google_agent_has_search_tool(self):
        parallel = root_agent.sub_agents[0]
        google = [a for a in parallel.sub_agents if a.name == "google_search_agent"][0]
        assert len(google.tools) >= 1

    def test_second_sub_agent_is_loop(self):
        loop = root_agent.sub_agents[1]
        assert isinstance(loop, LoopAgent)

    def test_loop_has_synthesis_agent(self):
        loop = root_agent.sub_agents[1]
        assert len(loop.sub_agents) >= 1
        names = [a.name for a in loop.sub_agents]
        assert "synthesis_agent" in names

    def test_loop_max_iterations(self):
        loop = root_agent.sub_agents[1]
        assert loop.max_iterations == 5

    def test_all_sub_agents_use_correct_model(self):
        parallel = root_agent.sub_agents[0]
        loop = root_agent.sub_agents[1]
        for agent in parallel.sub_agents:
            assert agent.model == "gemini-3.8-flash"
        for agent in loop.sub_agents:
            assert agent.model == "gemini-3.8-flash"
