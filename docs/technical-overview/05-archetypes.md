# AI archetypes

## What you'll learn

- The five AI archetypes in the catalog and the problem each one solves
- How each archetype composes workflow templates, tools, and prompts into a complete agent graph
- The prompt engineering strategies behind each archetype
- How evaluation test cases verify archetype behavior
- A decision guide for choosing the right archetype

---

## What's an archetype?

If [workflow templates](04-workflow-templates.md) are the control-flow primitives, archetypes are the finished products. Each archetype wires together a specific workflow pattern with domain tools and carefully crafted prompts to solve a particular class of problem. They live in `src/archetypes/` and are designed to be deployed as-is or customized for a specific banking use case.

Every archetype follows the same file convention:
- `agent.py` -- assembles the agent graph (imports workflow classes, tools, and prompts)
- `prompt.py` -- contains all instruction strings as module-level constants

This separation keeps the orchestration logic readable and the prompts easy to review independently.

---

## Foundational archetype

**Files:** `src/archetypes/foundational/agent.py`, `src/archetypes/foundational/prompt.py`

The foundational archetype is the simplest thing that could possibly work: a single `LlmAgent` with an API GET tool, wrapped in a `SequentialAgent`. It handles straightforward data retrieval -- "give me the status of X" -- with no multi-step reasoning.

```python
root_agent = SequentialAgent(
    name="foundational_agent",
    description="Simple single-step agent for basic API interactions.",
    sub_agents=[llm_agent],
)
```

```mermaid
graph LR
    User([User]) --> foundational_llm
    foundational_llm -->|api_get| API[(External API)]
    API --> foundational_llm
    foundational_llm --> Response([Response])
```

**Prompt strategy:** The instruction explicitly scopes the agent to single API calls and tells it to escalate if the request exceeds that boundary. This prevents the simplest archetype from hallucinating multi-step workflows it wasn't designed for.

**Tools:** `create_api_get_tool()` from the core utilities -- a generic HTTP GET wrapper. In production, you'd swap the `base_url` to point at your actual data service.

**When to use it:** Quick lookups, status checks, simple CRUD reads. If the user's request can be answered with one API call and a summary, this is your archetype.

---

## Drafting archetype

**Files:** `src/archetypes/drafting/agent.py`, `src/archetypes/drafting/prompt.py`

The drafting archetype uses a two-stage sequential pipeline: a drafter that pulls data from SharePoint (via MCP tool stubs) and synthesizes a document, followed by a reviewer that checks the draft for completeness and consistency.

```python
root_agent = SequentialAgent(
    name="drafting_agent",
    description=(
        "Sequential workflow: draft a document from SharePoint data, "
        "then review for completeness and consistency."
    ),
    sub_agents=[drafting_agent, review_agent],
)
```

```mermaid
graph LR
    User([User]) --> drafter
    drafter -->|mcp_fetch_document| SharePoint[(SharePoint)]
    drafter -->|mcp_list_files| SharePoint
    SharePoint --> drafter
    drafter --> reviewer
    reviewer --> Response([Response])
```

**Prompt strategy:** Two separate prompts serve two distinct roles. `DRAFTING_PROMPT` tells the drafter to identify data sources, retrieve content, organize it logically, and flag gaps. `REVIEW_PROMPT` tells the reviewer to verify referenced data, check internal consistency, and return a brief review summary. Splitting the prompts enforces separation of concerns -- the drafter doesn't self-review, and the reviewer doesn't rewrite.

**Tools:** Two `FunctionTool` stubs -- `mcp_fetch_document` and `mcp_list_files` (imported from `src/workflows/core/tools.py`) -- are placeholders that return MCP-placeholder responses. At deployment, these get replaced by actual MCP connector tools. This stub pattern lets you develop and test the agent graph locally without a live SharePoint connection.

**When to use it:** Document generation from enterprise data sources -- memos, reports, compliance summaries. Any task where "gather data, then write" is the core workflow.

---

## Research archetype

**Files:** `src/archetypes/research/agent.py`, `src/archetypes/research/prompt.py`

This is the most architecturally interesting archetype. It combines parallel fan-out with iterative refinement: two search agents run concurrently (one grounded in enterprise data via Vertex AI Search, one in public data via Google Search), and then a synthesis agent loops until the report is comprehensive.

```python
root_agent = SequentialAgent(
    name="research_agent",
    description=(
        "Parallel search across enterprise and public sources, "
        "followed by iterative synthesis and refinement."
    ),
    sub_agents=[parallel_search, refinement_loop],
)
```

The root is a `SequentialAgent` with two children: a `ParallelAgent` (the search phase) and a `LoopAgent` (the refinement phase). This is a great example of composing multiple workflow templates into a single agent graph.

```mermaid
graph TD
    User([User]) --> parallel_search
    subgraph parallel_search [ParallelAgent]
        vertex_search_agent
        google_search_agent
    end
    vertex_search_agent -->|Vertex AI Search| EnterpriseData[(Enterprise data)]
    google_search_agent -->|Google Search| PublicData[(Public web)]
    parallel_search --> refinement_loop
    subgraph refinement_loop [LoopAgent, max_iterations=5]
        synthesis_agent
    end
    synthesis_agent -->|"RESEARCH_COMPLETE?"| Done{Done?}
    Done -->|No| synthesis_agent
    Done -->|Yes| Response([Response])
```

**Prompt strategy:** Three prompts, each grounding an agent in its role. `VERTEX_SEARCH_PROMPT` focuses on internal documents with source attribution. `GOOGLE_SEARCH_PROMPT` targets authoritative public sources with URLs. `SYNTHESIS_PROMPT` merges findings by theme (not by source), highlights gaps, and outputs the sentinel string `RESEARCH_COMPLETE` when the report is comprehensive enough to stop the loop.

Notice the exit condition here is different from the loop workflow template. Instead of calling the `exit_loop` tool, the synthesis agent outputs a sentinel string. The `LoopAgent` relies on `max_iterations=5` as the hard stop. This is a pragmatic choice -- the synthesis agent doesn't need tool-calling capability, just the ability to signal "I'm done" in its output.

**Tools:** `create_vertex_ai_search_tool()` from `src/rag/vertex_ai_search` and ADK's built-in `google_search`. Both require configuration (project ID, data store ID) that gets filled in at deployment time.

**When to use it:** Deep research across multiple data sources -- market analysis, competitive landscape, regulatory research. Any task where you need breadth (parallel search) and depth (iterative refinement).

---

## Conversational archetype

**Files:** `src/archetypes/conversational/agent.py`, `src/archetypes/conversational/prompt.py`

The conversational archetype is an LLM-powered router. Unlike the other archetypes that use workflow agent classes (`SequentialAgent`, `LoopAgent`), this one uses a plain `LlmAgent` as the root with `sub_agents` for delegation. The LLM itself decides which specialist to route to based on user intent.

```python
root_agent = LlmAgent(
    name="conversational_agent",
    model="gemini-3.8-flash",
    description=(
        "Conversational front-door agent that routes user requests "
        "to specialist sub-agents via A2A protocol."
    ),
    instruction=ROUTER_PROMPT,
    sub_agents=[data_lookup_agent, task_executor_agent],
)
```

```mermaid
graph TD
    User([User]) --> conversational_agent
    conversational_agent -->|"intent: lookup"| data_lookup_agent
    conversational_agent -->|"intent: action"| task_executor_agent
    data_lookup_agent -->|mcp_query_data| DataSource[(Data sources)]
    task_executor_agent -->|mcp_execute_action| ActionTarget[(Action targets)]
    data_lookup_agent --> conversational_agent
    task_executor_agent --> conversational_agent
    conversational_agent --> Response([Response])
```

**Prompt strategy:** The router prompt (`ROUTER_PROMPT`) lists the available specialists and their capabilities, then instructs the agent to clarify ambiguous requests before routing. This is a crucial detail -- without the clarification step, the router might misroute vague queries like "I need help with my account." The specialist prompts (`DATA_LOOKUP_PROMPT`, `TASK_EXECUTOR_PROMPT`) are tightly scoped to their domains.

**Tools:** MCP tool stubs (`mcp_query_data`, `mcp_execute_action`) on the specialist agents (imported from `src/workflows/core/tools.py`). The router agent itself has no tools -- it only routes.

**Session and memory:** `src/archetypes/conversational/app.py` wraps `root_agent` in `AdkApp(agent=root_agent)` without overriding `session_service_builder` or `memory_service_builder`. When deployed to Agent Runtime, `AdkApp.set_up()` reads `GOOGLE_CLOUD_AGENT_ENGINE_ID` and `GOOGLE_CLOUD_AGENT_ENGINE_LOCATION` and automatically wires `VertexAiSessionService` (persisting turns across requests) and `VertexAiMemoryBankService` (retaining facts across sessions), even when `GOOGLE_CLOUD_LOCATION` is set to `global` for Gemini 3.x inference. Locally, `AdkApp` falls back automatically to in-memory services.

**When to use it:** Interactive chat interfaces where user intent varies widely. The "front door" pattern works well for banking portals where users might ask account questions, request transactions, or need general help -- all through a single conversation.

---

## Verification archetype

**Files:** `src/archetypes/verification/agent.py`, `src/archetypes/verification/prompt.py`

The verification archetype is a `LoopAgent` with a single validator sub-agent that checks data against a defined set of rules. It loops until all rules pass (signalled by the sentinel `VALIDATION_PASSED`) or `max_iterations` is exhausted.

```python
root_agent = LoopAgent(
    name="verification_agent",
    description=(
        "Iteratively validate data against rules. Exits when the "
        "validator outputs VALIDATION_PASSED or after 10 iterations."
    ),
    sub_agents=[validation_agent],
    max_iterations=10,
)
```

```mermaid
graph TD
    User([User]) --> validator
    validator -->|check_field_completeness| CompleteTool[Completeness check]
    validator -->|check_format_rules| FormatTool[Format check]
    CompleteTool --> validator
    FormatTool --> validator
    validator -->|"VALIDATION_PASSED?"| Done{Done?}
    Done -->|No: suggest corrections| validator
    Done -->|Yes| Response([Response])
```

**Prompt strategy:** The `VALIDATION_PROMPT` is the most structured of all the archetype prompts. It defines five explicit validation rules (completeness, consistency, format, compliance, accuracy) and prescribes the exact output format per iteration: PASS or FAIL per rule with explanations. The sentinel `VALIDATION_PASSED` acts as the exit signal. This structured approach is essential -- without explicit rules, the validator would invent its own criteria and produce inconsistent results.

**Tools:** Two `FunctionTool` wrappers -- `check_field_completeness` (checks required fields are present and non-empty) and `check_format_rules` (validates value formats). The completeness tool implements real logic; the format tool is a placeholder. The `max_iterations=10` is set higher than the loop template's 5 because validation can require more passes when multiple fields need correction.

**When to use it:** Data quality checks, document validation, compliance verification. Any task where you have explicit rules and need iterative correction until everything passes.

---

## Evaluation test cases

Each archetype has a corresponding test suite in `src/evaluation/test_cases/`. These YAML files define input prompts with expected criteria -- minimum response length, required keywords, or forbidden phrases.

For example, the verification test cases check that a complete document triggers `VALIDATION_PASSED`, missing fields trigger `FAIL` and `COMPLETENESS`, and format errors reference `FORMAT`. The conversational tests cover routing scenarios: data lookups, task execution, ambiguous requests that need clarification, and multi-step requests that span both specialists.

These aren't unit tests in the traditional sense -- they're evaluation harness inputs that verify the agent produces reasonable outputs. See [Testing strategy](09-testing.md) for the full evaluation framework.

---

## Archetype selection guide

| Need | Archetype | Workflow pattern | Key trait |
|---|---|---|---|
| Simple data retrieval | Foundational | Sequential (single step) | One API call, one response |
| Document generation | Drafting | Sequential (two steps) | Gather then write, with review |
| Deep multi-source research | Research | Parallel + Loop | Breadth and iterative depth |
| Interactive chat routing | Conversational | LLM-routed sub-agents | Intent detection, multi-specialist |
| Data quality / compliance | Verification | Loop | Rule-based, iterative until pass |

A rough heuristic: if the task is a pipeline, start with **foundational** or **drafting**. If you need breadth, use **research**. If the user drives the conversation, use **conversational**. If you're checking rather than creating, use **verification**.

---

## Where to go next

- [Interaction patterns](06-interaction-patterns.md) covers how these archetypes get exposed to end users and services via FastAPI.
- [Workflow templates](04-workflow-templates.md) has the detailed mechanics of each ADK agent class these archetypes build on.
- [Testing strategy](09-testing.md) explains how the evaluation test cases are executed against deployed agents.
