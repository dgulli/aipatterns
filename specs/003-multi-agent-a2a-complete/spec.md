# Feature Specification: Complete multi-agent A2A workflow template

**Feature Branch**: `003-multi-agent-a2a-complete`
**Created**: 2026-04-01
**Status**: Draft
**Input**: GitHub issue #14

## Scope

Restructure `src/workflows/multi_agent/` from a minimal server-only
skeleton into a complete two-sided A2A demonstration that shows both
the server (exposed agent) and client (orchestrator consuming remote
agents).

## User Scenarios & Testing

### User Story 1 - Server agent with tools (Priority: P1)

A developer reads the server agent code and understands how to
expose an ADK agent with real tools as an A2A server.

**Independent Test**: Server agent can be started with uvicorn and
responds to A2A protocol requests. Agent card is accessible at
`/.well-known/agent-card.json`.

**Acceptance Scenarios**:

1. **Given** the server agent code, **When** started with uvicorn,
   **Then** it serves an agent card at the well-known URL.
2. **Given** the server agent has tools, **When** queried via A2A,
   **Then** it uses the tools to answer (not just bare LLM).

---

### User Story 2 - Orchestrator with RemoteA2aAgent (Priority: P1)

A developer reads the orchestrator code and understands how to
consume a remote A2A agent alongside local agents, with the LLM
deciding which to delegate to.

**Independent Test**: Orchestrator has RemoteA2aAgent in sub_agents
and a local LlmAgent. The root_agent is the orchestrator, not the
expert.

**Acceptance Scenarios**:

1. **Given** the orchestrator agent, **When** inspected, **Then**
   it has both a RemoteA2aAgent and a local LlmAgent as sub-agents.
2. **Given** the orchestrator, **When** a domain question is asked,
   **Then** it routes to the remote expert.

---

### User Story 3 - Documentation and tests (Priority: P2)

A developer reads the technical overview and integration tests and
understands the full A2A round-trip without running any code.

**Acceptance Scenarios**:

1. **Given** the workflow templates chapter, **When** reading the
   multi-agent section, **Then** both server and client are
   explained with a sequence diagram.
2. **Given** the integration tests, **When** run, **Then** they
   verify the orchestrator graph structure.

## Requirements

### Functional Requirements

- **FR-001**: Server agent MUST have at least one FunctionTool.
- **FR-002**: Orchestrator MUST use RemoteA2aAgent to connect to
  the server agent.
- **FR-003**: Orchestrator MUST have both remote and local
  sub-agents.
- **FR-004**: Template MUST include clear docstrings explaining
  how to run both sides.
- **FR-005**: Integration tests MUST verify agent graph structure.
- **FR-006**: Technical overview chapter MUST be updated with
  sequence diagram.
- **FR-007**: Server agent SHOULD include a comment documenting
  how to configure A2A authentication (bearer token in agent card).
  Full auth implementation is tracked in issue #4.
- **FR-008**: Both server_agent.py and agent.py MUST include
  running instructions in their docstrings (uvicorn + adk web).
- **FR-009**: The `port` parameter in `to_a2a()` MUST have an
  inline comment clarifying it is agent card metadata, not a
  server binding.

## Success Criteria

- **SC-001**: `server_agent.py` starts with uvicorn and serves
  agent card.
- **SC-002**: `agent.py` root_agent is an orchestrator with
  RemoteA2aAgent in sub_agents.
- **SC-003**: All existing tests pass + new tests pass.
- **SC-004**: CI pipeline stays green.
