"""Evaluation test: Conversational archetype structure.

Validates that the conversational archetype has A2A routing capabilities
with specialist sub-agents and MCP tool references. No live GCP calls.
"""

from google.adk.agents import LlmAgent
from google.adk.memory import InMemoryMemoryService
from google.adk.sessions import InMemorySessionService
from vertexai.agent_engines import AdkApp

from src.archetypes.conversational.agent import root_agent
from src.archetypes.conversational.app import app as conversational_app


class TestConversationalArchetypeStructure:
    """Verify the conversational archetype agent structure."""

    def test_root_agent_exists(self):
        assert root_agent is not None

    def test_root_agent_is_llm_agent(self):
        assert isinstance(root_agent, LlmAgent)

    def test_root_agent_name(self):
        assert root_agent.name == "conversational_agent"

    def test_root_agent_model(self):
        assert root_agent.model == "gemini-3.8-flash"

    def test_root_agent_has_routing_instruction(self):
        assert root_agent.instruction is not None
        assert "route" in root_agent.instruction.lower()

    def test_has_sub_agents(self):
        assert len(root_agent.sub_agents) >= 2

    def test_has_data_lookup_agent(self):
        names = [a.name for a in root_agent.sub_agents]
        assert "data_lookup_agent" in names

    def test_has_task_executor_agent(self):
        names = [a.name for a in root_agent.sub_agents]
        assert "task_executor_agent" in names

    def test_data_lookup_has_mcp_tool(self):
        lookup = [a for a in root_agent.sub_agents if a.name == "data_lookup_agent"][0]
        tool_names = [t.name for t in lookup.tools]
        assert "mcp_query_data" in tool_names

    def test_task_executor_has_mcp_tool(self):
        subs = root_agent.sub_agents
        executor = [a for a in subs if a.name == "task_executor_agent"][0]
        tool_names = [t.name for t in executor.tools]
        assert "mcp_execute_action" in tool_names

    def test_all_sub_agents_are_llm_agents(self):
        for agent in root_agent.sub_agents:
            assert isinstance(agent, LlmAgent)

    def test_all_sub_agents_use_correct_model(self):
        for agent in root_agent.sub_agents:
            assert agent.model == "gemini-3.8-flash"

    def test_app_defaults_to_in_memory_services_locally(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLOUD_AGENT_ENGINE_ID", raising=False)
        local_app = AdkApp(agent=root_agent)
        local_app.set_up()

        assert isinstance(
            local_app._tmpl_attrs["session_service"], InMemorySessionService
        )
        assert isinstance(
            local_app._tmpl_attrs["memory_service"], InMemoryMemoryService
        )

    def test_app_has_no_custom_service_builders_overriding_runtime(self):
        assert conversational_app._tmpl_attrs.get("session_service_builder") is None
        assert conversational_app._tmpl_attrs.get("memory_service_builder") is None
