---
path: src/agy_comparison
purpose: Google Antigravity (AGY) Python SDK replicas of the Core 4 AIPatterns ADK agents for apples-to-apples structural and live benchmarking.
languages: [python]
entry_points:
  - kind: import
    name: src.agy_comparison.foundational.build_foundational_config
    example: "from src.agy_comparison.foundational import build_foundational_config"
  - kind: import
    name: src.agy_comparison.verification.build_verification_config
    example: "from src.agy_comparison.verification import build_verification_config"
  - kind: import
    name: src.agy_comparison.conversational.build_conversational_config
    example: "from src.agy_comparison.conversational import build_conversational_config"
  - kind: import
    name: src.agy_comparison.graph.run_graph_workflow
    example: "from src.agy_comparison.graph import run_graph_workflow"
depends_on:
  - google-antigravity
  - pydantic
related:
  - src
  - src/archetypes/foundational
  - src/archetypes/verification
  - src/archetypes/conversational
  - src/workflows/graph
  - docs/adk-vs-agy-sdk-comparison.md
generated_by: technical-writer:technical-writer
generated_at: 2026-12-30
---

# Antigravity (AGY) SDK Comparison Replicas

## Purpose

This package replicates the Core 4 AIPatterns ADK agents (`foundational`, `verification`, `conversational`, and `graph`) using the Google Antigravity Python SDK (`google-antigravity`). Every replica reuses the exact same prompts and domain tool functions from `src/archetypes/` and `src/workflows/` so static complexity and live benchmark metrics (`scripts/compare_adk_vs_agy.py`) reflect genuine SDK trade-offs rather than prompt drift.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `config.py` | module | Shared Vertex AI ADC / API-key auth builder, `RunMetrics` dataclass, and instrumented `run_agy_turn` helper capturing cold start, turn latency, token usage (including thinking tokens), tool calls, and `StopReason`. |
| `foundational.py` | module | Replica of `src/archetypes/foundational` with `policy.deny_all()` + explicit `api_get` allowlist and `BudgetConfig`. |
| `verification.py` | module | Replica of `src/archetypes/verification` replacing ADK `LoopAgent` with `@hooks.stop` (`StopDecision.CONTINUE`) and hard model/tool call budgets. |
| `conversational.py` | module | Replica of `src/archetypes/conversational` using `SubagentConfig`, `allowed_subagents`, `max_subagent_depth=1`, and local `save_dir` session persistence. |
| `graph.py` | module | Replica of `src/workflows/graph` replacing ADK 2.0 `Workflow` edges with `response_schema=RouteDecision` Pydantic structured output and Python `match` dispatch. |
| `__init__.py` | package init | Marks `src/agy_comparison` as an importable Python package. |

## Usage

Install the optional `agy` dependency group (kept separate from root dependencies so ADK Agent Runtime `uv export` does not bundle the platform binary wheel):

```bash
uv sync --dev --group agy
uv run --group agy python scripts/compare_adk_vs_agy.py
```

Run the live benchmark (requires Vertex AI ADC or `GEMINI_API_KEY`):

```bash
uv run --group agy python scripts/compare_adk_vs_agy.py \
  --live \
  --deepeval \
  --project-id "$GCP_PROJECT_ID"
```

## Dependencies & Environment

- **External libraries**: `google-antigravity>=0.1.24` (installed via `[dependency-groups] agy`), `pydantic>=2.0`.
- **Internal modules**: `src.archetypes.{foundational,verification,conversational}.prompt`, `src.archetypes.verification.agent` (shared validation tools), `src.workflows.core.tools` (shared API and MCP stub tools).
- **Env vars**: Either `GOOGLE_CLOUD_PROJECT` (with ADC via `gcloud auth application-default login` for Vertex AI Standard Mode) or `GEMINI_API_KEY` (Gemini Developer API).

## Related Folders

- Parent: [`src`](../)
- ADK counterparts: [`src/archetypes/foundational`](../archetypes/foundational/), [`src/archetypes/verification`](../archetypes/verification/), [`src/archetypes/conversational`](../archetypes/conversational/), [`src/workflows/graph`](../workflows/graph/).
- Benchmark script: [`scripts/compare_adk_vs_agy.py`](../../scripts/compare_adk_vs_agy.py).

## Conventions & Gotchas

- `google-antigravity` ships a ~41.5 MB platform wheel containing the compiled `localharness` runtime binary. Never move it into root `[project.dependencies]` or it will bloat ADK `uv export` bundles.
- All built-in AGY coding tools are enabled by default in `LocalAgentConfig`. Every replica here pairs `policy.deny_all()` with explicit `policy.allow(...)` entries (and `disabled_tools` where appropriate) so the model cannot touch the local filesystem or shell.
- AGY implements `response_schema` through an internal `"finish"` tool. When combining `response_schema` with `policy.deny_all()`, always add `policy.allow("finish")` (as in `graph.py`), otherwise `structured_output()` returns `None` after exhausting `max_model_calls`.
