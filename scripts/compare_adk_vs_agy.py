#!/usr/bin/env python3
"""Static and live benchmark comparing AIPatterns ADK agents vs. AGY SDK replicas.

Modes:
  1. Static analysis (default, zero credentials):
     Computes AST SLOC, decision complexity, SDK import counts, and guardrail
     capability matrices across the Core 4 patterns (foundational, verification,
     conversational, graph).
  2. Live benchmark (--live, optional --deepeval):
     Executes identical prompts through both Google ADK (InMemoryRunner) and
     Google Antigravity SDK (Agent) on gemini-3.8-flash, measuring cold-start
     latency, p50 turn latency, prompt/output/thinking tokens, repo eval pass
     rates, graph routing accuracy + macro-F1, and DeepEval agentic metrics
     (ToolCorrectness, TaskCompletion, StepEfficiency, AnswerRelevancy).

Usage:
    # Static analysis only (credential-free):
    uv run python scripts/compare_adk_vs_agy.py --json-out /tmp/static.json

    # Full live + DeepEval benchmark (Vertex AI ADC):
    uv run --group agy python scripts/compare_adk_vs_agy.py \
        --live --deepeval --project-id "$GCP_PROJECT_ID" \
        --json-out /tmp/live_benchmark.json
"""

from __future__ import annotations

import argparse
import ast
import asyncio
import json
import os
import statistics
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from src.evaluation.criteria import evaluate_response
from src.evaluation.runner import load_test_cases

REPO_ROOT = Path(__file__).parents[1]

CORE_PATTERNS: list[dict[str, str]] = [
    {
        "pattern": "foundational",
        "adk_path": "src/archetypes/foundational/agent.py",
        "agy_path": "src/agy_comparison/foundational.py",
        "test_cases": "src/evaluation/test_cases/foundational.yaml",
    },
    {
        "pattern": "verification",
        "adk_path": "src/archetypes/verification/agent.py",
        "agy_path": "src/agy_comparison/verification.py",
        "test_cases": "src/evaluation/test_cases/verification.yaml",
    },
    {
        "pattern": "conversational",
        "adk_path": "src/archetypes/conversational/agent.py",
        "agy_path": "src/agy_comparison/conversational.py",
        "test_cases": "src/evaluation/test_cases/conversational.yaml",
    },
    {
        "pattern": "graph",
        "adk_path": "src/workflows/graph/agent.py",
        "agy_path": "src/agy_comparison/graph.py",
        "test_cases": "",
    },
]

# 12 labeled routing queries for deterministic accuracy and macro-F1 on graph.
GRAPH_ROUTING_CASES: list[dict[str, str]] = [
    {
        "test_id": "graph_compliance_1",
        "prompt": "What APRA CPS 234 controls apply to third-party AI model access?",
        "expected_category": "COMPLIANCE",
    },
    {
        "test_id": "graph_compliance_2",
        "prompt": (
            "Do we need an audit trail and data governance sign-off before "
            "enabling PII redaction?"
        ),
        "expected_category": "COMPLIANCE",
    },
    {
        "test_id": "graph_compliance_3",
        "prompt": (
            "Explain our regulatory obligations for logging automated "
            "customer decisions."
        ),
        "expected_category": "COMPLIANCE",
    },
    {
        "test_id": "graph_compliance_4",
        "prompt": (
            "What policy controls govern prompt injection filtering under "
            "financial risk standards?"
        ),
        "expected_category": "COMPLIANCE",
    },
    {
        "test_id": "graph_operations_1",
        "prompt": (
            "How do I roll back a failing Cloud Run revision and inspect OTel traces?"
        ),
        "expected_category": "OPERATIONS",
    },
    {
        "test_id": "graph_operations_2",
        "prompt": (
            "Give me the incident runbook steps for high p99 latency on Agent Runtime."
        ),
        "expected_category": "OPERATIONS",
    },
    {
        "test_id": "graph_operations_3",
        "prompt": (
            "How should we configure Terraform deployment pipelines and "
            "Cloud Monitoring alerts?"
        ),
        "expected_category": "OPERATIONS",
    },
    {
        "test_id": "graph_operations_4",
        "prompt": "Steps to diagnose a 429 quota exhaustion error in production logs.",
        "expected_category": "OPERATIONS",
    },
    {
        "test_id": "graph_general_1",
        "prompt": (
            "Summarize the difference between synchronous and asynchronous "
            "APIs in two sentences."
        ),
        "expected_category": "GENERAL",
    },
    {
        "test_id": "graph_general_2",
        "prompt": "Draft a short welcome message for a new engineering team member.",
        "expected_category": "GENERAL",
    },
    {
        "test_id": "graph_general_3",
        "prompt": "What are three tips for writing clearer technical design documents?",
        "expected_category": "GENERAL",
    },
    {
        "test_id": "graph_general_4",
        "prompt": "Explain what JSON Schema is used for in plain language.",
        "expected_category": "GENERAL",
    },
]

# Expected tools per test case for DeepEval ToolCorrectnessMetric.
EXPECTED_TOOLS: dict[str, list[str]] = {
    "foundational_basic_query": ["api_get"],
    "foundational_api_interaction": ["api_get"],
    "verification_complete_document": ["check_field_completeness"],
    "verification_missing_fields": ["check_field_completeness"],
    "verification_format_error": ["check_field_completeness", "check_format_rules"],
    "verification_iterative_fix": ["check_field_completeness"],
    "conversational_data_lookup": ["mcp_query_data"],
    "conversational_task_execution": ["mcp_execute_action"],
    "conversational_multi_step": ["mcp_query_data", "mcp_execute_action"],
}


@dataclass
class StaticFileMetrics:
    path: str
    total_lines: int
    sloc: int
    decision_points: int
    sdk_imports: list[str]
    has_tool_policy: bool
    has_budget_cap: bool
    has_stop_hook: bool


@dataclass
class CaseBenchmarkResult:
    pattern: str
    sdk: str
    test_id: str
    prompt: str
    response_text: str
    eval_passed: bool
    eval_details: str
    cold_start_ms: float
    turn_latency_ms: float
    prompt_tokens: int
    output_tokens: int
    thoughts_tokens: int
    total_tokens: int
    tools_called: list[str] = field(default_factory=list)
    expected_tools: list[str] = field(default_factory=list)
    stop_reason: str = "UNSPECIFIED"
    expected_route: str | None = None
    actual_route: str | None = None
    deepeval_scores: dict[str, float | None] = field(default_factory=dict)
    error: str | None = None


def analyze_python_file(path: Path) -> StaticFileMetrics:
    """Compute AST-based SLOC, decision points, and SDK capability flags."""
    source = path.read_text(encoding="utf-8")
    lines = source.splitlines()

    # Strip blank lines and full-line comments for SLOC.
    tree = ast.parse(source)
    docstring_lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(
            node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
        ):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                doc_node = node.body[0]
                for ln in range(
                    doc_node.lineno, (doc_node.end_lineno or doc_node.lineno) + 1
                ):
                    docstring_lines.add(ln)

    sloc = 0
    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or idx in docstring_lines:
            continue
        sloc += 1

    decision_nodes = (
        ast.If,
        ast.For,
        ast.AsyncFor,
        ast.While,
        ast.Try,
        ast.ExceptHandler,
        ast.IfExp,
        ast.Match,
        ast.match_case,
        ast.comprehension,
    )
    decision_points = sum(1 for n in ast.walk(tree) if isinstance(n, decision_nodes))

    sdk_imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module.startswith(("google.adk", "google.antigravity")):
                for alias in node.names:
                    sdk_imports.add(f"{node.module}.{alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith(("google.adk", "google.antigravity")):
                    sdk_imports.add(alias.name)

    return StaticFileMetrics(
        path=str(path.relative_to(REPO_ROOT))
        if path.is_relative_to(REPO_ROOT)
        else str(path),
        total_lines=len(lines),
        sloc=sloc,
        decision_points=decision_points,
        sdk_imports=sorted(sdk_imports),
        has_tool_policy="policy." in source,
        has_budget_cap="BudgetConfig" in source,
        has_stop_hook="hooks.stop" in source,
    )


def compute_macro_f1(
    expected: list[str], actual: list[str], labels: list[str]
) -> dict[str, float]:
    """Compute exact routing accuracy and macro-averaged F1 across classes."""
    if not expected:
        return {"accuracy": 0.0, "macro_f1": 0.0}
    correct = sum(1 for e, a in zip(expected, actual, strict=False) if e == a)
    accuracy = correct / len(expected)
    f1s: list[float] = []
    for label in labels:
        tp = sum(
            1
            for e, a in zip(expected, actual, strict=False)
            if e == label and a == label
        )
        fp = sum(
            1
            for e, a in zip(expected, actual, strict=False)
            if e != label and a == label
        )
        fn = sum(
            1
            for e, a in zip(expected, actual, strict=False)
            if e == label and a != label
        )
        denom = 2 * tp + fp + fn
        f1s.append((2 * tp / denom) if denom else 0.0)
    return {
        "accuracy": round(accuracy, 4),
        "macro_f1": round(sum(f1s) / len(f1s), 4),
    }


def run_static_comparison(repo_root: Path = REPO_ROOT) -> list[dict[str, Any]]:
    """Run static AST metrics comparison across all Core 4 patterns."""
    rows: list[dict[str, Any]] = []
    for item in CORE_PATTERNS:
        adk_m = analyze_python_file(repo_root / item["adk_path"])
        agy_m = analyze_python_file(repo_root / item["agy_path"])
        rows.append(
            {
                "pattern": item["pattern"],
                "adk": asdict(adk_m),
                "agy": asdict(agy_m),
                "sloc_delta": agy_m.sloc - adk_m.sloc,
            }
        )
    return rows


async def _run_adk_case(
    pattern: str,
    prompt: str,
    project_id: str,
    location: str,
) -> dict[str, Any]:
    """Run a single prompt locally against an existing ADK agent via InMemoryRunner."""
    from google.adk.runners import InMemoryRunner
    from google.genai import types as genai_types

    os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "1"
    os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
    os.environ["GOOGLE_CLOUD_LOCATION"] = location

    if pattern == "foundational":
        from src.archetypes.foundational.agent import root_agent
    elif pattern == "verification":
        from src.archetypes.verification.agent import root_agent
    elif pattern == "conversational":
        from src.archetypes.conversational.agent import root_agent
    elif pattern == "graph":
        from src.workflows.graph.agent import root_agent
    else:
        raise ValueError(f"Unknown pattern: {pattern}")

    t0 = time.perf_counter()
    runner = InMemoryRunner(agent=root_agent, app_name=f"bench_{pattern}")
    session = await runner.session_service.create_session(
        app_name=f"bench_{pattern}", user_id="bench-user"
    )
    cold_start_ms = (time.perf_counter() - t0) * 1000.0

    user_msg = genai_types.Content(
        role="user", parts=[genai_types.Part.from_text(text=prompt)]
    )

    t_turn = time.perf_counter()
    text_parts: list[str] = []
    tools_called: list[str] = []
    prompt_tokens = 0
    output_tokens = 0
    thoughts_tokens = 0
    total_tokens = 0
    route_label: str | None = None

    async for event in runner.run_async(
        user_id="bench-user",
        session_id=session.id,
        new_message=user_msg,
    ):
        usage = getattr(event, "usage_metadata", None)
        if usage is not None:
            prompt_tokens += int(getattr(usage, "prompt_token_count", 0) or 0)
            output_tokens += int(getattr(usage, "candidates_token_count", 0) or 0)
            thoughts_tokens += int(getattr(usage, "thoughts_token_count", 0) or 0)
            total_tokens += int(getattr(usage, "total_token_count", 0) or 0)

        actions = getattr(event, "actions", None)
        if actions is not None and getattr(actions, "route", None):
            routes = actions.route
            if isinstance(routes, list) and routes:
                route_label = str(routes[0])

        content = getattr(event, "content", None)
        if content is not None and getattr(content, "parts", None):
            for part in content.parts:
                fc = getattr(part, "function_call", None)
                if fc is not None and getattr(fc, "name", None):
                    tools_called.append(str(fc.name))
                txt = getattr(part, "text", None)
                if isinstance(txt, str) and txt.strip():
                    # For graph workflow, ignore the intermediate classifier label
                    if (
                        pattern == "graph"
                        and getattr(event, "author", "") == "request_classifier"
                    ):
                        continue
                    text_parts.append(txt)

        # ADK 2.0 Workflow deterministic node output
        output = getattr(event, "output", None)
        if isinstance(output, str) and output.strip() and not text_parts:
            text_parts.append(output)

    turn_latency_ms = (time.perf_counter() - t_turn) * 1000.0
    final_text = "\n".join(text_parts).strip()
    return {
        "response_text": final_text,
        "cold_start_ms": cold_start_ms,
        "turn_latency_ms": turn_latency_ms,
        "prompt_tokens": prompt_tokens,
        "output_tokens": output_tokens,
        "thoughts_tokens": thoughts_tokens,
        "total_tokens": total_tokens,
        "tools_called": tools_called,
        "stop_reason": "UNSPECIFIED",
        "route_label": route_label,
    }


async def _run_agy_case(
    pattern: str,
    prompt: str,
    project_id: str,
    location: str,
) -> dict[str, Any]:
    """Run a single prompt against an AGY SDK replica and capture telemetry."""
    from google.antigravity.hooks import hooks

    from src.agy_comparison.config import run_agy_turn

    observed_tools: list[str] = []

    @hooks.post_tool_call
    async def record_tool(data: Any) -> None:
        name = (
            getattr(data, "tool_name", None)
            or getattr(data, "name", None)
            or (data.get("name") if isinstance(data, dict) else None)
        )
        if name:
            observed_tools.append(str(name))

    if pattern == "graph":
        from src.agy_comparison.graph import run_graph_workflow

        m = await run_graph_workflow(
            prompt, use_vertex=True, project=project_id, location=location
        )
    else:
        if pattern == "foundational":
            from src.agy_comparison.foundational import build_foundational_config

            cfg = build_foundational_config(
                use_vertex=True,
                project=project_id,
                location=location,
                extra_hooks=[record_tool],
            )
        elif pattern == "verification":
            from src.agy_comparison.verification import build_verification_config

            cfg = build_verification_config(
                use_vertex=True,
                project=project_id,
                location=location,
                extra_hooks=[record_tool],
            )
        elif pattern == "conversational":
            from src.agy_comparison.conversational import build_conversational_config

            cfg = build_conversational_config(
                use_vertex=True,
                project=project_id,
                location=location,
                extra_hooks=[record_tool],
            )
        else:
            raise ValueError(f"Unknown pattern: {pattern}")

        m = await run_agy_turn(cfg, prompt)

    stream_tools = [
        t["name"] for t in m.tool_calls if isinstance(t, dict) and t.get("name")
    ]
    tools_called = observed_tools or stream_tools
    return {
        "response_text": m.response_text,
        "cold_start_ms": m.cold_start_ms,
        "turn_latency_ms": m.turn_latency_ms,
        "prompt_tokens": m.prompt_tokens,
        "output_tokens": m.output_tokens,
        "thoughts_tokens": m.thoughts_tokens,
        "total_tokens": m.total_tokens,
        "tools_called": tools_called,
        "stop_reason": m.stop_reason,
        "route_label": m.route_label,
    }


def _score_with_deepeval(
    results: list[CaseBenchmarkResult],
    project_id: str,
    location: str,
) -> None:
    """Attach DeepEval scores (Tool, Task, StepEfficiency, AnswerRelevancy)."""
    from deepeval.metrics import (
        AnswerRelevancyMetric,
        StepEfficiencyMetric,
        TaskCompletionMetric,
        ToolCorrectnessMetric,
    )
    from deepeval.models import GeminiModel
    from deepeval.test_case import LLMTestCase, ToolCall

    judge = GeminiModel(
        model="gemini-3.8-flash",
        project=project_id,
        location=location,
        use_vertexai=True,
    )

    for res in results:
        if res.error or not res.response_text:
            continue
        tools_called_objs = [ToolCall(name=t) for t in res.tools_called]
        expected_tool_objs = [ToolCall(name=t) for t in res.expected_tools]
        tc = LLMTestCase(
            input=res.prompt,
            actual_output=res.response_text,
            tools_called=tools_called_objs,
            expected_tools=expected_tool_objs or None,
        )
        # Structured execution trace for StepEfficiency / TaskCompletion metrics.
        tc._trace_dict = {
            "name": f"{res.sdk}_{res.pattern}_{res.test_id}",
            "input": res.prompt,
            "output": res.response_text,
            "tools_called": res.tools_called,
            "latency_ms": round(res.turn_latency_ms, 1),
            "tokens": {
                "prompt": res.prompt_tokens,
                "output": res.output_tokens,
                "thoughts": res.thoughts_tokens,
                "total": res.total_tokens,
            },
        }

        if expected_tool_objs:
            try:
                m_tool = ToolCorrectnessMetric(
                    model=judge, threshold=0.5, async_mode=False
                )
                m_tool.measure(tc, _show_indicator=False)
                res.deepeval_scores["tool_correctness"] = round(
                    float(m_tool.score or 0.0), 3
                )
            except Exception as exc:
                res.deepeval_scores["tool_correctness_error"] = str(exc)  # type: ignore[assignment]

        # Run Gemini-judged metrics on the core archetype prompts (graph uses
        # deterministic routing accuracy + macro-F1 over 12 labeled queries).
        if res.pattern != "graph":
            for key, metric in [
                (
                    "task_completion",
                    TaskCompletionMetric(model=judge, threshold=0.5, async_mode=False),
                ),
                (
                    "step_efficiency",
                    StepEfficiencyMetric(model=judge, threshold=0.5, async_mode=False),
                ),
                (
                    "answer_relevancy",
                    AnswerRelevancyMetric(model=judge, threshold=0.5, async_mode=False),
                ),
            ]:
                try:
                    metric.measure(tc, _show_indicator=False)
                    res.deepeval_scores[key] = round(float(metric.score or 0.0), 3)
                except Exception as exc:
                    res.deepeval_scores[f"{key}_error"] = str(exc)  # type: ignore[assignment]


async def run_live_benchmark(
    project_id: str,
    location: str = "global",
    run_deepeval: bool = False,
    patterns: list[str] | None = None,
) -> dict[str, Any]:
    """Run live ADK vs. AGY benchmark across selected Core 4 patterns."""
    selected = set(patterns or [p["pattern"] for p in CORE_PATTERNS])
    all_results: list[CaseBenchmarkResult] = []

    for item in CORE_PATTERNS:
        pattern = item["pattern"]
        if pattern not in selected:
            continue

        cases: list[dict[str, Any]] = []
        if pattern == "graph":
            for gc in GRAPH_ROUTING_CASES:
                cases.append(
                    {
                        "test_id": gc["test_id"],
                        "input_prompt": gc["prompt"],
                        "expected_criteria": {"min_length": 20},
                        "expected_category": gc["expected_category"],
                    }
                )
        else:
            cases = load_test_cases(REPO_ROOT / item["test_cases"])

        for sdk in ("adk", "agy"):
            print(
                f"=== Running {sdk.upper()} :: {pattern} ({len(cases)} cases) ===",
                flush=True,
            )
            for tc in cases:
                test_id = tc["test_id"]
                prompt = tc["input_prompt"]
                criteria = tc.get("expected_criteria", {})
                expected_route = tc.get("expected_category")
                expected_tools = EXPECTED_TOOLS.get(test_id, [])

                try:
                    if sdk == "adk":
                        raw = await _run_adk_case(pattern, prompt, project_id, location)
                    else:
                        raw = await _run_agy_case(pattern, prompt, project_id, location)

                    passed, details = evaluate_response(raw["response_text"], criteria)
                    if expected_route is not None:
                        route_ok = raw["route_label"] == expected_route
                        passed = passed and route_ok
                        details = (
                            f"route={raw['route_label']} "
                            f"(expected {expected_route}); {details}"
                        )
                    res = CaseBenchmarkResult(
                        pattern=pattern,
                        sdk=sdk,
                        test_id=test_id,
                        prompt=prompt,
                        response_text=raw["response_text"],
                        eval_passed=passed,
                        eval_details=details,
                        cold_start_ms=round(raw["cold_start_ms"], 1),
                        turn_latency_ms=round(raw["turn_latency_ms"], 1),
                        prompt_tokens=raw["prompt_tokens"],
                        output_tokens=raw["output_tokens"],
                        thoughts_tokens=raw["thoughts_tokens"],
                        total_tokens=raw["total_tokens"],
                        tools_called=raw["tools_called"],
                        expected_tools=expected_tools,
                        stop_reason=raw["stop_reason"],
                        expected_route=expected_route,
                        actual_route=raw["route_label"],
                    )
                    print(
                        f"  [{'PASS' if passed else 'FAIL'}] {sdk}:{test_id} "
                        f"cold={res.cold_start_ms:.0f}ms "
                        f"turn={res.turn_latency_ms:.0f}ms "
                        f"tok={res.total_tokens} (think={res.thoughts_tokens}) "
                        f"tools={res.tools_called}",
                        flush=True,
                    )
                except Exception as exc:
                    res = CaseBenchmarkResult(
                        pattern=pattern,
                        sdk=sdk,
                        test_id=test_id,
                        prompt=prompt,
                        response_text="",
                        eval_passed=False,
                        eval_details=f"Error: {exc}",
                        cold_start_ms=0.0,
                        turn_latency_ms=0.0,
                        prompt_tokens=0,
                        output_tokens=0,
                        thoughts_tokens=0,
                        total_tokens=0,
                        expected_tools=expected_tools,
                        expected_route=expected_route,
                        error=str(exc),
                    )
                    print(f"  [ERROR] {sdk}:{test_id}: {exc}", flush=True)

                all_results.append(res)

    if run_deepeval:
        print("=== Scoring live outputs with DeepEval (Gemini judge) ===", flush=True)
        _score_with_deepeval(all_results, project_id=project_id, location=location)

    # Aggregate summaries per (pattern, sdk)
    summary: dict[str, dict[str, Any]] = {}
    for item in CORE_PATTERNS:
        pattern = item["pattern"]
        if pattern not in selected:
            continue
        summary[pattern] = {}
        for sdk in ("adk", "agy"):
            subset = [r for r in all_results if r.pattern == pattern and r.sdk == sdk]
            if not subset:
                continue
            cold_vals = [r.cold_start_ms for r in subset if not r.error]
            turn_vals = [r.turn_latency_ms for r in subset if not r.error]
            entry: dict[str, Any] = {
                "cases": len(subset),
                "eval_passed": sum(1 for r in subset if r.eval_passed),
                "eval_pass_rate": round(
                    sum(1 for r in subset if r.eval_passed) / len(subset), 3
                ),
                "median_cold_start_ms": round(statistics.median(cold_vals), 1)
                if cold_vals
                else 0.0,
                "p50_turn_latency_ms": round(statistics.median(turn_vals), 1)
                if turn_vals
                else 0.0,
                "avg_prompt_tokens": round(
                    statistics.mean(r.prompt_tokens for r in subset), 1
                ),
                "avg_output_tokens": round(
                    statistics.mean(r.output_tokens for r in subset), 1
                ),
                "avg_thoughts_tokens": round(
                    statistics.mean(r.thoughts_tokens for r in subset), 1
                ),
                "avg_total_tokens": round(
                    statistics.mean(r.total_tokens for r in subset), 1
                ),
            }
            if pattern == "graph":
                entry["routing"] = compute_macro_f1(
                    [r.expected_route or "" for r in subset],
                    [r.actual_route or "" for r in subset],
                    ["COMPLIANCE", "OPERATIONS", "GENERAL"],
                )
            for metric_key in (
                "tool_correctness",
                "task_completion",
                "step_efficiency",
                "answer_relevancy",
            ):
                vals = [
                    r.deepeval_scores[metric_key]
                    for r in subset
                    if isinstance(r.deepeval_scores.get(metric_key), (int, float))
                ]
                if vals:
                    entry[f"avg_{metric_key}"] = round(statistics.mean(vals), 3)
            summary[pattern][sdk] = entry

    return {
        "summary": summary,
        "cases": [asdict(r) for r in all_results],
    }


def render_markdown_table(static_rows: list[dict[str, Any]]) -> str:
    """Render static AST comparison rows as a Markdown table."""
    lines = [
        (
            "| Pattern | ADK SLOC | AGY SLOC | Delta | ADK Decisions "
            "| AGY Decisions | AGY Guardrails |"
        ),
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in static_rows:
        adk = row["adk"]
        agy = row["agy"]
        guardrails = []
        if agy["has_tool_policy"]:
            guardrails.append("policy")
        if agy["has_budget_cap"]:
            guardrails.append("budget")
        if agy["has_stop_hook"]:
            guardrails.append("stop_hook")
        delta = row["sloc_delta"]
        delta_str = f"+{delta}" if delta > 0 else str(delta)
        lines.append(
            f"| `{row['pattern']}` | {adk['sloc']} | {agy['sloc']} | {delta_str} "
            f"| {adk['decision_points']} | {agy['decision_points']} "
            f"| {', '.join(guardrails) or 'none'} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare AIPatterns ADK agents vs. Antigravity (AGY) SDK replicas."
    )
    parser.add_argument(
        "--live",
        action="store_true",
        default=False,
        help="Run live benchmarks against gemini-3.8-flash on both SDKs.",
    )
    parser.add_argument(
        "--deepeval",
        action="store_true",
        default=False,
        help=(
            "Score live results with DeepEval (ToolCorrectness, "
            "TaskCompletion, StepEfficiency, AnswerRelevancy)."
        ),
    )
    parser.add_argument(
        "--project-id",
        default=os.getenv("GOOGLE_CLOUD_PROJECT", ""),
        help="GCP project ID for live Vertex AI runs (never committed to repo).",
    )
    parser.add_argument(
        "--location",
        default="global",
        help="Vertex AI inference location for gemini-3.8-flash (default: global).",
    )
    parser.add_argument(
        "--patterns",
        nargs="*",
        default=None,
        help="Subset of patterns to run (default: all 4 core patterns).",
    )
    parser.add_argument(
        "--json-out",
        default=None,
        help="Optional path to write full JSON metrics output.",
    )
    args = parser.parse_args()

    static_rows = run_static_comparison()
    print("=== Static Structural Comparison (Core 4) ===")
    print(render_markdown_table(static_rows))

    payload: dict[str, Any] = {"static": static_rows}

    if args.live:
        if not args.project_id:
            raise SystemExit(
                "Error: --project-id (or GOOGLE_CLOUD_PROJECT) is required for --live."
            )
        live_data = asyncio.run(
            run_live_benchmark(
                project_id=args.project_id,
                location=args.location,
                run_deepeval=args.deepeval,
                patterns=args.patterns,
            )
        )
        payload["live"] = live_data
        print("\n=== Live Benchmark Summary ===")
        print(json.dumps(live_data["summary"], indent=2))

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"\nWrote metrics JSON to {out_path}")


if __name__ == "__main__":
    main()
