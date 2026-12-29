"""Evaluation test: Foundational archetype structure.

Validates that the foundational archetype agent can be instantiated
and has the correct agent type, tools, and sub-agents.
No live GCP calls — tests structure only.
"""

from google.adk.agents import LlmAgent, SequentialAgent

from src.archetypes.foundational.agent import root_agent


class TestFoundationalArchetypeStructure:
    """Verify the foundational archetype agent structure."""

    def test_root_agent_exists(self):
        assert root_agent is not None

    def test_root_agent_is_sequential(self):
        assert isinstance(root_agent, SequentialAgent)

    def test_root_agent_name(self):
        assert root_agent.name == "foundational_agent"

    def test_has_sub_agents(self):
        assert len(root_agent.sub_agents) == 1

    def test_sub_agent_is_llm_agent(self):
        llm = root_agent.sub_agents[0]
        assert isinstance(llm, LlmAgent)

    def test_sub_agent_model(self):
        llm = root_agent.sub_agents[0]
        assert llm.model == "gemini-3.8-flash"

    def test_sub_agent_has_api_get_tool(self):
        llm = root_agent.sub_agents[0]
        tool_names = [t.name for t in llm.tools]
        assert "api_get" in tool_names

    def test_sub_agent_has_instruction(self):
        llm = root_agent.sub_agents[0]
        assert llm.instruction is not None
        assert len(llm.instruction) > 0
