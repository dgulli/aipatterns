"""Evaluation test: Drafting archetype structure.

Validates that the drafting archetype has a sequential workflow with
MCP tool references for SharePoint. No live GCP calls.
"""

from google.adk.agents import LlmAgent, SequentialAgent

from src.archetypes.drafting.agent import root_agent


class TestDraftingArchetypeStructure:
    """Verify the drafting archetype agent structure."""

    def test_root_agent_exists(self):
        assert root_agent is not None

    def test_root_agent_is_sequential(self):
        assert isinstance(root_agent, SequentialAgent)

    def test_root_agent_name(self):
        assert root_agent.name == "drafting_agent"

    def test_has_two_sub_agents(self):
        assert len(root_agent.sub_agents) == 2

    def test_first_sub_agent_is_drafter(self):
        drafter = root_agent.sub_agents[0]
        assert isinstance(drafter, LlmAgent)
        assert drafter.name == "drafter"

    def test_second_sub_agent_is_reviewer(self):
        reviewer = root_agent.sub_agents[1]
        assert isinstance(reviewer, LlmAgent)
        assert reviewer.name == "reviewer"

    def test_drafter_has_mcp_tools(self):
        drafter = root_agent.sub_agents[0]
        tool_names = [t.name for t in drafter.tools]
        assert "mcp_fetch_document" in tool_names
        assert "mcp_list_files" in tool_names

    def test_drafter_model(self):
        drafter = root_agent.sub_agents[0]
        assert drafter.model == "gemini-3.8-flash"

    def test_reviewer_model(self):
        reviewer = root_agent.sub_agents[1]
        assert reviewer.model == "gemini-3.8-flash"

    def test_drafter_has_instruction(self):
        drafter = root_agent.sub_agents[0]
        assert drafter.instruction is not None
        assert "SharePoint" in drafter.instruction

    def test_reviewer_has_instruction(self):
        reviewer = root_agent.sub_agents[1]
        assert reviewer.instruction is not None
        assert "review" in reviewer.instruction.lower()

    def test_sequential_order_is_draft_then_review(self):
        """Verify the workflow runs drafting before review."""
        assert root_agent.sub_agents[0].name == "drafter"
        assert root_agent.sub_agents[1].name == "reviewer"
