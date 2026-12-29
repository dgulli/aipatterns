# Tasks: Complete multi-agent A2A workflow template

**Input**: Design documents from `/specs/003-multi-agent-a2a-complete/`
**Prerequisites**: plan.md, spec.md

**Tests**: Integration tests included — constitution mandates meaningful
TDD for Python code.

**Organization**: Tasks grouped by user story. US1 and US2 are P1
(code changes), US3 is P2 (docs and tests).

## Format: `[ID] [P?] [Story] Description`

**Execution Order**: Per constitution Principle IV, write tests FIRST
(Red), then implement until tests pass (Green), then refactor.

---

## Phase 1: Setup

**Purpose**: Read existing code to understand what needs to change

- [x] T001 Read current src/workflows/multi_agent/agent.py to understand existing implementation
- [x] T002 [P] Read tests/integration/test_workflows.py to understand existing A2A test structure

**Checkpoint**: Existing code understood.

---

## Phase 2: User Story 1 — Server agent with tools (Priority: P1)

**Goal**: Create server_agent.py with an LlmAgent that has real
FunctionTool capabilities, exposed via to_a2a()

**Independent Test**: Server agent module imports cleanly, has tools,
and produces an a2a_app ASGI object

### Tests for User Story 1 (write FIRST)

- [x] T003 [US1] Add integration test: server_agent module imports and has a2a_app in tests/integration/test_workflows.py
- [x] T004 [P] [US1] Add integration test: server agent's expert_agent has at least one tool in tests/integration/test_workflows.py
- [x] T005 [P] [US1] Add integration test: server agent's expert_agent uses gemini-3-flash-preview model in tests/integration/test_workflows.py

### Implementation for User Story 1

- [x] T006 [US1] Create server_agent.py with LlmAgent + FunctionTool + to_a2a() in src/workflows/multi_agent/server_agent.py
- [x] T006a [P] [US1] Add auth documentation comment in server_agent.py explaining how to configure bearer token auth via agent card, with cross-reference to issue #4 in src/workflows/multi_agent/server_agent.py
- [x] T006b [P] [US1] Add inline comment on to_a2a() port parameter clarifying it is agent card metadata not a server binding in src/workflows/multi_agent/server_agent.py

**Checkpoint**: server_agent.py exists with tools, auth docs, port clarification, and a2a_app. Tests pass.

---

## Phase 3: User Story 2 — Orchestrator with RemoteA2aAgent (Priority: P1)

**Goal**: Rewrite agent.py as an orchestrator that uses
RemoteA2aAgent to connect to the server agent + a local helper

**Independent Test**: root_agent is an LlmAgent orchestrator with
RemoteA2aAgent and local LlmAgent as sub_agents

### Tests for User Story 2 (write FIRST)

- [x] T007 [US2] Add integration test: root_agent is LlmAgent (not the old expert_agent) in tests/integration/test_workflows.py
- [x] T008 [P] [US2] Add integration test: root_agent has RemoteA2aAgent in sub_agents in tests/integration/test_workflows.py
- [x] T009 [P] [US2] Add integration test: root_agent has local LlmAgent in sub_agents in tests/integration/test_workflows.py
- [x] T010 [P] [US2] Add integration test: RemoteA2aAgent has agent_card URL configured in tests/integration/test_workflows.py

### Implementation for User Story 2

- [x] T011 [US2] Rewrite agent.py as orchestrator with RemoteA2aAgent + local_helper + routing instruction, including docstring with running instructions (prerequisites: start server first, then run orchestrator) in src/workflows/multi_agent/agent.py

**Checkpoint**: agent.py is an orchestrator. root_agent delegates to
remote and local sub-agents. All tests pass.

---

## Phase 4: User Story 3 — Documentation and tests (Priority: P2)

**Goal**: Update technical overview and verify CI stays green

- [x] T012 [US3] Update multi-agent A2A section in docs/technical-overview/04-workflow-templates.md with: both server and client architecture, sequence diagram showing HTTP round-trip, step-by-step running instructions (1. uvicorn server 2. adk web orchestrator), and auth configuration notes
- [x] T013 [P] [US3] Run full test suite and verify all 139+ tests still pass
- [x] T014 [US3] Run ruff check and ruff format on changed files
- [x] T015 [US3] Verify pattern verifier passes (gemini-3-flash-preview is in approved list)

**Checkpoint**: Documentation updated. CI green. Pattern verifier clean.

---

## Phase 5: Polish

- [x] T016 Commit changes and push to branch
- [x] T017 Create PR linking to issue #14 with acceptance criteria checklist

---

## Dependencies & Execution Order

```
Phase 1: Read existing code
    ↓
Phase 2: US1 Server agent (tests first → implement)
    ↓
Phase 3: US2 Orchestrator (tests first → implement)
    ↓
Phase 4: US3 Documentation + validation (parallel)
    ↓
Phase 5: Polish (commit + PR)
```

US1 must complete before US2 (orchestrator imports from
server_agent). US3 can start after US2.

---

## Notes

- Model: gemini-3-flash-preview (per constitution Model Currency)
- FunctionTool only accepts func= (name/desc from function metadata)
- RemoteA2aAgent requires a2a-sdk>=0.3.4 (already in deps)
- Tests are structural (no live A2A server needed)
- Existing TestMultiAgentA2AWorkflow tests will need updating since
  root_agent changes from expert_agent to orchestrator
