"""Evaluation test: Verification archetype structure.

Validates that the verification archetype has a loop workflow with
validation tools and exit condition. No live GCP calls.
"""

from google.adk.agents import LlmAgent, LoopAgent

from src.archetypes.verification.agent import root_agent


class TestVerificationArchetypeStructure:
    """Verify the verification archetype agent structure."""

    def test_root_agent_exists(self):
        assert root_agent is not None

    def test_root_agent_is_loop_agent(self):
        assert isinstance(root_agent, LoopAgent)

    def test_root_agent_name(self):
        assert root_agent.name == "verification_agent"

    def test_max_iterations_is_10(self):
        assert root_agent.max_iterations == 10

    def test_has_validation_sub_agent(self):
        assert len(root_agent.sub_agents) >= 1
        names = [a.name for a in root_agent.sub_agents]
        assert "validator" in names

    def test_validator_is_llm_agent(self):
        validator = root_agent.sub_agents[0]
        assert isinstance(validator, LlmAgent)

    def test_validator_model(self):
        validator = root_agent.sub_agents[0]
        assert validator.model == "gemini-3.8-flash"

    def test_validator_has_completeness_tool(self):
        validator = root_agent.sub_agents[0]
        tool_names = [t.name for t in validator.tools]
        assert "check_field_completeness" in tool_names

    def test_validator_has_format_tool(self):
        validator = root_agent.sub_agents[0]
        tool_names = [t.name for t in validator.tools]
        assert "check_format_rules" in tool_names

    def test_validator_instruction_references_validation_passed(self):
        """Verify the exit condition keyword is in the prompt."""
        validator = root_agent.sub_agents[0]
        assert "VALIDATION_PASSED" in validator.instruction

    def test_validator_instruction_references_all_rules(self):
        validator = root_agent.sub_agents[0]
        for rule in ["COMPLETENESS", "CONSISTENCY", "FORMAT", "COMPLIANCE", "ACCURACY"]:
            assert rule in validator.instruction
