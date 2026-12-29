# Tasks: Documentation audit — technical-overview vs codebase (024)

**Input**: Design documents from `/specs/024-docs-audit-technical-overview/`
**Prerequisites**: spec.md ✅, plan.md ✅, research.md ✅

12 findings from research phase. No data model or contracts — documentation
corrections and additions only. Tasks grouped by user story; all edits are
to independent files so most can run in parallel.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to

---

## Phase 1: Setup

**Purpose**: Read the key source files to have the exact current text in context
before editing. Prevents introducing new errors while fixing old ones.

- [x] T001 [P] Read `src/archetypes/drafting/agent.py` and `src/archetypes/conversational/agent.py` to confirm tool function names (F01, F02)
- [x] T002 [P] Read `scripts/deploy_agent.py` lines around uv export error handling to confirm the raise SystemExit text (F03)
- [x] T003 [P] Read `.github/workflows/deploy.yml` to confirm 6 job names and their order (F04, F06)
- [x] T004 [P] Read `terraform/modules/observability/main.tf` to confirm security-audit-logs sink name, filter, and destination (F08)

**Checkpoint**: Source facts confirmed — proceed to edits

---

## Phase 2: User Story 1 — Developer reads technical overview and gets accurate information (Priority: P1) 🎯 MVP

**Goal**: Fix all HIGH and MEDIUM priority stale/wrong claims so the docs reflect
the actual code.

**Independent Test**:
```bash
# Wrong tool names gone from ch05
grep "fetch_sharepoint_document\|list_sharepoint_files\|mcp_data_query" docs/technical-overview/05-archetypes.md
# Expected: no output

# Correct tool names present
grep "mcp_fetch_document\|mcp_list_files\|mcp_query_data" docs/technical-overview/05-archetypes.md
# Expected: matches in diagram and prose

# Error handling description updated in ch02
grep "raise SystemExit\|Warning.*uv export" docs/technical-overview/02-pattern-b-agent-engine.md
# Expected: raise SystemExit present, warning line gone

# Deploy job count updated in ch07
grep "six jobs\|6 jobs\|deploy-infra\|register-mcp-server\|deploy-gateway" docs/technical-overview/07-cicd-guardrails.md
# Expected: matches (six jobs description present)

# Model Armor CI scope clarified in ch07
grep "local\|security_scan.sh\|not.*CI\|CI.*not" docs/technical-overview/07-cicd-guardrails.md
# Expected: clarification language present

# Wrong test filename gone from ch09
grep "test_deploy_agent\.py" docs/technical-overview/09-testing.md
# Expected: no output

# Correct test filename present
grep "test_deploy\.py" docs/technical-overview/09-testing.md
# Expected: matches

# 3 missing contract tests documented
grep "test_deploy_config\|test_mcp_server_registration_api\|test_platform_eval" docs/technical-overview/09-testing.md
# Expected: all three present

# security-audit-logs sink documented in ch01
grep "security-audit-logs\|CreateReasoningEngine\|SetIamPolicy" docs/technical-overview/01-infrastructure.md
# Expected: matches
```

### Implementation for User Story 1

- [x] T005 [P] [US1] Fix drafting archetype tool names in `docs/technical-overview/05-archetypes.md`: change `fetch_sharepoint_document` → `mcp_fetch_document` and `list_sharepoint_files` → `mcp_list_files` in both the Mermaid diagram and the prose (F01)
- [x] T006 [US1] Fix conversational archetype tool name in `docs/technical-overview/05-archetypes.md`: change `mcp_data_query` → `mcp_query_data` in both the Mermaid diagram and the prose (F02)
- [x] T007 [P] [US1] Fix `deploy_agent.py` error handling description in `docs/technical-overview/02-pattern-b-agent-engine.md`: replace the graceful-degradation code snippet (`print(f"Warning: uv export failed...")` + `req_file.write_text("")`) with the actual `raise SystemExit(f"uv export failed for {agent_dir}: {result.stderr}")` (F03)
- [x] T008 [P] [US1] Fix deploy pipeline job count in `docs/technical-overview/07-cicd-guardrails.md`: change "three jobs" to "six jobs" and update the Mermaid diagram and prose description to name all 6: `deploy-infra`, `deploy-agent`, `register-agent`, `register-mcp-server`, `create-binding`, `deploy-gateway` (F04)
- [x] T009 [US1] Clarify Model Armor CI scope in `docs/technical-overview/07-cicd-guardrails.md`: make clear the guardrails CI job runs only `pattern_verifier.py`; the Model Armor check (`model_armor_check.py`) runs via `scripts/ci/security_scan.sh` locally, not as part of the CI `guardrails` job (F06)
- [x] T010 [US1] Fix test file name in `docs/technical-overview/09-testing.md`: change all references to `test_deploy_agent.py` to `test_deploy.py` in both the section heading and the test matrix table (F05)
- [x] T011 [US1] Document 3 missing contract tests in `docs/technical-overview/09-testing.md`: add entries for `test_deploy_config.py` (validates Agent Engine deploy config structure), `test_mcp_server_registration_api.py` (validates MCP server registration API contract), and `test_platform_eval.py` (validates platform evaluation API contract) in the contract test section and matrix table (F07)
- [x] T012 [US1] Document `security-audit-logs` third log sink in `docs/technical-overview/01-infrastructure.md`: add a row/paragraph describing the sink — filter covers `CreateReasoningEngine`, `DeleteReasoningEngine`, `SetIamPolicy`, `CreateServiceAccount` — alongside the existing `agent-engine-logs` and `agent-gateway-logs` entries (F08)

**Checkpoint**: US1 complete — all HIGH/MEDIUM stale claims fixed

---

## Phase 3: User Story 2 — Technical writer has a verified baseline (Priority: P2)

**Goal**: Add missing content so the docs are complete, and add the session services
note to make the conversational archetype description accurate.

**Independent Test**:
```bash
# 6 glossary terms present
grep -c "IAP\b\|SPIFFE\b\|VPC-SC\b\|Vertex AI Search\|Cloud Trace\|Google Search" docs/technical-overview/appendix-glossary.md
# Expected: 6 matches (one per term)

# test_integrations_auth.py documented in ch09
grep "test_integrations_auth" docs/technical-overview/09-testing.md
# Expected: match present

# Session services note in ch05
grep "VertexAiSessionService\|VertexAiMemoryBankService" docs/technical-overview/05-archetypes.md
# Expected: match present
```

### Implementation for User Story 2

- [x] T013 [P] [US2] Add 6 missing terms to `docs/technical-overview/appendix-glossary.md`: **IAP (Identity-Aware Proxy)**, **SPIFFE**, **VPC-SC (VPC Service Controls)**, **Vertex AI Search**, **Cloud Trace**, **Google Search (grounding)** — alphabetically sorted, consistent style with existing entries (F09)
- [x] T014 [P] [US2] Add `tests/unit/test_integrations_auth.py` to `docs/technical-overview/09-testing.md` unit test section: describe it as 10 tests covering all key paths in `src/integrations/auth` (added in PR #57) and add a row to the test matrix table (F10)
- [x] T015 [US2] Add undocumented integration tests to `docs/technical-overview/09-testing.md` matrix: add rows for `test_conversational_session_service.py`, `test_generic_ui.py`, `test_headless.py`, `test_sandbox_environment.py`, `test_shared_vpc_placement.py`, `test_vpc_sc_spiffe.py` (F12)
- [x] T016 [US2] Add a note to the conversational archetype section in `docs/technical-overview/05-archetypes.md` that the production deployment wires `VertexAiSessionService` and `VertexAiMemoryBankService` from `google.adk.sessions` for persistent memory on Agent Engine (F11)

**Checkpoint**: US2 complete — docs comprehensive and baseline established

---

## Phase 4: Polish & Cross-Cutting Concerns

- [x] T017 Run all verification checks below and confirm every one passes before proceeding:
  ```bash
  # SC-001: no placeholder/TODO language
  grep -r "placeholder\|TODO\|non-production" docs/technical-overview/
  # SC-002: Terraform module names in ch01 exist on disk
  grep -o '`[a-z-]*`' docs/technical-overview/01-infrastructure.md | tr -d '`' | sort -u | xargs -I{} test -d terraform/modules/{} && echo "all modules exist"
  # SC-003: function names cited in ch05 exist in src/
  grep -o "mcp_fetch_document\|mcp_list_files\|mcp_query_data\|mcp_execute_action\|check_field_completeness\|check_format_rules" docs/technical-overview/05-archetypes.md | sort -u | xargs -I{} grep -rl "{}" src/
  # SC-004: key env vars documented exist in src/
  grep -oh "AUTH_DISABLED\|AUTH_AUDIENCE\|AGENT_ENGINE_ID\|CLOUD_RUN_SERVICE_URL\|PROJECT_ID\|REGION" docs/technical-overview/ -r | awk -F: '{print $NF}' | sort -u | xargs -I{} grep -rl "{}" src/
  # SC-005: no dead chapter cross-links (spot check)
  grep -oh "\[.*\](0[0-9]-[a-z-]*\.md)" docs/technical-overview/*.md | grep -v "$(ls docs/technical-overview/*.md | xargs -I{} basename {})" || echo "all links resolve"
  # SC-006: glossary contains required terms
  grep "IAP\|SPIFFE\|VPC-SC\|Agent Gateway\|Agent Registry\|Model Armor\|Agent Observability" docs/technical-overview/appendix-glossary.md
  # Tool names correct in ch05
  grep "mcp_fetch_document\|mcp_list_files\|mcp_query_data" docs/technical-overview/05-archetypes.md
  # Deploy job count updated in ch07
  grep "six jobs\|deploy-infra\|register-mcp-server\|deploy-gateway" docs/technical-overview/07-cicd-guardrails.md
  # Test file name correct in ch09
  grep "test_deploy\.py" docs/technical-overview/09-testing.md && ! grep "test_deploy_agent\.py" docs/technical-overview/09-testing.md
  # 3 missing contract tests now documented
  grep "test_deploy_config\|test_mcp_server_registration_api\|test_platform_eval" docs/technical-overview/09-testing.md
  # security-audit-logs in ch01
  grep "security-audit-logs" docs/technical-overview/01-infrastructure.md
  # Glossary terms added
  grep "IAP\|SPIFFE\|VPC-SC\|Vertex AI Search\|Cloud Trace\|Google Search" docs/technical-overview/appendix-glossary.md
  ```
- [x] T018 Create `docs/024-docs-audit-technical-overview.md` branch doc per constitution: (1) what the branch fixes and why (reference issue #58 and #56 as motivating example), (2) before/after for each chapter using a summary table, (3) complete files-changed table, (4) all verification grep commands from above
- [x] T019 Update GitHub issue #58 checklist: tick all completed items (all chapters now audited and fixes applied)

---

## Dependencies & Execution Order

- **Phase 1 (Setup)**: T001–T004 in parallel
- **Phase 2 (US1)**: T005–T007 in parallel (different files); T008–T009 sequential (same file, ch07); T010–T011 sequential (same file, ch09); T012 independent
- **Phase 3 (US2)**: T013 independent (glossary); T014–T015 sequential (same file, ch09); T016 independent (ch05, same file as T005/T006 — must follow them)
- **Phase 4 (Polish)**: T017 after all edits; T018–T019 after T017

### Parallel Opportunities

```bash
# Phase 1 — all parallel:
T001: Read archetypes source
T002: Read deploy_agent.py
T003: Read deploy.yml
T004: Read observability main.tf

# Phase 2 — parallel where files differ:
T005 + T006: same file ch05 → sequential
T007: ch02 → parallel with T005/T006
T008 + T009: same file ch07 → sequential
T010 + T011: same file ch09 → sequential
T012: ch01 → parallel with anything

# Phase 3 — parallel where files differ:
T013: glossary → parallel with everything
T014 + T015: same file ch09 → sequential, after T010/T011
T016: ch05 → after T005/T006
```

---

## Implementation Strategy

### MVP (US1 only — fixes all misleading claims)

1. Setup: T001–T004
2. US1 edits: T005–T012
3. VALIDATE: run US1 grep checks
4. Ship MVP — readers no longer get wrong tool names, wrong error handling, wrong job count

### Full delivery

1. Setup → US1 (stale fixes) → US2 (additions) → Polish
2. Total: 19 tasks

---

## Notes

- All edits are documentation only — no src/, terraform/, or test code changes
- Use `technical-writer:technical-writer` skill for prose quality when rewriting paragraphs
- T005 and T006 both edit `05-archetypes.md` — do them sequentially in one read-edit pass
- T008 and T009 both edit `07-cicd-guardrails.md` — do them in one pass
- T010, T011, T014, T015 all edit `09-testing.md` — do them all in one pass after reading the current file
- Verification checks from the plan are the acceptance criteria — run them after every file edit
