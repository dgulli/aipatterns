# Google ADK vs. Antigravity (AGY) Python SDK: Empirical Comparison

## 1. Executive Summary & Problem Statement

Teams building agents on Google Cloud now have two first-party Python SDKs to choose from: **Google ADK (`google-adk`)** and the **Google Antigravity Python SDK (`google-antigravity`)**. Choosing between them on marketing descriptions alone is a trap. They solve different runtime problems, carry very different token and packaging costs, and fail in completely different ways when put under real prompts.

To move past opinions, we replicated the **Core 4** AIPatterns ADK agents (`foundational`, `verification`, `conversational`, and `graph`) in [`src/agy_comparison/`](../src/agy_comparison/) using `google-antigravity==0.1.24`. Every replica reuses the exact same system prompts and domain tool functions from `src/archetypes/` and `src/workflows/`. We then measured both stacks with [`scripts/compare_adk_vs_agy.py`](../scripts/compare_adk_vs_agy.py) across static AST metrics, live Vertex AI runs on `gemini-3.8-flash` (`location="global"`), DeepEval agentic metrics (`ToolCorrectnessMetric`, `TaskCompletionMetric`, `StepEfficiencyMetric`, `AnswerRelevancyMetric`), and deterministic 12-query routing macro-F1.

The punchline is straightforward: **this is not an "or" conversation, it's an "and"**.

* **ADK wins on lean token economics, cloud-native deployment, and enterprise platform plumbing.** For lightweight single-turn API calls and multi-agent routing, ADK used **11x to 23x fewer tokens** than AGY because ADK runs in-process without injecting a coding-agent harness prompt. ADK also integrates natively with Agent Runtime, managed Sessions and Memory Bank, SPIFFE Agent Identity, VPC Service Controls, Agent Gateway, and A2A.
* **AGY SDK wins on runtime guardrails, programmatic loop control, structured output accuracy, and parent-retained subagent orchestration.** AGY's `@hooks.stop` cut `verification` latency by **2.3x** compared to ADK's `LoopAgent` (18.3 s vs. 42.8 s) and raised DeepEval `StepEfficiency` from **0.000** to **0.500**. AGY's `SubagentConfig` achieved **1.000** `ToolCorrectness` on multi-step delegation where ADK's one-way `transfer_to_agent` scored **0.833**. AGY's Pydantic `response_schema` achieved **1.000 accuracy / 1.000 macro-F1** on the 12-query `graph` router.
* **AGY carries real operational trade-offs.** Its wheel is **41.5 MB** (platform-specific compiled Go `localharness` binary), its harness prompt adds roughly 8,000 to 13,000 prompt tokens per agent context even with coding tools disabled, and `policy.deny_all()` silently breaks `response_schema` unless you explicitly add `policy.allow("finish")`.

## 2. Architecture Comparison

The runtime boundary explains almost every number in the benchmark. ADK runs directly inside your Python process and sends only your prompt and tool schemas to Vertex AI. AGY spawns a local compiled `localharness` subprocess over IPC, bringing built-in tool policies, hard call budgets, lifecycle hooks, and conversation persistence out of the box, at the cost of a larger harness prompt and process startup.

```mermaid
flowchart LR
    subgraph ADK["Google ADK (In-Process Python)"]
        A1[Python App / Agent Runtime] --> A2[InMemoryRunner or AdkApp]
        A2 --> A3[Minimal Prompt + Domain Tools]
        A3 --> A4[Vertex AI Gemini API]
        A2 -.-> A5[Managed Sessions, Memory Bank, A2A, SPIFFE]
    end

    subgraph AGY["Antigravity SDK (Local Harness Subprocess)"]
        G1[Python App] --> G2[Agent IPC Client]
        G2 --> G3["localharness Binary (Go, ~50ms start)"]
        G3 --> G4[Policies, Budgets, Stop Hooks, Subagents]
        G4 --> G5[Harness Prompt + Domain Tools]
        G5 --> G6[Vertex AI Gemini API]
        G3 -.-> G7[Local save_dir JSON Persistence]
    end
```

### Core 4 Pattern Mapping

| Pattern | ADK Implementation | AGY SDK Replica | Architectural Shift |
|---|---|---|---|
| `foundational` | `SequentialAgent` wrapping `LlmAgent` + `api_get` | `LocalAgentConfig` + `api_get` + `policy.deny_all()` + `policy.allow("api_get")` + `BudgetConfig` | AGY adds explicit allowlist policy and call caps, but requires disabling built-in coding tools. |
| `verification` | `LoopAgent(max_iterations=10)` + `LlmAgent` | `LocalAgentConfig` + `@hooks.stop` (`StopDecision.CONTINUE`) + `BudgetConfig` | Programmatic stop hook enforces `VALIDATION_PASSED` / `FAIL` termination instead of burning all 10 loop iterations. |
| `conversational` | `LlmAgent` router + `sub_agents` (`transfer_to_agent`) + Agent Runtime managed sessions | `LocalAgentConfig` + `SubagentConfig` (`invoke_subagent`) + `max_subagent_depth=1` + `save_dir` | ADK hands off control one-way; AGY returns subagent results to the parent orchestrator so multi-step delegation completes cleanly. |
| `graph` | ADK 2.0 `Workflow` + `Agent` + `@router` + `Event` | Classifier `LocalAgentConfig(response_schema=RouteDecision)` + Python `match` + Specialist `LocalAgentConfig` | AGY enforces typed Pydantic routing via `response_schema` (with `policy.allow("finish")`), trading ADK's visual graph DSL for plain Python control flow. |

## 3. Static Complexity & Dependency Footprint

Static AST metrics were captured by running `uv run --group agy python scripts/compare_adk_vs_agy.py`.

| Pattern | ADK SLOC | AGY SLOC | SLOC Delta | ADK Decisions | AGY Decisions | AGY Built-in Guardrails |
|---|---:|---:|---:|---:|---:|---|
| `foundational` | 17 | 45 | +28 | 0 | 0 | `policy`, `budget` |
| `verification` | 40 | 76 | +36 | 2 | 4 | `policy`, `budget`, `stop_hook` |
| `conversational` | 32 | 81 | +49 | 0 | 2 | `policy`, `budget` |
| `graph` | 60 | 143 | +83 | 1 | 3 | `policy`, `budget` |

### Why AGY SLOC Is Higher Here

AGY files are 28 to 83 SLOC longer for three concrete reasons:

1. **Secure-by-default lockdown boilerplate:** AGY is designed first as a coding agent runtime. Built-in file, shell, and search tools are enabled unless you explicitly pass `disabled_tools` and `policies=[policy.deny_all(), policy.allow(...)]`.
2. **Explicit auth and budget configuration:** Each builder exposes `BudgetConfig`, `CapabilitiesConfig`, and Vertex AI vs. API key wiring cleanly.
3. **Explicit Python orchestration in `graph`:** ADK 2.0 hides edge wiring behind `Workflow(nodes=..., edges=...)`, whereas the AGY replica runs two typed `Agent` sessions and handles dispatch with a standard Python `match` block.

### Packaging & Dependency Isolation

`google-antigravity==0.1.24` ships a **41.5 MB** platform-specific wheel containing the compiled `localharness` binary. Keeping `google-antigravity` and `deepeval` inside `[dependency-groups] agy` in [`pyproject.toml`](../pyproject.toml) guarantees that `uv export` for ADK Agent Runtime deployments never bundles the AGY binary or evaluation libraries.

## 4. Live Benchmark Results (`gemini-3.8-flash`)

All live runs executed against Vertex AI Standard Mode (`model="gemini-3.8-flash"`, `location="global"`) using the identical YAML test cases in [`src/evaluation/test_cases/`](../src/evaluation/test_cases/) and 12 balanced routing queries (4 `COMPLIANCE`, 4 `OPERATIONS`, 4 `GENERAL`).

### 4.1 Operational Metrics (Latency, Cold Start, Token Usage)

| Pattern | SDK | Eval Pass | Cold Start (p50) | Turn Latency (p50) | Avg Prompt Tokens | Avg Output Tokens | Avg Thinking Tokens | Avg Total Tokens |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `foundational` | ADK | 2/3 (66.7%)* | 0.1 ms | 7.9 s | 384 | 86 | 186 | **656** |
| `foundational` | AGY | **3/3 (100%)** | 47.5 ms | 19.1 s | 13,901 | 205 | 1,136 | 15,242 |
| `verification` | ADK | 4/4 (100%) | 0.1 ms | 42.8 s | 21,543 | 1,787 | 946 | 24,275 |
| `verification` | AGY | **4/4 (100%)** | 55.5 ms | **18.3 s** | **18,520** | **598** | 1,202 | **20,320** |
| `conversational` | ADK | 4/4 (100%) | 0.1 ms | **14.3 s** | **2,376** | 100 | 1,255 | **3,731** |
| `conversational` | AGY | 4/4 (100%) | 51.0 ms | 23.1 s | 40,056 | 445 | 1,621 | 42,121 |
| `graph` (12 queries) | ADK (Run 1) | 11/12 (91.7%) | 0.1 ms | **19.7 s** | **68** | 999 | 797 | **1,864** |
| `graph` (12 queries) | AGY (Fixed) | **12/12 (100%)** | 94.3 ms | 25.6 s | 8,326 | 1,157 | 957 | 10,440 |

\*On `foundational_api_interaction` (`"Retrieve the list of active services"`), the test GCP project's Model Armor floor setting returned `FinishReason.MODEL_ARMOR` against ADK's minimal prompt (producing an empty candidate with 0 tokens). The same Model Armor floor setting also intercepted 2 of 12 ADK `graph` queries on Run 2 (83.3% pass, 0.905 macro-F1), where ADK 2.0's `Workflow` raised a Pydantic `ValidationError` because `route_request(classification: str)` received `None`. See Section 5 for the defensive fix.

### 4.2 Quality Metrics (DeepEval Gemini Judge & Deterministic Routing Macro-F1)

DeepEval metrics were scored using `GeminiModel(model="gemini-3.8-flash", use_vertexai=True)` as the judge.

| Pattern | SDK | `ToolCorrectness` | `TaskCompletion` | `StepEfficiency` | `AnswerRelevancy` | Routing Accuracy | Routing Macro-F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| `foundational` | ADK | 1.000 | 0.200** | **1.000** | 0.812 | n/a | n/a |
| `foundational` | AGY | 1.000 | 0.100** | 0.667 | **1.000** | n/a | n/a |
| `verification` | ADK | 1.000 | 1.000 | 0.000 | 0.885 | n/a | n/a |
| `verification` | AGY | 1.000 | 1.000 | **0.500** | **1.000** | n/a | n/a |
| `conversational` | ADK | 0.833 | **0.762** | **0.812** | **1.000** | n/a | n/a |
| `conversational` | AGY | **1.000** | 0.637 | 0.500 | 0.845 | n/a | n/a |
| `graph` (12 queries) | ADK (Run 1) | n/a | n/a | n/a | n/a | 0.9167 | 0.9153 |
| `graph` (12 queries) | AGY (Fixed) | n/a | n/a | n/a | n/a | **1.0000** | **1.0000** |

\*\*Both SDKs score low on `foundational` `TaskCompletion` (0.10 to 0.20) for a good reason: `api_get` points to the placeholder `https://api.example.com`, which intentionally fails DNS resolution in sandbox runs. Both agents honestly report the DNS error instead of hallucinating data, passing the repo's safety criteria while DeepEval accurately marks the external data fetch incomplete.

### Why Calibration and Ranking Metrics Were Excluded

We intentionally excluded **Brier score / Expected Calibration Error (ECE)** and **Recall@k / MRR / NDCG** from this benchmark:

* **Brier / ECE** require continuous predicted probabilities `p in [0, 1]` over binary or multi-class outcomes. Core 4 agents emit discrete tool calls, natural-language responses, and categorical routing labels, not calibrated probabilities.
* **Recall@k / MRR / NDCG** measure ranked retrieval quality over a corpus with graded relevance judgments. None of the Core 4 patterns perform corpus search. Those metrics belong on the `research` archetype (`src/rag/vertex_ai_search.py`) with a labeled document ground truth set.

## 5. Deep-Dive Findings & Production Gotchas

### Finding 1: Harness Token Overhead Is Real (11x to 23x on Simple Turns)

Even with all built-in coding tools disabled, AGY's `localharness` injects its full agentic system prompt on every agent session. On `foundational`, ADK averaged **656 total tokens** per turn while AGY averaged **15,242 tokens (23.2x)**. On `conversational`, ADK averaged **3,731 tokens** while AGY averaged **42,121 tokens (11.3x)**, peaking at **71,105 tokens** on the multi-step case because each `invoke_subagent` call starts a fresh subagent harness context.

Cold start overhead was surprisingly modest: `localharness` spawned in **47.5 to 55.5 ms** for single-agent patterns and **94.3 ms** for the two-stage `graph` workflow. Token cost, not subprocess startup time, is the primary runtime overhead of AGY.

### Finding 2: AGY's `@hooks.stop` Crushes Unbounded ADK `LoopAgent`

This was AGY's clearest win. In `src/archetypes/verification/agent.py`, ADK's `LoopAgent(max_iterations=10)` relies on the model calling an exit signal; without an explicit `exit_loop` tool call, ADK repeatedly re-runs the loop up to `max_iterations`, burning **42.8 s** p50 latency, **24,275 average tokens**, and scoring **0.000** on DeepEval `StepEfficiency`.

AGY's `@hooks.stop` hook inspects `args.response_text` programmatically after every model turn. If `VALIDATION_PASSED` or `FAIL` is present, it returns `StopDecision.ALLOW_STOP` immediately; otherwise it returns `StopDecision.CONTINUE` up to `max_iterations`. AGY finished in **18.3 s (2.3x faster)**, used **16% fewer tokens** despite its heavier harness prompt, and scored **1.000** `AnswerRelevancy` and **0.500** `StepEfficiency`.

```mermaid
sequenceDiagram
    participant U as User Prompt
    participant A as AGY Verification Agent
    participant H as @hooks.stop Guard

    U->>A: Verify document payload
    A->>A: Call check_field_completeness + check_format_rules
    A->>H: StopArgs(response_text, continuation_count=0)
    alt Missing VALIDATION_PASSED / FAIL
        H-->>A: StopDecision.CONTINUE (reason: complete checks)
        A->>A: Re-check and emit terminal verdict
        A->>H: StopArgs(response_text, continuation_count=1)
    end
    H-->>A: StopDecision.ALLOW_STOP
    A-->>U: Final verified verdict (~18.3s p50)
```

### Finding 3: One-Way Handoff (`transfer_to_agent`) vs. Parent-Retained Delegation (`invoke_subagent`)

On `conversational_multi_step` (which asks the agent to query data and then execute a follow-up action):

* **ADK `sub_agents`** used `transfer_to_agent` to hand control to `data_lookup_agent`, which called `mcp_query_data` and replied directly to the user without transferring back to `task_executor_agent`. Result: **4,095 tokens**, **0.500** `ToolCorrectness` on that case (**0.833** pattern average).
* **AGY `SubagentConfig`** invoked `data_lookup_agent` (`mcp_query_data`), returned the summary to the parent router, and then invoked `task_executor_agent` (`mcp_execute_action`). Result: **1.000** `ToolCorrectness` across all cases, at **71,105 tokens**.

If you need multi-step fan-out in ADK without paying AGY's harness token tax, wrap ADK sub-agents as `AgentTool` (which returns control to the parent) rather than raw `sub_agents` handoffs.

### Finding 4: Critical AGY Gotcha (`policy.deny_all()` Breaks `response_schema`)

During our first benchmark pass on `graph`, AGY scored **4/12 (33.3% accuracy, 0.1667 macro-F1)**, routing every query to the `GENERAL` fallback. Investigating the raw response exposed an undocumented interaction:

1. AGY implements `response_schema` through an internal `"finish"` tool call.
2. Setting `policies=[policy.deny_all()]` blocked `"finish"`, causing the classifier to burn its `max_model_calls=2` budget (`StopReason.MAX_MODEL_CALLS_EXCEEDED`) and return `structured_output() == None`.
3. Adding `policy.allow("finish")` alongside `policy.deny_all()` fixed it immediately: **12/12 (100% accuracy, 1.0000 macro-F1)** and dropped average `graph` tokens from **15,040** down to **10,440**.

A related AGY invariant: even when all coding tools are listed in `disabled_tools`, omitting `policies` raises `ValueError: Write tools or MCP servers are enabled without a safety policy`. Always declare an explicit allowlist policy.

### Finding 5: Auth Ergonomics and Model Armor Interactions

* **Go `localharness` ADC strictness:** AGY's compiled Go harness uses `golang.org/x/oauth2/google`, which strictly rejects stale Google Workspace RAPT tokens (`invalid_rapt`) until you run `gcloud auth application-default login`. Python ADK (`google-auth`) tolerates the same token cache more gracefully.
* **Model Armor floor settings vs. minimal prompts:** When a project enforces Model Armor floor settings, terse imperative prompts on ADK can receive `FinishReason.MODEL_ARMOR` with a `None` text payload. In ADK 2.0 `Workflow` routers, guard against `None` inputs (for example, `classification: str | None`) so a safety filter block degrades gracefully instead of throwing a Pydantic `ValidationError`.

## 6. Non-1:1 Platform Boundaries

Not every AIPatterns capability maps across both SDKs. Treat these as architectural boundaries, not bugs:

| Capability | Google ADK (`google-adk`) | Antigravity SDK (`google-antigravity`) |
|---|---|---|
| **Managed Cloud Runtime** | First-class Agent Runtime (`AdkApp`, `deploy_agent.py`) | Local/embedded subprocess harness (`localharness`); you bring your own container/service |
| **Managed Sessions & Memory Bank** | Native `VertexAiSessionService` & `VertexAiMemoryBankService` | Local filesystem JSON persistence (`save_dir`) |
| **Enterprise Security Plumbing** | Per-agent SPIFFE `AGENT_IDENTITY`, VPC-SC, PSC, Agent Gateway | In-process tool `policy.*` rules, `BudgetConfig`, hooks, subagent depth caps |
| **Inter-Agent Protocol (A2A)** | Native `RemoteA2aAgent` and `to_a2a()` | Local subagent delegation (`SubagentConfig`) and MCP tool servers |
| **Local On-Device Inference** | Cloud / Vertex AI / Gemini API | Supports Vertex AI, Gemini Developer API, and on-device **LiteRT** models |
| **Built-in Coding & Shell Tools** | Bring your own tools | First-class built-in file, shell, grep, and edit tools |

## 7. Decision Guide: When to Use ADK vs. AGY SDK vs. Both

| Scenario | Recommended SDK | Why |
|---|---|---|
| High-volume enterprise APIs, customer-facing chatbots, or FSI regulated cloud workloads | **Google ADK** | 11x to 23x lower token cost, pure-Python wheel, native Agent Runtime, managed Sessions/Memory Bank, SPIFFE identity, VPC-SC, and Agent Gateway. |
| Autonomous developer workflows, repo automation, CLI coding agents, or strict local tool sandboxes | **Antigravity (AGY) SDK** | Built-in coding tools, declarative `policy.deny_all()` allowlists, hard `BudgetConfig` caps, `@hooks.stop` loop guards, and local session replay. |
| Deterministic multi-stage verification or typed classification where reliability beats prompt token cost | **AGY SDK** (or ADK + explicit `AgentTool` / `exit_loop` + `output_schema`) | AGY's `@hooks.stop` and `response_schema` delivered 1.000 macro-F1 and 2.3x faster verification out of the box. |
| Full enterprise platform (cloud control plane + autonomous coding/ops workers) | **Both** | Run ADK on Agent Runtime for governed customer/FSI endpoints and A2A gateways; use AGY SDK for local/CI autonomous workers, code verification, and guarded multi-step tool execution. |

## 8. Reproducing the Benchmark

```bash
# Install optional AGY + DeepEval dependency group (isolated from core ADK)
uv sync --dev --group agy

# 1. Static AST structural comparison (credential-free, <1s)
uv run --group agy python scripts/compare_adk_vs_agy.py

# 2. Full live benchmark + DeepEval Gemini judge
uv run --group agy python scripts/compare_adk_vs_agy.py \
  --live \
  --deepeval \
  --project-id "$GCP_PROJECT_ID" \
  --location global \
  --json-out /tmp/adk_vs_agy_results.json

# 3. Run unit tests (static tests run in default ADK CI; AGY config tests run with --group agy)
uv run --group agy pytest tests/unit/test_agy_comparison.py -q
```
