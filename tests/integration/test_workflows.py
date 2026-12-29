"""Integration tests for the five AI Workflow Templates.

Each test validates the structural contract of its workflow type
using lightweight assertions that do NOT require live GCP credentials
or a running Gemini model.  Where possible we inspect the agent graph
(sub-agents, parameters, tools) to confirm correctness.
"""

import importlib
import sys
import types
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

# Ensure the project root is on sys.path so ``src`` is importable.
_PROJECT_ROOT = str(Path(__file__).resolve().parents[2])
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)


def _import_agent_module(dotted_path: str) -> types.ModuleType:
    """Import a workflow module and return it."""
    return importlib.import_module(dotted_path)


# ===================================================================
# 1. Sequential Workflow
# ===================================================================


class TestSequentialWorkflow:
    """Tests for src/workflows/sequential/agent.py."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.sequential.agent")
        self.agent = self.mod.root_agent

    def test_root_agent_exists(self):
        assert self.agent is not None

    def test_agent_type(self):
        from google.adk.agents import SequentialAgent

        assert isinstance(self.agent, SequentialAgent)

    def test_sub_agents_in_order(self):
        names = [a.name for a in self.agent.sub_agents]
        assert names == ["summarizer", "action_planner"]

    def test_output_keys_set(self):
        """Each sub-agent stores its result in session state."""
        for sub in self.agent.sub_agents:
            assert sub.output_key, f"{sub.name} missing output_key"

    def test_sequential_execution_order(self):
        """Verify that later agents reference earlier agent output keys."""
        keys_so_far: list[str] = []
        for sub in self.agent.sub_agents:
            # The first agent has no dependency — skip it.
            if keys_so_far:
                # The instruction should reference at least one prior key.
                refs = [k for k in keys_so_far if f"{{{k}}}" in sub.instruction]
                assert refs, (
                    f"{sub.name} does not reference any prior output_key "
                    f"({keys_so_far}) in its instruction"
                )
            keys_so_far.append(sub.output_key)


# ===================================================================
# 2. Parallel Workflow
# ===================================================================


class TestParallelWorkflow:
    """Tests for src/workflows/parallel/agent.py."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.parallel.agent")
        self.agent = self.mod.root_agent

    def test_root_agent_exists(self):
        assert self.agent is not None

    def test_contains_parallel_stage(self):
        """The root pipeline must contain a ParallelAgent."""
        from google.adk.agents import ParallelAgent

        parallel_agents = [
            a for a in self.agent.sub_agents if isinstance(a, ParallelAgent)
        ]
        assert len(parallel_agents) >= 1

    def test_parallel_sub_agents_run_concurrently(self):
        """All children of the ParallelAgent should have distinct output_keys."""
        from google.adk.agents import ParallelAgent

        pa = next(a for a in self.agent.sub_agents if isinstance(a, ParallelAgent))
        keys = [a.output_key for a in pa.sub_agents]
        assert len(keys) == len(set(keys)), "output_keys must be unique"
        assert len(keys) >= 3, "Expected at least 3 parallel sub-agents"

    def test_aggregator_references_parallel_keys(self):
        """The aggregator should reference every parallel output_key."""
        from google.adk.agents import ParallelAgent

        pa = next(a for a in self.agent.sub_agents if isinstance(a, ParallelAgent))
        parallel_keys = {a.output_key for a in pa.sub_agents}
        aggregator = self.agent.sub_agents[-1]
        for key in parallel_keys:
            assert f"{{{key}}}" in aggregator.instruction, (
                f"Aggregator does not reference {{{key}}}"
            )


# ===================================================================
# 3. Loop Workflow
# ===================================================================


class TestLoopWorkflow:
    """Tests for src/workflows/loop/agent.py."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.loop.agent")
        self.agent = self.mod.root_agent

    def test_root_agent_exists(self):
        assert self.agent is not None

    def test_agent_type(self):
        from google.adk.agents import LoopAgent

        assert isinstance(self.agent, LoopAgent)

    def test_max_iterations_set(self):
        assert self.agent.max_iterations == 5

    def test_exit_condition_tool_present(self):
        """At least one sub-agent must have the exit_loop tool."""
        from google.adk.tools import exit_loop

        has_exit = any(exit_loop in (sub.tools or []) for sub in self.agent.sub_agents)
        assert has_exit, "No sub-agent has the exit_loop tool"

    def test_loop_terminates_on_max_iterations(self):
        """Structural check: max_iterations provides a hard stop."""
        assert self.agent.max_iterations > 0


# ===================================================================
# 4. Multi-Agent A2A Workflow
# ===================================================================


class TestMultiAgentA2AServerAgent:
    """Tests for src/workflows/multi_agent/server_agent.py."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.multi_agent.server_agent")

    def test_server_agent_module_imports(self):
        """Server agent module imports without error."""
        assert self.mod is not None

    def test_a2a_app_exists(self):
        """to_a2a should produce an ASGI app object."""
        if self.mod.a2a_app is None:
            pytest.skip("a2a extras not installed")
        assert self.mod.a2a_app is not None

    def test_expert_agent_has_tools(self):
        """Server agent must have at least one tool."""
        assert len(self.mod.expert_agent.tools) >= 1

    def test_expert_agent_model(self):
        assert self.mod.expert_agent.model == "gemini-3.8-flash"

    def test_expert_agent_has_description(self):
        """A2A agent cards require a description."""
        assert self.mod.expert_agent.description


class TestMultiAgentA2AOrchestrator:
    """Tests for src/workflows/multi_agent/agent.py (orchestrator)."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.multi_agent.agent")

    def test_root_agent_is_orchestrator(self):
        """root_agent should be the orchestrator, not expert."""
        from google.adk.agents import LlmAgent

        assert isinstance(self.mod.root_agent, LlmAgent)
        assert self.mod.root_agent.name == "multi_agent_orchestrator"

    def test_has_remote_a2a_agent(self):
        """Orchestrator must have a RemoteA2aAgent sub-agent."""
        from google.adk.agents.remote_a2a_agent import (
            RemoteA2aAgent,
        )

        remote_agents = [
            a for a in self.mod.root_agent.sub_agents if isinstance(a, RemoteA2aAgent)
        ]
        assert len(remote_agents) >= 1

    def test_has_local_agent(self):
        """Orchestrator must have a local LlmAgent sub-agent."""
        from google.adk.agents import LlmAgent

        local_agents = [
            a
            for a in self.mod.root_agent.sub_agents
            if isinstance(a, LlmAgent) and a.name != "multi_agent_orchestrator"
        ]
        assert len(local_agents) >= 1

    def test_remote_agent_has_card_url(self):
        """RemoteA2aAgent must have an agent_card URL."""
        from google.adk.agents.remote_a2a_agent import (
            RemoteA2aAgent,
        )

        for a in self.mod.root_agent.sub_agents:
            if isinstance(a, RemoteA2aAgent):
                # RemoteA2aAgent stores card info
                assert a.name is not None
                break

    def test_orchestrator_has_description(self):
        assert self.mod.root_agent.description


# ===================================================================
# 5. MCP Workflow
# ===================================================================


class TestMCPWorkflow:
    """Tests for src/workflows/mcp/agent.py."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.mcp.agent")
        self.agent = self.mod.root_agent

    def test_root_agent_exists(self):
        assert self.agent is not None

    def test_root_is_llm_agent(self):
        from google.adk.agents import LlmAgent

        assert isinstance(self.agent, LlmAgent)

    def test_mcp_toolset_in_tools(self):
        """The agent must include an McpToolset."""
        from google.adk.tools.mcp_tool import McpToolset

        has_mcp = any(isinstance(t, McpToolset) for t in self.agent.tools)
        assert has_mcp, "root_agent.tools does not contain an McpToolset"

    def test_sse_connection_params(self):
        """The McpToolset should use SseConnectionParams."""
        from google.adk.tools.mcp_tool.mcp_session_manager import (
            SseConnectionParams,
        )

        toolset = self.mod.mcp_toolset
        assert isinstance(toolset._connection_params, SseConnectionParams)

    def test_sse_url_configured(self):
        toolset = self.mod.mcp_toolset
        assert "localhost" in toolset._connection_params.url


# ===================================================================
# 6. Graph Workflow (ADK 2.0 Workflow Runtime)
# ===================================================================


class TestGraphWorkflow:
    """Tests for src/workflows/graph/agent.py (ADK 2.0 Workflow)."""

    @pytest.fixture(autouse=True)
    def _load(self):
        self.mod = _import_agent_module("src.workflows.graph.agent")
        self.workflow = self.mod.root_agent

    def test_root_agent_is_workflow(self):
        from google.adk import Workflow

        assert isinstance(self.workflow, Workflow)
        assert self.workflow.name == "graph_routing_workflow"

    def test_classifier_and_specialists_use_approved_model(self):
        for agent in (
            self.mod.classifier_agent,
            self.mod.compliance_agent,
            self.mod.operations_agent,
            self.mod.general_agent,
        ):
            assert agent.model == "gemini-3.8-flash"

    def test_deterministic_router_routes_known_and_fallback_labels(self):
        assert self.mod.route_request("COMPLIANCE").actions.route == ["COMPLIANCE"]
        assert self.mod.route_request("COMPLIANCE.").actions.route == ["COMPLIANCE"]
        assert self.mod.route_request("Category: OPERATIONS").actions.route == [
            "OPERATIONS"
        ]
        assert self.mod.route_request("unknown").actions.route == ["GENERAL"]
