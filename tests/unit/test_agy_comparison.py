"""Unit tests for the ADK vs. Antigravity (AGY) SDK comparison suite.

Static analyzer and routing metric tests run on every CI runner without
credentials or the optional ``agy`` dependency group. Tests that construct
real ``google-antigravity`` configs use ``pytest.importorskip`` so the
default ADK-only CI job stays green while ``uv sync --group agy`` runs the
full suite.
"""

from __future__ import annotations

import asyncio

import pytest

from scripts.compare_adk_vs_agy import (
    GRAPH_ROUTING_CASES,
    compute_macro_f1,
    render_markdown_table,
    run_static_comparison,
)
from src.agy_comparison.config import build_auth_kwargs
from src.agy_comparison.graph import RouteDecision


class TestStaticComparisonHarness:
    def test_static_comparison_covers_core_4_patterns(self):
        rows = run_static_comparison()
        patterns = [r["pattern"] for r in rows]
        assert patterns == ["foundational", "verification", "conversational", "graph"]
        for row in rows:
            assert row["adk"]["sloc"] > 0
            assert row["agy"]["sloc"] > 0
            assert row["agy"]["has_tool_policy"] is True
            assert row["agy"]["has_budget_cap"] is True

    def test_markdown_table_renders_all_patterns(self):
        rows = run_static_comparison()
        md = render_markdown_table(rows)
        for name in ("foundational", "verification", "conversational", "graph"):
            assert f"`{name}`" in md

    def test_compute_macro_f1_perfect_and_imperfect(self):
        labels = ["COMPLIANCE", "OPERATIONS", "GENERAL"]
        perfect = compute_macro_f1(labels, labels, labels)
        assert perfect == {"accuracy": 1.0, "macro_f1": 1.0}

        partial = compute_macro_f1(
            ["COMPLIANCE", "OPERATIONS", "GENERAL"],
            ["COMPLIANCE", "GENERAL", "GENERAL"],
            labels,
        )
        assert partial["accuracy"] == pytest.approx(2 / 3, rel=1e-3)
        assert 0.5 < partial["macro_f1"] < 0.7

    def test_graph_routing_dataset_is_balanced(self):
        counts = {"COMPLIANCE": 0, "OPERATIONS": 0, "GENERAL": 0}
        for case in GRAPH_ROUTING_CASES:
            counts[case["expected_category"]] += 1
        assert counts == {"COMPLIANCE": 4, "OPERATIONS": 4, "GENERAL": 4}

    def test_route_decision_schema_enforces_valid_categories(self):
        assert RouteDecision(category="COMPLIANCE").category == "COMPLIANCE"
        with pytest.raises(ValueError):
            RouteDecision(category="INVALID")  # type: ignore[arg-type]

    def test_build_auth_kwargs_vertex_and_api_key(self, monkeypatch):
        monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)

        assert build_auth_kwargs(project="my-proj", location="global") == {
            "vertex": True,
            "project": "my-proj",
            "location": "global",
        }
        assert build_auth_kwargs(use_vertex=False, api_key="test-key") == {
            "api_key": "test-key"
        }


class TestAgySdkConfigs:
    """Validates real google-antigravity LocalAgentConfig construction."""

    def test_foundational_config_enforces_deny_all_and_budget(self):
        pytest.importorskip("google.antigravity")
        from src.agy_comparison.foundational import build_foundational_config

        cfg = build_foundational_config(project="test-proj")
        assert cfg.model == "gemini-3.8-flash"
        assert cfg.vertex is True
        assert cfg.budget_config.max_model_calls == 5
        assert cfg.budget_config.max_tool_calls == 5
        assert len(cfg.policies) == 2

    def test_verification_stop_hook_continues_then_allows_stop(self):
        pytest.importorskip("google.antigravity")
        from google.antigravity import types

        from src.agy_comparison.verification import (
            build_verification_config,
            make_validation_stop_hook,
        )

        cfg = build_verification_config(project="test-proj", max_iterations=4)
        assert len(cfg.hooks) == 1
        assert cfg.budget_config.max_model_calls == 6

        hook = make_validation_stop_hook(max_iterations=3)
        # Missing sentinel on first stop -> CONTINUE
        res_continue = asyncio.run(
            hook(
                types.StopArgs(response_text="Checking rules...", continuation_count=0)
            )
        )
        assert res_continue.decision == types.StopDecision.CONTINUE
        assert res_continue.reason

        # Sentinel present -> ALLOW_STOP
        res_pass = asyncio.run(
            hook(
                types.StopArgs(response_text="VALIDATION_PASSED", continuation_count=0)
            )
        )
        assert res_pass.decision == types.StopDecision.ALLOW_STOP

        # Max iterations reached -> ALLOW_STOP
        res_cap = asyncio.run(
            hook(types.StopArgs(response_text="Still checking", continuation_count=2))
        )
        assert res_cap.decision == types.StopDecision.ALLOW_STOP

    def test_conversational_config_wires_subagents_and_depth_limit(self, tmp_path):
        pytest.importorskip("google.antigravity")
        from src.agy_comparison.conversational import build_conversational_config

        cfg = build_conversational_config(project="test-proj", save_dir=str(tmp_path))
        sub_names = [s.name for s in cfg.subagents]
        assert sub_names == ["data_lookup_agent", "task_executor_agent"]
        assert cfg.capabilities.enable_subagents is True
        assert cfg.capabilities.max_subagent_depth == 1
        assert cfg.capabilities.allowed_subagents == [
            "data_lookup_agent",
            "task_executor_agent",
        ]
        assert cfg.save_dir == str(tmp_path)

    def test_graph_configs_enforce_structured_output_and_no_tools(self):
        pytest.importorskip("google.antigravity")
        from src.agy_comparison.graph import (
            build_classifier_config,
            build_specialist_config,
        )

        cls_cfg = build_classifier_config(project="test-proj")
        assert '"RouteDecision"' in cls_cfg.response_schema
        assert '"COMPLIANCE"' in cls_cfg.response_schema
        assert cls_cfg.budget_config.max_model_calls == 2
        # Must allow internal "finish" tool alongside deny_all for response_schema
        assert len(cls_cfg.policies) == 2

        spec_cfg = build_specialist_config("COMPLIANCE", project="test-proj")
        assert "regulated financial" in spec_cfg.system_instructions
        assert spec_cfg.budget_config.max_model_calls == 2
        assert len(spec_cfg.policies) == 1


class TestPart2BenchmarkBuilders:
    """Validates Part 2 loop-exit, multi-turn caching, and tool-ablation builders."""

    def test_adk_exit_loop_and_ablation_builders(self):
        from src.agy_comparison.part2 import (
            FIVE_TURN_PROMPTS,
            build_adk_ablation_agent,
            build_adk_multiturn_agent,
            build_adk_verification_callback_agent,
            build_adk_verification_exit_loop_agent,
            lookup_policy_control,
        )

        assert len(FIVE_TURN_PROMPTS) == 5

        verif = build_adk_verification_exit_loop_agent(max_iterations=6)
        assert verif.max_iterations == 6
        assert len(verif.sub_agents) == 1
        assert len(verif.sub_agents[0].tools) == 3

        verif_cb = build_adk_verification_callback_agent(max_iterations=6)
        assert verif_cb.max_iterations == 6
        assert verif_cb.sub_agents[0].after_agent_callback is not None

        mt = build_adk_multiturn_agent()
        assert len(mt.tools) == 1

        for n in (0, 1, 4):
            ab = build_adk_ablation_agent(n)
            assert len(ab.tools) == n

        with pytest.raises(ValueError):
            build_adk_ablation_agent(2)

        ctrl = asyncio.run(lookup_policy_control("CPS234-IAM-01"))
        assert ctrl["control_id"] == "CPS234-IAM-01"
        assert "SPIFFE" in ctrl["requirement"]

    def test_agy_part2_configs_enforce_policies(self):
        pytest.importorskip("google.antigravity")
        from src.agy_comparison.part2 import (
            build_agy_ablation_config,
            build_agy_multiturn_config,
        )

        mt_cfg = build_agy_multiturn_config(project="test-proj")
        assert len(mt_cfg.policies) == 2
        assert mt_cfg.budget_config.max_model_calls == 20

        for n in (0, 1, 4):
            ab_cfg = build_agy_ablation_config(n, project="test-proj")
            assert len(ab_cfg.tools) == n
            assert len(ab_cfg.policies) == n + 1
