# Tasks: TDD Architecture Detail Expansion

**Input**: Design documents from `/specs/002-tdd-architecture-detail/`
**Prerequisites**: plan.md, spec.md

**Tests**: Not applicable — this is a documentation-only task. Validation
is that the TDD reads correctly and all mermaid diagrams render.

**Organization**: Tasks grouped by user story (TDD section). Each section
is independently writable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different sections, no dependencies)
- **[Story]**: Which user story / TDD section this task belongs to

---

## Phase 1: Setup (Research)

**Purpose**: Read all source files needed to write the detailed sections

- [x] T001 Read all CI/CD source files: .github/workflows/ci.yml, deploy.yml, evaluate.yml, .github/actions/guardrails/pattern_verifier.py, model_armor_check.py, scripts/ci/*.sh
- [x] T002 [P] Read all workflow template source files: src/workflows/sequential/agent.py, loop/agent.py, parallel/agent.py, multi_agent/agent.py, mcp/agent.py, core/session.py, core/tools.py
- [x] T003 [P] Read all archetype source files: src/archetypes/*/agent.py (5), src/archetypes/*/prompt.py (5), src/evaluation/test_cases/*.yaml (5)
- [x] T004 [P] Read all interaction pattern source files: src/integrations/generic_ui/app.py, headless/handler.py, common.py, */Dockerfile
- [x] T005 [P] Read all test source files: tests/contract/*.py, tests/integration/*.py, tests/evaluation/*.py, tests/unit/*.py

**Checkpoint**: All source files read, architecture understood.

---

## Phase 2: User Story 1 — CI/CD Guardrails Section (Priority: P1)

**Goal**: Rewrite TDD section 6 (line 740) with full architecture detail

- [x] T006 [US1] Expand CI/CD Guardrails section with detailed ci.yml job graph (lint → guardrails → test → terraform), showing each step, dependencies, and what each checks in docs/tdd.md
- [x] T007 [P] [US1] Add detailed deploy.yml architecture: 3-job sequence (infra → agent → register), manual trigger inputs, conditional secret checks in docs/tdd.md
- [x] T008 [P] [US1] Add detailed evaluate.yml architecture: manual trigger, YAML test case loading, criteria evaluation flow in docs/tdd.md
- [x] T009 [US1] Add pattern_verifier.py code-level explanation: AST walking, approved model set, secret detection patterns, exit codes in docs/tdd.md
- [x] T010 [P] [US1] Add model_armor_check.py code-level explanation: config loading, test prompt set, sanitization call, pass/fail logic in docs/tdd.md
- [x] T011 [US1] Add evaluation framework architecture: runner.py → criteria.py → YAML test cases data flow with mermaid diagram in docs/tdd.md
- [x] T012 [US1] Add CI scripts ↔ GitHub Actions mapping table showing scripts/ci/*.sh and which workflow step uses each in docs/tdd.md

**Checkpoint**: A reader can understand the full CI/CD system from the TDD.

---

## Phase 3: User Story 2 — Workflow Templates Section (Priority: P1)

**Goal**: Rewrite TDD section 7 (line 832) with full architecture detail

- [x] T013 [US2] Expand Sequential workflow with detailed agent graph: sub-agent names, output_key wiring, model config, data flow between summarizer → planner in docs/tdd.md
- [x] T014 [P] [US2] Expand Parallel workflow with detailed fan-out/gather pattern: 3 concurrent sub-agents, output_key per analyst, aggregator consuming all keys in docs/tdd.md
- [x] T015 [P] [US2] Expand Loop workflow with detailed iteration logic: max_iterations=5, drafter → reviewer cycle, exit_loop tool, escalate=True mechanism in docs/tdd.md
- [x] T016 [P] [US2] Expand Multi-Agent A2A workflow with to_a2a() wrapping: agent card structure, HTTP server setup, port config, how clients connect in docs/tdd.md
- [x] T017 [P] [US2] Expand MCP Integration workflow with McpToolset detail: SseConnectionParams, tool discovery via list_tools, automatic BaseTool conversion in docs/tdd.md
- [x] T018 [US2] Add Core Utilities architecture: session.py get_or_create_session flow (with fallback_new state), tools.py create_api_get_tool pattern in docs/tdd.md
- [x] T019 [US2] Add design decision rationale: why SequentialAgent over custom orchestration, why LoopAgent over recursive calls, why to_a2a over raw HTTP in docs/tdd.md

**Checkpoint**: A developer can select and understand any workflow template from the TDD alone.

---

## Phase 4: User Story 3 — AI Archetypes Section (Priority: P1)

**Goal**: Rewrite TDD section 8 (line 909) with full architecture detail

- [x] T020 [US3] Expand Foundational archetype: full agent graph showing SequentialAgent → LlmAgent → api_get tool, prompt strategy detail, deployment config in docs/tdd.md
- [x] T021 [P] [US3] Expand Drafting archetype: Sequential drafter→reviewer flow, SharePoint MCP tool stubs, prompt strategy for document synthesis in docs/tdd.md
- [x] T022 [P] [US3] Expand Research archetype: Parallel(vertex_search + google_search) → Loop(synthesis) architecture, grounding tool integration, iterative refinement logic in docs/tdd.md
- [x] T023 [P] [US3] Expand Conversational archetype: LlmAgent router with sub_agents, data_lookup and task_executor specialists, MCP tool delegation, A2A routing in docs/tdd.md
- [x] T024 [P] [US3] Expand Verification archetype: LoopAgent max_iterations=10, completeness_tool + format_tool validation, VALIDATION_PASSED exit keyword in docs/tdd.md
- [x] T025 [US3] Add evaluation test case mapping: which YAML test cases validate which archetype, what criteria are applied, example test case walkthrough in docs/tdd.md
- [x] T026 [US3] Add archetype selection guide: decision matrix for when to use each archetype based on use case characteristics in docs/tdd.md

**Checkpoint**: A reader can explain any archetype's full architecture from the TDD.

---

## Phase 5: User Story 4 — Interaction Patterns Section (Priority: P2)

**Goal**: Rewrite TDD section 9 (line 993) with full architecture detail

- [x] T027 [US4] Expand Generic UI section: all 4 FastAPI endpoints with request/response shapes, session lifecycle diagram, auth dependency chain, async background task flow in docs/tdd.md
- [x] T028 [P] [US4] Expand Headless section: invoke + result endpoints, handle_request() sync vs async paths, task_store lifecycle, service identity vs user identity in docs/tdd.md
- [x] T029 [US4] Add common.py architecture: lazy env var pattern, get_client() caching, agent_resource_name() construction, why lazy loading over module-level in docs/tdd.md
- [x] T030 [P] [US4] Add Docker deployment detail: Dockerfile patterns, uv install approach, uvicorn config, port 8080 convention in docs/tdd.md

**Checkpoint**: A developer can build a new integration pattern from the TDD.

---

## Phase 6: User Story 5 — Security Controls Section (Priority: P2)

**Goal**: Rewrite TDD section 10 (line 1077) with full architecture detail

- [x] T031 [US5] Expand security section with defence-in-depth diagram: network layer (PSC), identity layer (IAM/WIF), runtime layer (Model Armor), CI layer (guardrails) in docs/tdd.md
- [x] T032 [P] [US5] Add threat-to-control mapping table: what each control protects against, where it's enforced, severity in docs/tdd.md
- [x] T033 [US5] Add end-to-end auth chain diagram: user → Generic UI bearer → Agent Engine SA → MCP server invoker → WIF → Entra ID → SharePoint ACL in docs/tdd.md

**Checkpoint**: A security reviewer understands every control from the TDD.

---

## Phase 7: User Story 6 — Data Flow + Testing Section (Priority: P2)

**Goal**: Rewrite TDD sections 11-12 (lines 1115, 1147) with full detail

- [x] T034 [US6] Expand data flow with detailed query trace: user input → auth check → session create → Model Armor sanitize prompt → Gemini model → tool call → tool response → Model Armor sanitize response → user response, with logging touchpoints in docs/tdd.md
- [x] T035 [P] [US6] Add registration data flow: terraform outputs → deploy_agent.py → reasoning_engine_id → register_agent.py → Discovery Engine → Gemini Enterprise, showing exact data passed at each step in docs/tdd.md
- [x] T036 [US6] Expand testing strategy with per-file test coverage table: each test file, what production module it covers, what failure it catches, whether it needs GCP credentials in docs/tdd.md
- [x] T037 [P] [US6] Add test-to-module coverage matrix: rows = production modules, columns = test layers (contract/unit/integration/evaluation), cells = test file names in docs/tdd.md

**Checkpoint**: A QA engineer understands the full testing strategy from the TDD.

---

## Phase 8: Polish

**Purpose**: Final review, cross-references, line count validation

- [x] T038 Review all new sections for consistency: same heading depth, same level of detail, no placeholder text remaining in docs/tdd.md
- [x] T039 [P] Update Table of Contents if any new subsections were added in docs/tdd.md
- [x] T040 Verify TDD exceeds 1500 lines (SC-003) and every section has at least one mermaid diagram (SC-002)

---

## Dependencies & Execution Order

```
Phase 1: Read source files (all parallel)
    ↓
Phase 2: CI/CD (US1) ──┐
Phase 3: Workflows (US2) ──┤ ALL PARALLEL
Phase 4: Archetypes (US3) ──┤ (different sections, no overlap)
Phase 5: Interactions (US4) ──┤
Phase 6: Security (US5) ──┤
Phase 7: Data Flow + Testing (US6) ──┘
    ↓
Phase 8: Polish
```

All user story phases can run in parallel — they edit different
sections of the same file with no overlap.

---

## Notes

- Single file updated: `docs/tdd.md`
- All tasks are documentation — no code changes
- Mermaid diagrams must render on GitHub
- Line length in markdown: wrap at ~70 chars for readability
- Read source files BEFORE writing sections (Phase 1 is blocking)
