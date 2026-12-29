# Tasks: Sessions + Memory Bank for Conversational Archetype

**Input**: Design documents from `specs/016-sessions-memory-bank/`  
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, quickstart.md ✅

**Note**: TDD is mandatory (constitution §IV). Foundational phase writes RED tests before
US1/US2 implementation. US3 (`deploy.yml` + `deploy_agent.py`) is independent and can
proceed in parallel with US1.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to
- All paths are from repository root

---

## Phase 1: Setup

No project setup required — extending existing files only.

---

## Phase 2: Foundational — TDD RED tests

**Goal**: Write failing tests that define the expected exports BEFORE any implementation.
These tests must fail (import error or assertion error) before Phase 3/Phase 5 work.

**⚠️ CRITICAL**: Run `uv run pytest tests/evaluation/test_conversational.py -v` after T001
and confirm the new test methods FAIL before proceeding to Phase 3.

- [X] T001 Add failing tests for `session_service` and `memory_service` exports to
  `tests/evaluation/test_conversational.py`. Add two methods to class
  `TestConversationalArchetypeStructure`: `test_session_service_is_in_memory_by_default` and
  `test_memory_service_is_none_by_default`. Inside each method body import locally:
  `from src.archetypes.conversational.agent import session_service, memory_service` — do NOT
  add this import at file or class level (that would cause ImportError before the export exists,
  breaking all 10+ existing passing tests). `test_session_service_is_in_memory_by_default`:
  remove `AGENT_ENGINE_ID` from env if present, then assert `isinstance(session_service,
  InMemorySessionService)`. `test_memory_service_is_none_by_default`: same env setup, assert
  `memory_service is None`. Also add `from google.adk.sessions import InMemorySessionService`
  at the test file's top-level imports (this import is safe — the class exists regardless).

- [X] T002 Create `tests/integration/test_conversational_session_service.py` with one class
  `TestConversationalSessionServiceLive`. Add `test_vertex_ai_session_service_when_agent_engine_id_set`
  that monkeypatches `os.environ["AGENT_ENGINE_ID"] = "test-id"`,
  `os.environ["GOOGLE_CLOUD_PROJECT"] = "test-project"`, reimports the module, and asserts
  `isinstance(session_service, VertexAiSessionService)`. Skip with
  `pytest.mark.skipif(not os.getenv("AGENT_ENGINE_ID"), reason="requires AGENT_ENGINE_ID")` for
  the live GCP variant.

**Checkpoint**: `uv run pytest tests/evaluation/test_conversational.py -v` shows FAILED for
new test methods (NameError or AttributeError — `session_service` not yet exported). RED confirmed.

---

## Phase 3: User Story 1 — Managed sessions in production (P1)

**Goal**: `agent.py` exports `session_service` as `VertexAiSessionService` when `AGENT_ENGINE_ID`
is set, `InMemorySessionService` otherwise.

**Independent test**: `uv run pytest tests/evaluation/test_conversational.py -v` — all tests
including new session service tests pass GREEN.

- [X] T003 [US1] Update `src/archetypes/conversational/agent.py` to export `session_service`.
  Add at top: `import os`, `from google.adk.sessions import InMemorySessionService,
  VertexAiSessionService`. Add after existing imports: read `AGENT_ENGINE_ID = os.getenv(
  "AGENT_ENGINE_ID")`, `_PROJECT = os.getenv("GOOGLE_CLOUD_PROJECT")`,
  `_LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "australia-southeast1")`. After sub-agent
  definitions and before `root_agent`: `session_service = VertexAiSessionService(project=_PROJECT,
  location=_LOCATION, agent_engine_id=AGENT_ENGINE_ID) if AGENT_ENGINE_ID else
  InMemorySessionService()`.

- [X] T004 [US1] Verify GREEN: run `uv run pytest tests/evaluation/test_conversational.py -v`
  and confirm ALL tests pass, including the two new session_service methods added in T001.

**Checkpoint**: US1 complete — `session_service` export verified, all evaluation tests GREEN.

---

## Phase 4: User Story 3 — deploy.yml wires AGENT_ENGINE_ID (P1)

**Goal**: `deploy_agent.py` accepts `--agent-engine-id`; `deploy.yml` outputs `resource_id` from
`deploy-agent` job and passes `--agent-engine-id` when `vars.AGENT_ENGINE_ID` is set.

**Independent test**: `uv run python scripts/deploy_agent.py --help | grep agent-engine-id`
returns a match; `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"` exits 0.

Note: US3 is independent of US1/US2 — different files, can run in parallel with Phase 3.

- [X] T005 [P] [US3] Update `scripts/deploy_agent.py`: add `--agent-engine-id` optional arg
  to the `argparse` parser (default `None`). Pass `agent_engine_id` through to `deploy_agent()`
  function signature. In `_build_deploy_config`, add: `if agent_engine_id: config["env_variables"]
  = {"AGENT_ENGINE_ID": agent_engine_id}`. Update `main()` to read `args.agent_engine_id` and
  pass to `deploy_agent()`.

- [X] T006 [P] [US3] Update `.github/workflows/deploy.yml`: in the `deploy-agent` job, add
  `resource_id` as an output alongside `resource_name`. In the `deploy-agent` step's `run:`,
  after extracting `resource_name`, add:
  `resource_id=$(echo "${resource_name}" | grep -oP 'reasoningEngines/\K.*')` and
  `echo "resource_id=${resource_id}" >> "$GITHUB_OUTPUT"`. Add to the job `outputs:` block:
  `resource_id: ${{ steps.deploy.outputs.resource_id }}`. For the conditional `--agent-engine-id`
  flag: add a step-level `env:` binding on the deploy step —
  `AGENT_ENGINE_ID_FLAG: ${{ vars.AGENT_ENGINE_ID != '' && format('--agent-engine-id {0}', vars.AGENT_ENGINE_ID) || '' }}`
  — then reference `$AGENT_ENGINE_ID_FLAG` in the bash `run:` command. Using `env:` rather than
  inline GHA expression keeps the shell command readable and testable locally.

- [X] T007 [US3] Validate YAML and wiring: run
  `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"` (exits 0);
  then `grep -q "resource_id" .github/workflows/deploy.yml && echo "resource_id output present"`;
  then `grep -q "agent-engine-id" .github/workflows/deploy.yml && echo "agent-engine-id wiring present"`.
  All three must succeed (SC-004, SC-005).

**Checkpoint**: US3 complete — `deploy_agent.py` has `--agent-engine-id` flag; `deploy.yml`
outputs `resource_id` and conditionally passes `--agent-engine-id`.

---

## Phase 5: User Story 2 — Cross-session memory (P2)

**Goal**: `agent.py` additionally exports `memory_service` as `VertexAiMemoryBankService` when
`AGENT_ENGINE_ID` is set, `None` otherwise.

**Independent test**: `uv run pytest tests/evaluation/test_conversational.py -v` — all tests
GREEN including `test_memory_service_is_none_by_default`.

- [X] T008 [US2] Update `src/archetypes/conversational/agent.py` to export `memory_service`.
  Add to imports: `from google.adk.memory import VertexAiMemoryBankService`. After the
  `session_service` line, add: `memory_service = VertexAiMemoryBankService(project=_PROJECT,
  location=_LOCATION, agent_engine_id=AGENT_ENGINE_ID) if AGENT_ENGINE_ID else None`.

- [X] T009 [US2] Verify GREEN: run `uv run pytest tests/evaluation/test_conversational.py -v`
  and confirm ALL tests pass, including `test_memory_service_is_none_by_default` added in T001.

**Checkpoint**: US1 + US2 + US3 complete. All three user stories independently functional.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T010 [P] Create `docs/016-sessions-memory-bank.md` using the `technical-writer:technical-writer`
  skill — must cover: (1) what this branch changes and why (managed session persistence, Memory
  Bank for APRA banking context), (2) before/after Mermaid diagram showing `InMemorySessionService`
  → `VertexAiSessionService` toggle, (3) table of files changed, (4) the two-phase AGENT_ENGINE_ID
  bootstrap, (5) verification steps from `quickstart.md`.

- [X] T011 [P] Update `docs/technical-overview/02-pattern-b-agent-engine.md`: add a new subsection
  "Session persistence" after the deploy section explaining that the conversational archetype
  exports `session_service` and `memory_service`, the `AGENT_ENGINE_ID` env var toggle, and the
  bootstrap process. Use the `technical-writer:technical-writer` skill.

- [X] T012 [P] Run full CI checks:
  `uv run ruff check .`,
  `uv run ruff format --check .`,
  `terraform fmt -check -recursive terraform/`,
  `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))"`,
  `uv run pytest tests/evaluation/test_conversational.py tests/integration/test_conversational_session_service.py -v`
  — confirm all clean and all tests pass (or skip with credential reason). Covers SC-001,
  SC-002, SC-003, SC-004, FR-005.

**Checkpoint**: All tasks complete. Ready for PR.

---

## Dependencies & Execution Order

- T001 → T003 (write RED tests, then implement US1)
- T002 → T008 (integration test skeleton exists before US2 implementation)
- T003 → T004 (implement, then verify GREEN)
- T003 → T008 (US2 extends US1 — same file, sequential)
- T005, T006 parallel with T003/T004 (different files)
- T007 → after T006
- T010, T011, T012 parallel polish — depend on T001-T009 complete

### Parallel Opportunities

```bash
# Foundational (sequential — RED tests before implementation):
T001 → T003 → T004  (evaluation test RED, then US1 impl, then verify)
T002               (integration test skeleton — independent)

# US3 (parallel with US1 — different files):
T005, T006 in parallel with T003/T004
T007 after T006

# US2 (sequential after US1 — same file):
T008 → T009

# Polish (parallel — different files):
T010, T011, T012
```

---

## Implementation Strategy

All tasks deliver as a single PR.

1. T001 + T002: Write RED tests
2. T003 + T004: US1 — session_service (GREEN)
3. T005 + T006 + T007: US3 — deploy pipeline (parallel with US1 if solo)
4. T008 + T009: US2 — memory_service (GREEN)
5. T010 + T011 + T012 (parallel): Branch docs + technical overview + CI checks

Total tasks: 12 | Estimated time: ~45 minutes
