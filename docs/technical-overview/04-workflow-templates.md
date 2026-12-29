# Workflow templates

## What you'll learn

- The five workflow templates in AIPatterns and when to reach for each one
- How ADK's built-in agent classes (`SequentialAgent`, `LoopAgent`, `ParallelAgent`) replace hand-rolled orchestration
- How `output_key` and curly-brace interpolation wire data between sub-agents
- The shared core utilities for session management and API tooling
- Why we lean on ADK primitives instead of writing our own control flow

---

## The idea behind templates

Every agentic system eventually needs to answer the same question: "In what order do these agents run, and how do they share data?" You could write custom Python to orchestrate that, but Google ADK already ships agent classes that handle sequencing, looping, parallelism, and inter-agent communication. The workflow templates in `src/workflows/` are thin, opinionated wrappers around those classes -- each one demonstrates a single orchestration pattern you can copy into your own archetype.

Think of them as the control-flow layer of the catalog. The [archetypes](05-archetypes.md) compose these templates with domain-specific prompts and tools. The templates themselves stay deliberately simple so you can read them in under a minute.

---

## Sequential workflow

**File:** `src/workflows/sequential/agent.py`

The sequential workflow is the "hello world" of agent orchestration. Two or more sub-agents run in strict order. Each one writes its output into session state via `output_key`, and the next agent reads it with curly-brace interpolation.

```python
summarizer = LlmAgent(
    name="summarizer",
    model="gemini-3.8-flash",
    instruction=(
        "Summarize the user's request into three concise bullet points. "
        "Output only the bullet-point summary."
    ),
    output_key="summary",
)

action_planner = LlmAgent(
    name="action_planner",
    model="gemini-3.8-flash",
    instruction=(
        "Given the following summary:\n{summary}\n\n"
        "Produce a numbered action plan with concrete next steps."
    ),
    output_key="action_plan",
)

root_agent = SequentialAgent(
    name="sequential_workflow",
    description="Two-stage pipeline: summarize then plan.",
    sub_agents=[summarizer, action_planner],
)
```

The `SequentialAgent` class does exactly what you'd expect -- it runs `sub_agents` from left to right. No callbacks, no state machines. The `output_key="summary"` on the summarizer means its output text gets stashed in session state under the key `summary`. Then `action_planner` can reference `{summary}` in its instruction, and ADK substitutes the value at runtime.

```mermaid
graph LR
    User([User]) --> summarizer
    summarizer -->|output_key: summary| action_planner
    action_planner -->|output_key: action_plan| Response([Response])
```

**Why `SequentialAgent` over custom code?** Because ADK handles session state propagation, error boundaries, and the event loop for you. Writing `agent_a(); agent_b()` in plain Python sounds easy until you need streaming, state persistence, and retry logic. `SequentialAgent` gives you all of that for free.

---

## Loop workflow

**File:** `src/workflows/loop/agent.py`

The loop workflow handles iterative refinement -- the kind of task where you draft something, review it, and keep going until it's good enough. ADK's `LoopAgent` runs its sub-agents repeatedly until one of them calls the built-in `exit_loop` tool or `max_iterations` is reached.

```python
drafter = LlmAgent(
    name="drafter",
    model="gemini-3.8-flash",
    instruction=(
        "Write or revise a short paragraph about the user's topic. "
        "If reviewer feedback exists, incorporate it:\n{feedback}"
    ),
    output_key="current_draft",
)

reviewer = LlmAgent(
    name="reviewer",
    model="gemini-3.8-flash",
    instruction=(
        "Review this draft:\n{current_draft}\n\n"
        "If it is clear, concise, and accurate, call the exit_loop tool "
        "to finish. Otherwise provide brief feedback for improvement."
    ),
    tools=[exit_loop],
    output_key="feedback",
)

root_agent = LoopAgent(
    name="loop_workflow",
    description="Iteratively drafts and reviews content until quality is acceptable.",
    sub_agents=[drafter, reviewer],
    max_iterations=5,
)
```

Each iteration runs drafter then reviewer (in order, because `LoopAgent` treats its sub-agents as a sequential chain per iteration). The reviewer either calls `exit_loop` to break out or writes feedback that the drafter picks up on the next pass.

```mermaid
graph TD
    User([User]) --> drafter
    drafter -->|output_key: current_draft| reviewer
    reviewer -->|"exit_loop?"| Done{Done?}
    Done -->|No: output_key: feedback| drafter
    Done -->|Yes| Response([Response])
```

**Why `LoopAgent` over recursion?** Two reasons. First, `max_iterations` gives you a hard safety net -- no runaway loops. Second, the loop state (iteration count, accumulated session state) is managed by the framework, which means it survives across streaming chunks and can be inspected for debugging. Rolling your own recursive agent call loses both guarantees.

---

## Parallel workflow

**File:** `src/workflows/parallel/agent.py`

When you have independent tasks that don't depend on each other, run them at the same time. The parallel workflow fans out three analyst agents concurrently, then funnels their results into a single aggregator.

```python
parallel_research = ParallelAgent(
    name="parallel_research",
    description="Runs three analysis streams concurrently.",
    sub_agents=[pros_agent, cons_agent, trends_agent],
)

aggregator = LlmAgent(
    name="aggregator",
    model="gemini-3.8-flash",
    instruction=(
        "Combine the following research into a single executive summary:\n\n"
        "**Pros:**\n{pros}\n\n"
        "**Cons:**\n{cons}\n\n"
        "**Trends:**\n{trends}"
    ),
    output_key="executive_summary",
)

root_agent = SequentialAgent(
    name="parallel_workflow",
    description="Fan-out parallel research followed by aggregation.",
    sub_agents=[parallel_research, aggregator],
)
```

Notice the trick: the root agent is a `SequentialAgent` that wraps the `ParallelAgent` as its first step and the aggregator as its second. This is a common ADK pattern -- compose agent types to build richer graphs. Each parallel sub-agent writes to its own `output_key` (`pros`, `cons`, `trends`), and the aggregator reads all three.

```mermaid
graph TD
    User([User]) --> parallel_research
    subgraph parallel_research [ParallelAgent]
        pros_analyst
        cons_analyst
        trends_analyst
    end
    pros_analyst -->|output_key: pros| aggregator
    cons_analyst -->|output_key: cons| aggregator
    trends_analyst -->|output_key: trends| aggregator
    aggregator -->|output_key: executive_summary| Response([Response])
```

---

## Multi-agent (A2A) workflow

**Files:** `src/workflows/multi_agent/server_agent.py` (server) and `src/workflows/multi_agent/agent.py` (orchestrator)

The multi-agent template goes beyond in-process composition. It splits agents across network boundaries using the Agent-to-Agent (A2A) protocol -- one agent runs as an HTTP service, and another consumes it over the wire using `RemoteA2aAgent`. This is a two-file template because it demonstrates both sides of the protocol.

The server side lives in `server_agent.py`. It defines an `LlmAgent` with real tools (`lookup_knowledge` and `summarize_text`), then wraps it as an ASGI app via `to_a2a()`:

```python
expert_agent = LlmAgent(
    name="expert_agent",
    model="gemini-3.8-flash",
    instruction=(
        "You are a domain expert with access to a knowledge "
        "base and text summarization tools."
    ),
    description="Domain expert with knowledge lookup and summarization.",
    tools=[knowledge_tool, summary_tool],
)

# port is agent card metadata, NOT a server binding.
# Serve with: uvicorn ...server_agent:a2a_app --port 8001
a2a_app = to_a2a(agent=expert_agent, port=8001)
```

The `to_a2a()` helper auto-generates an [agent card](https://a2a-protocol.org/latest/specification/agent-card/) at `/.well-known/agent-card.json` describing the agent's capabilities. One important detail: the `port=8001` parameter is metadata embedded in the card, not a server binding. You still need `uvicorn` to actually start listening.

The client side lives in `agent.py`. It's an orchestrator that delegates to two sub-agents -- one remote (via A2A) and one local:

```python
remote_expert = RemoteA2aAgent(
    name="remote_expert",
    description=(
        "Domain expert with knowledge lookup and text "
        "summarization. Use for factual questions."
    ),
    agent_card="http://localhost:8001/.well-known/agent-card.json",
)

local_helper = LlmAgent(
    name="local_helper",
    model="gemini-3.8-flash",
    instruction=(
        "You handle simple, conversational queries that do not "
        "require specialized tools or domain expertise."
    ),
    description="General-purpose assistant for simple queries.",
)

root_agent = LlmAgent(
    name="multi_agent_orchestrator",
    model="gemini-3.8-flash",
    instruction=(
        "Route domain-specific questions to remote_expert. "
        "Handle simple queries with local_helper. "
        "Always delegate — do not answer directly."
    ),
    description="Routes queries to a remote A2A expert or a local helper.",
    sub_agents=[remote_expert, local_helper],
)
```

The orchestrator LLM reads each sub-agent's `description` and decides where to route each query. Domain-specific questions go to `remote_expert` (which makes an HTTP call to the A2A server), while simple queries stay with `local_helper`.

```mermaid
sequenceDiagram
    participant User
    participant Orch as Orchestrator
    participant Remote as RemoteA2aAgent
    participant Server as A2A Server
    participant Expert as expert_agent
    participant Tool as lookup_knowledge

    User->>Orch: "What do you know about PSC?"
    Orch->>Orch: LLM routes to remote_expert
    Orch->>Remote: delegate query
    Remote->>Server: HTTP POST (A2A protocol)
    Server->>Expert: execute query
    Expert->>Tool: lookup_knowledge("PSC")
    Tool-->>Expert: knowledge base result
    Expert-->>Server: response
    Server-->>Remote: HTTP response
    Remote-->>Orch: result
    Orch-->>User: "PSC is..."
```

To run this locally, start the server in one terminal and the orchestrator in another:

```bash
# Terminal 1: start the A2A server
uvicorn src.workflows.multi_agent.server_agent:a2a_app --port 8001

# Terminal 2: run the orchestrator (requires server running)
adk web src.workflows.multi_agent.agent
```

The A2A protocol supports authentication via agent cards and bearer tokens, but this template does not configure auth. For production cross-service communication, add auth middleware to the ASGI app. The A2A authentication hardening plan tracks this work.

**Why A2A over `sub_agents`?** If all your agents live in the same Python process, `sub_agents` is simpler and faster -- no HTTP overhead, no serialization. Reach for A2A when agents cross team boundaries, run in different runtimes (Java, Go, TypeScript), or need independent scaling and deployment. The A2A protocol is language-agnostic and built on standard HTTP, so it works across any stack that implements the [A2A specification](https://a2a-protocol.org/latest/).

---

## MCP workflow

**File:** `src/workflows/mcp/agent.py`

The MCP (Model Context Protocol) workflow connects an agent to external tool servers. Instead of defining tools in Python, the agent discovers them at runtime from a remote MCP server over Server-Sent Events.

```python
mcp_toolset = McpToolset(
    connection_params=SseConnectionParams(
        url="http://localhost:3000/sse",
    ),
)

root_agent = LlmAgent(
    name="mcp_workflow",
    model="gemini-3.8-flash",
    instruction=(
        "You are a helpful assistant with access to tools provided by a "
        "remote MCP server. Use the available tools to answer the user's "
        "questions. If a tool call fails, explain the error clearly."
    ),
    tools=[mcp_toolset],
)
```

The `McpToolset` is passed directly into `tools=[]` just like any other tool. ADK handles the SSE connection, tool discovery, and invocation marshalling. For a deeper dive on MCP integration, see [Pattern C: external interactions via MCP](03-pattern-c-mcp.md).

```mermaid
graph LR
    User([User]) --> mcp_workflow
    mcp_workflow -->|SSE| MCPServer[MCP tool server]
    MCPServer -->|tool results| mcp_workflow
    mcp_workflow --> Response([Response])
```

---

## Core utilities

### Session management (`src/workflows/core/session.py`)

The `get_or_create_session()` function wraps the Vertex AI Agent Engine session API with a simple get-or-create pattern. Pass an existing `session_id` and it tries to retrieve it; if that fails, it creates a new one and marks the state as `"fallback_new"`. The `query_agent()` function sends a message and collects the streaming response into a single string.

These helpers are intentionally thin. They exist so that integration layers (see [Interaction patterns](06-interaction-patterns.md)) don't repeat the same Vertex AI client boilerplate.

### API tools (`src/workflows/core/tools.py`)

The `create_api_get_tool()` factory builds an ADK `FunctionTool` wrapping an async `httpx` GET request. You pass a `base_url` and get back a tool the agent can call with any endpoint path and query params. ADK derives the tool name and description from the inner function's `__name__` and docstring -- no extra configuration needed.

---

## Choosing a template

| Pattern | ADK class | Data flow | Exit condition | Use when |
|---|---|---|---|---|
| Sequential | `SequentialAgent` | `output_key` chain | Runs to completion | Pipelines, staged analysis |
| Loop | `LoopAgent` | `output_key` + `exit_loop` tool | `exit_loop` or `max_iterations` | Iterative refinement, polling |
| Parallel | `ParallelAgent` + `SequentialAgent` | Multiple `output_key`s merged | All branches complete | Independent research, fan-out |
| Multi-agent | `LlmAgent` + `to_a2a` | HTTP (A2A protocol) | Per-request | Cross-service, cross-language |
| MCP | `LlmAgent` + `McpToolset` | SSE tool calls | Per-request | External tool servers |

---

## Where to go next

- [AI archetypes](05-archetypes.md) shows how these templates are composed with domain prompts and tools into production-ready agent configurations.
- [Pattern B: deploying agents](02-pattern-b-agent-engine.md) covers how any of these workflows get deployed to Vertex AI Agent Engine.
- [Pattern C: external interactions via MCP](03-pattern-c-mcp.md) goes deeper on the MCP protocol and SSE connection lifecycle.

## Google Cloud references

- [ADK overview](https://cloud.google.com/agent-builder/agent-development-kit/overview) — Agent Development Kit framework
- [ADK agents documentation](https://google.github.io/adk-docs/agents/) — LlmAgent, SequentialAgent, LoopAgent, ParallelAgent
- [Sequential agents](https://google.github.io/adk-docs/agents/workflow-agents/sequential-agents/) — ordered sub-agent execution
- [Loop agents](https://google.github.io/adk-docs/agents/workflow-agents/loop-agents/) — iterative refinement patterns
- [Parallel agents](https://google.github.io/adk-docs/agents/workflow-agents/parallel-agents/) — concurrent fan-out execution
- [Choose agentic design patterns](https://cloud.google.com/architecture/choose-design-pattern-agentic-ai-system) — sequential, parallel, loop, and coordinator patterns
- [A2A protocol](https://a2a-protocol.org/latest/) — Agent-to-Agent communication standard
