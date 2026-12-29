# Tasks: AI Platform & Catalog

**Input**: Design documents from `/specs/001-ai-platform-catalog/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Integration and evaluation tests included — constitution mandates meaningful TDD for Python code.

**Organization**: Tasks grouped by user story. Each story is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

**Execution Order**: Task IDs define content grouping, NOT execution
order. Per constitution Principle IV, when implementing any phase:
write tests FIRST (Red), then implement until tests pass (Green),
then refactor. Test tasks listed under "Tests for User Story X"
MUST be completed before their corresponding implementation tasks.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, dependency management, and base structure

- [x] T001 Create root pyproject.toml with uv workspace config and shared dependencies in pyproject.toml
- [x] T002 Run `uv lock` to generate uv.lock lockfile
- [x] T003 [P] Create .gitignore with exclusions for .claude/, .terraform/, __pycache__/, .venv/, secrets in .gitignore
- [x] T004 [P] Create directory structure per plan.md: terraform/modules/, terraform/environments/, src/, scripts/, tests/, docs/, .github/
- [x] T005 [P] Initialize docs/tdd.md with document skeleton (title, TOC placeholders, sections per pattern) in docs/tdd.md
- [x] T006 [P] Create scripts/ci/lint.sh with ruff check, shellcheck, terraform validate in scripts/ci/lint.sh
- [x] T007 [P] Create scripts/ci/test.sh with uv run pytest invocation in scripts/ci/test.sh

**Checkpoint**: Repository structure ready. `uv sync` works. Linting runs clean.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Terraform modules and Python utilities that ALL user stories depend on

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T008 Create Terraform networking module (PSC subnet, network attachment for Agent Engine) in terraform/modules/networking/main.tf
- [x] T009 [P] Create Terraform IAM module (service accounts, role bindings for Agent Engine, Cloud Run, Model Armor) in terraform/modules/iam/main.tf
- [x] T010 [P] Create Terraform Artifact Registry module (container image repo for MCP servers, integrations) in terraform/modules/artifact-registry/main.tf
- [x] T011 [P] Create Terraform Cloud DNS module (private zone, DNS peering for Agent Engine) in terraform/modules/cloud-dns/main.tf
- [x] T012 [P] Create Terraform observability module (Cloud Logging sinks, OpenTelemetry config) in terraform/modules/observability/main.tf
- [x] T013 Create Terraform dev environment root module wiring all foundational modules in terraform/environments/dev/main.tf
- [x] T014 [P] Create terraform/environments/dev/variables.tf and terraform/environments/dev/outputs.tf
- [x] T015 [P] Create terraform/environments/dev/terraform.tfvars.example with placeholder values
- [x] T016 [P] Create terraform/backend.tf.example with GCS backend config
- [x] T017 Create shared workflow core: session management utility in src/workflows/core/session.py
- [x] T018 [P] Create shared workflow core: API tool helpers in src/workflows/core/tools.py
- [x] T019 [P] Create RAG utility: Vertex AI Search Grounding wrapper in src/rag/vertex_ai_search.py
- [x] T020 [P] Create RAG utility: Google Search Grounding wrapper in src/rag/google_search.py
- [x] T021 Update docs/tdd.md with foundational infrastructure design (networking, IAM, DNS, observability) in docs/tdd.md

**Checkpoint**: `terraform validate` passes for dev environment. Core Python utilities importable. TDD has foundational sections.

---

## Phase 3: User Story 1 — Deploy ADK Agent to Agent Engine (Priority: P1) MVP

**Goal**: Pattern B Terraform module + agent deploy script + registration script + CI pipeline

**Independent Test**: `terraform plan` succeeds; deploy script creates a reasoning engine; registration script adds agent to Gemini Enterprise

### Tests for User Story 1 (write FIRST)

- [x] T032 [P] [US1] Create integration test: terraform validate on Pattern B module in tests/integration/test_terraform_validate.py
- [x] T033 [P] [US1] Create contract test: agent registration API request/response validation in tests/contract/test_registration_api.py

### Implementation for User Story 1

- [x] T022 [US1] Create Terraform Pattern B module: Agent Engine + PSC interface + DNS peering in terraform/modules/pattern-b-agent-engine/main.tf
- [x] T023 [P] [US1] Create terraform/modules/pattern-b-agent-engine/variables.tf with region, project, network attachment, dns config vars
- [x] T024 [P] [US1] Create terraform/modules/pattern-b-agent-engine/outputs.tf with reasoning_engine_id, endpoint_url outputs
- [x] T025 [US1] Wire Pattern B module into dev environment in terraform/environments/dev/main.tf
- [x] T026 [US1] Create agent deploy script using Vertex AI SDK deploy-from-source method in scripts/deploy_agent.py
- [x] T027 [US1] Create agent registration script using Discovery Engine REST API in scripts/register_agent.py
- [x] T028 [P] [US1] Create agent deregistration script in src/agent_registration/deregister.py
- [x] T029 [US1] Create GitHub Actions CI workflow (lint + test + terraform plan) in .github/workflows/ci.yml
- [x] T030 [US1] Create GitHub Actions deploy workflow (terraform apply + deploy agent + register) in .github/workflows/deploy.yml
- [x] T031 [US1] Update docs/tdd.md with Pattern B architecture: Agent Engine deployment, PSC networking, DNS peering, registration flow in docs/tdd.md

**Checkpoint**: Pattern B deploys an agent. Registration script adds it to Gemini Enterprise. CI pipeline runs lint + test + plan.

---

## Phase 4: User Story 5 — CI Pipeline with Guardrails (Priority: P2)

**Goal**: Automated guardrails in CI: pattern verification, Model Armor checks, agent evaluation framework

**Independent Test**: Push code with unapproved pattern → CI blocks. Push clean code → CI passes.

### Tests for User Story 5 (write FIRST)

- [x] T047 [P] [US5] Create contract test: Model Armor sanitize prompt/response API validation in tests/contract/test_model_armor_api.py
- [x] T048 [P] [US5] Create integration test: pattern verifier catches unapproved model IDs in tests/integration/test_pattern_verifier.py

### Implementation for User Story 5

- [x] T034 [US5] Create Terraform Model Armor module (template with RAI, jailbreak, malicious URI, SDP filters) in terraform/modules/model-armor/main.tf
- [x] T035 [P] [US5] Create terraform/modules/model-armor/variables.tf and outputs.tf
- [x] T036 [US5] Wire Model Armor module into dev environment in terraform/environments/dev/main.tf
- [x] T037 [US5] Create pattern verifier guardrail (checks approved patterns, model IDs, Model Armor usage) in .github/actions/guardrails/pattern_verifier.py
- [x] T038 [P] [US5] Create Model Armor CI check (sanitizes test prompts against template) in .github/actions/guardrails/model_armor_check.py
- [x] T039 [US5] Create agent evaluation framework runner in src/evaluation/runner.py
- [x] T040 [P] [US5] Create evaluation criteria module (exact match, keyword, regex, Model Armor pass) in src/evaluation/criteria.py
- [x] T041 [US5] Create sample evaluation test case YAML definitions in src/evaluation/test_cases/foundational.yaml
- [x] T042 [US5] Create scripts/run_evaluation.py CLI entrypoint for evaluation framework
- [x] T043 [US5] Create GitHub Actions evaluate workflow in .github/workflows/evaluate.yml
- [x] T044 [US5] Add guardrail steps (pattern verifier + Model Armor check) to .github/workflows/ci.yml
- [x] T045 [P] [US5] Create scripts/ci/security_scan.sh integrating Model Armor + pattern verification in scripts/ci/security_scan.sh
- [x] T046 [US5] Update docs/tdd.md with guardrails architecture: Model Armor config, pattern verification rules, evaluation framework design in docs/tdd.md

**Checkpoint**: CI pipeline includes guardrails. Model Armor sanitizes prompts. Pattern verifier blocks bad patterns. Evaluation framework runs test cases.

---

## Phase 5: User Story 2 — Connect External Data via Pattern C (Priority: P2)

**Goal**: MCP server on Cloud Run (SharePoint connector), Pattern C Terraform module, WIF for Entra ID

**Independent Test**: MCP server deploys to Cloud Run; responds to tool list and SharePoint data queries

### Tests for User Story 2 (write FIRST)

- [x] T057 [P] [US2] Create integration test: MCP server starts and responds to list_tools in tests/integration/test_mcp_connector.py

### Implementation for User Story 2

- [x] T049 [US2] Create Terraform Pattern C module: Cloud Run service + invoker IAM + VPC connector in terraform/modules/pattern-c-external/main.tf
- [x] T050 [P] [US2] Create terraform/modules/pattern-c-external/variables.tf and outputs.tf
- [x] T051 [US2] Wire Pattern C module into dev environment in terraform/environments/dev/main.tf
- [x] T052 [US2] Create SharePoint MCP server using fastmcp with streamable HTTP transport in src/connectors/sharepoint/server.py
- [x] T053 [P] [US2] Create SharePoint connector pyproject.toml with azure-identity, msgraph-sdk, fastmcp deps in src/connectors/sharepoint/pyproject.toml
- [x] T054 [P] [US2] Create SharePoint connector Dockerfile in src/connectors/sharepoint/Dockerfile
- [x] T055 [US2] Implement WIF token exchange (GCP OIDC → Entra ID → Microsoft Graph) in SharePoint MCP server in src/connectors/sharepoint/server.py
- [x] T056 [US2] Update docs/tdd.md with Pattern C architecture: MCP deployment, SharePoint WIF flow, network topology in docs/tdd.md

**Checkpoint**: SharePoint MCP server deploys to Cloud Run. Responds to MCP tool queries. WIF token exchange authenticates to Microsoft Graph.

---

## Phase 6: User Story 3 — AI Workflow Templates (Priority: P3)

**Goal**: 5 ADK workflow templates (Sequential, Loop, Parallel, Multi-Agent A2A, MCP integration) each deployable independently

**Independent Test**: Each workflow template deploys to Agent Engine and responds to test inputs

### Tests for User Story 3 (write FIRST)

- [x] T057a [P] [US3] Create integration test: Sequential workflow executes sub-agents in order in tests/integration/test_workflows.py
- [x] T057b [P] [US3] Create integration test: Parallel workflow runs sub-agents concurrently in tests/integration/test_workflows.py
- [x] T057c [P] [US3] Create integration test: Loop workflow terminates on exit condition in tests/integration/test_workflows.py
- [x] T057d [P] [US3] Create integration test: Multi-Agent A2A workflow exposes agent card and handles messages in tests/integration/test_workflows.py
- [x] T057e [P] [US3] Create integration test: MCP workflow connects to MCP server and invokes tools in tests/integration/test_workflows.py

### Implementation for User Story 3

- [x] T058 [P] [US3] Create Sequential workflow template using SequentialAgent in src/workflows/sequential/agent.py
- [x] T059 [P] [US3] Create Loop workflow template using LoopAgent with max_iterations and exit condition in src/workflows/loop/agent.py
- [x] T060 [P] [US3] Create Parallel workflow template using ParallelAgent with result aggregation in src/workflows/parallel/agent.py
- [x] T061 [P] [US3] Create Multi-Agent A2A workflow template using RemoteA2aAgent and to_a2a helper in src/workflows/multi_agent/agent.py
- [x] T061a [P] [US3] Create MCP integration workflow template using McpToolset with SseConnectionParams in src/workflows/mcp/agent.py
- [x] T062 [US3] Update docs/tdd.md with workflow template designs: agent class usage, state passing, exit conditions, A2A card structure, MCP toolset usage in docs/tdd.md

**Checkpoint**: All 5 workflow templates can be instantiated and run locally with sample tools. Each uses the correct ADK agent class.

---

## Phase 7: User Story 4 — Deploy AI Archetypes (Priority: P4)

**Goal**: 5 AI Archetypes combining prompts + tools + workflows, each deployable and registerable in Gemini Enterprise

**Independent Test**: Each archetype deploys to Agent Engine, registers in Gemini Enterprise, and produces domain-appropriate output for test inputs

### Tests for User Story 4 (write FIRST)

- [x] T080 [P] [US4] Create evaluation test: Foundational archetype responds to API queries in tests/evaluation/test_foundational.py
- [x] T081 [P] [US4] Create evaluation test: Research archetype produces grounded summaries in tests/evaluation/test_research.py
- [x] T082 [P] [US4] Create evaluation test: Drafting archetype synthesizes documents in tests/evaluation/test_drafting.py
- [x] T083 [P] [US4] Create evaluation test: Conversational archetype routes to sub-agents in tests/evaluation/test_conversational.py
- [x] T084 [P] [US4] Create evaluation test: Verification archetype iterates until validation passes in tests/evaluation/test_verification.py

### Implementation for User Story 4

- [x] T063 [P] [US4] Create Foundational archetype: Sequential workflow + API GET tools + instruction prompt in src/archetypes/foundational/agent.py
- [x] T064 [P] [US4] Create src/archetypes/foundational/prompt.py with foundational instruction prompt
- [x] T065 [P] [US4] Create src/archetypes/foundational/pyproject.toml with archetype-specific deps
- [x] T066 [P] [US4] Create Drafting archetype: Sequential workflow + SharePoint MCP connector + drafting prompt in src/archetypes/drafting/agent.py
- [x] T067 [P] [US4] Create src/archetypes/drafting/prompt.py with document synthesis prompt
- [x] T068 [P] [US4] Create src/archetypes/drafting/pyproject.toml
- [x] T069 [P] [US4] Create Research archetype: Parallel + Loop workflows + Vertex AI Search + Google Search grounding in src/archetypes/research/agent.py
- [x] T070 [P] [US4] Create src/archetypes/research/prompt.py with research analysis prompt
- [x] T071 [P] [US4] Create src/archetypes/research/pyproject.toml
- [x] T072 [P] [US4] Create Conversational archetype: Multi-Agent A2A orchestrator + MCP tools + routing prompt in src/archetypes/conversational/agent.py
- [x] T073 [P] [US4] Create src/archetypes/conversational/prompt.py with routing/orchestration prompt
- [x] T074 [P] [US4] Create src/archetypes/conversational/pyproject.toml
- [x] T075 [P] [US4] Create Verification archetype: Loop workflow + OCR tools + API GET + validation prompt in src/archetypes/verification/agent.py
- [x] T076 [P] [US4] Create src/archetypes/verification/prompt.py with iterative validation prompt
- [x] T077 [P] [US4] Create src/archetypes/verification/pyproject.toml
- [x] T078 [US4] Create evaluation test case YAMLs for each archetype in src/evaluation/test_cases/{drafting,research,conversational,verification}.yaml
- [x] T079 [US4] Update docs/tdd.md with archetype designs: prompt strategies, tool combinations, workflow patterns, deployment config in docs/tdd.md

**Checkpoint**: All 5 archetypes deploy independently. Each produces domain-appropriate output. Evaluation tests validate real agent behavior.

---

## Phase 8: User Story 6 — Interact with Agents as Tools (Priority: P3)

**Goal**: Generic UI (user-present) and Headless (service-to-agent) interaction patterns

**Independent Test**: Generic UI creates session, sends query, gets response. Headless handles sync + async agent calls.

### Implementation for User Story 6

- [x] T085 [P] [US6] Create Generic UI FastAPI app with ADK session/artifact management in src/integrations/generic_ui/app.py
- [x] T086 [P] [US6] Create src/integrations/generic_ui/pyproject.toml with fastapi, google-cloud-aiplatform deps
- [x] T087 [P] [US6] Create src/integrations/generic_ui/Dockerfile
- [x] T088 [P] [US6] Create Headless interaction handler (Cloud Run function, sync + async response support) in src/integrations/headless/handler.py
- [x] T089 [P] [US6] Create src/integrations/headless/pyproject.toml
- [x] T090 [P] [US6] Create src/integrations/headless/Dockerfile
- [x] T091 [US6] Update docs/tdd.md with interaction pattern designs: session lifecycle, artifact management, async callback flow in docs/tdd.md

**Checkpoint**: Generic UI and Headless patterns deploy to Cloud Run. Both can interact with a deployed Agent Engine agent.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, deployment scripts, final integration

- [x] T092 [P] Create scripts/ci/deploy.sh orchestrating terraform apply + agent deploy + register in scripts/ci/deploy.sh
- [x] T093 [P] Create scripts/ci/register.sh for standalone agent registration in scripts/ci/register.sh
- [x] T094 Finalize docs/tdd.md: review all sections, add cross-references, ensure completeness in docs/tdd.md
- [x] T095 [P] Create terraform/environments/staging/ mirroring dev structure for staging environment
- [x] T096 Run full CI pipeline end-to-end: lint → test → security → plan → validate all green
- [ ] T097 Run quickstart.md validation: execute all quickstart steps and verify they work (requires GCP auth + terraform)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **US1: Pattern B (Phase 3)**: Depends on Foundational — MVP target
- **US5: Guardrails (Phase 4)**: Depends on Foundational; can run in parallel with US1
- **US2: Pattern C (Phase 5)**: Depends on Foundational; can run in parallel with US1/US5
- **US3: Workflows (Phase 6)**: Depends on Foundational; can run in parallel with US1/US2/US5
- **US4: Archetypes (Phase 7)**: Depends on US1 (Pattern B for deployment) + US3 (workflow templates) + US2 (MCP for Drafting/Conversational)
- **US6: Integrations (Phase 8)**: Depends on US1 (Pattern B for agent endpoint)
- **Polish (Phase 9)**: Depends on all user stories

### User Story Dependencies

```
Phase 1: Setup
    ↓
Phase 2: Foundational
    ↓
    ├── Phase 3: US1 Pattern B (P1) ──────────────┐
    ├── Phase 4: US5 Guardrails (P2) [parallel]    │
    ├── Phase 5: US2 Pattern C (P2) [parallel]     │
    └── Phase 6: US3 Workflows (P3) [parallel]     │
                                                    ↓
                                    Phase 7: US4 Archetypes (P4)
                                    Phase 8: US6 Integrations (P3)
                                                    ↓
                                    Phase 9: Polish
```

### Within Each User Story

- TDD section in docs/tdd.md before or alongside implementation
- Models/utilities before services
- Terraform modules before deploy scripts
- Core implementation before integration
- Tests validate real behavior (not mocks)

### Parallel Opportunities

- **Phase 1**: T003, T004, T005, T006, T007 all parallel
- **Phase 2**: T009-T012 all parallel; T017-T020 all parallel
- **Phase 3**: T023, T024 parallel; T028 parallel with T026-T027
- **Phase 4**: T035, T038, T040, T045, T047, T048 parallel
- **Phase 5**: T050, T053, T054 parallel
- **Phase 6**: T058-T061 ALL parallel (different files, no deps)
- **Phase 7**: ALL archetype tasks parallel (T063-T077 touch different dirs)
- **Phase 8**: ALL tasks parallel (T085-T090 touch different dirs)

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: US1 — Pattern B + deploy + register + CI
4. **STOP and VALIDATE**: Agent deploys and registers in Gemini Enterprise
5. Demonstrate end-to-end flow

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. US1 (Pattern B) → MVP: Agent deploys + registers
3. US5 (Guardrails) → Safe: CI blocks bad patterns
4. US2 (Pattern C) → Connected: External data via MCP
5. US3 (Workflows) → Building blocks ready
6. US4 (Archetypes) → Full catalog: 5 archetypes deployed
7. US6 (Integrations) → Extended: UI + headless patterns
8. Polish → Production-ready

### Parallel Team Strategy

After Foundational is done:
- Developer A: US1 (Pattern B + deploy)
- Developer B: US5 (Guardrails) + US2 (Pattern C)
- Developer C: US3 (Workflows)
- Then converge on US4 (Archetypes) which needs all three

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Every user story independently completable and testable
- docs/tdd.md MUST be updated in every phase (constitution requirement)
- Use `uv sync` / `uv run` everywhere — no pip, no requirements.txt
- Agent Engine deploy uses `uv export --format requirements-txt` at deploy time
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
