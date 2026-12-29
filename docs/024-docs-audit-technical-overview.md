# Branch: 024-docs-audit-technical-overview

**Issue**: item #58 — Audit docs/technical-overview/ against codebase
**Motivating example**: `auth.py` was previously described as a placeholder when it was already a real OIDC verifier (fixed in branch `023-fix-interaction-patterns-auth-docs`).

## What this branch fixes

A systematic audit of all 11 chapters, the README, and the glossary in `docs/technical-overview/` against the actual codebase. Every concrete claim — function names, module paths, environment variables, Terraform module counts, service names, example commands — was verified by reading the referenced source file.

12 findings were identified (F01–F12). All were resolved on this branch.

---

## Findings summary by chapter

| Chapter | Finding | Severity | Summary |
|---------|---------|----------|---------|
| 00 Introduction | — | — | All claims verified correct; no changes needed |
| 01 Infrastructure | F08 | MEDIUM | `security-audit-logs` third log sink was undocumented |
| 02 Pattern B | F03 | HIGH | `deploy_agent.py` error handling shown as graceful degradation; actual code is `raise SystemExit` |
| 03 Pattern C | — | — | All claims verified correct; no changes needed |
| 04 Workflow Templates | — | — | All claims verified correct; no changes needed |
| 05 Archetypes | F01 | HIGH | Drafting tool names wrong: `fetch_sharepoint_document` → `mcp_fetch_document`, `list_sharepoint_files` → `mcp_list_files` |
| 05 Archetypes | F02 | HIGH | Conversational tool name wrong: `mcp_data_query` → `mcp_query_data` |
| 05 Archetypes | F11 | LOW | `VertexAiSessionService`/`VertexAiMemoryBankService` not mentioned |
| 06 Interaction Patterns | — | — | Fixed in branch `023-fix-interaction-patterns-auth-docs`; verified clean |
| 07 CI/CD and Guardrails | F04 | HIGH | Deploy pipeline described as "three jobs"; actual deploy.yml has 6 jobs |
| 07 CI/CD and Guardrails | F06 | MEDIUM | Model Armor check implied to run in CI guardrails job; actually local-only via `security_scan.sh` |
| 08 Security | — | — | Minor omission noted (agentregistry API enablement not mentioned); deferred to ch10 |
| 09 Testing | F05 | HIGH | `test_deploy_agent.py` does not exist; actual file is `test_deploy.py` |
| 09 Testing | F07 | MEDIUM | 3 contract tests completely undocumented (`test_deploy_config.py`, `test_mcp_server_registration_api.py`, `test_platform_eval.py`) |
| 09 Testing | F10 | LOW | `test_integrations_auth.py` (added in branch `023`) not reflected |
| 09 Testing | F12 | LOW | 6 integration tests not in the test matrix |
| 10 Platform Services | — | — | All claims verified correct; no changes needed |
| README | — | — | All links and descriptions verified correct; no changes needed |
| Glossary | F09 | MEDIUM | 6 terms used widely in the docs but absent from the glossary |

---

## Before / after per chapter

### Chapter 01 — Infrastructure

**Before**: Observability section documented two log sinks (`agent-engine-logs`, `agent-gateway-logs`).

**After**: Added paragraph describing the third sink `security-audit-logs` — filters on `CreateReasoningEngine`, `DeleteReasoningEngine`, `SetIamPolicy`, `CreateServiceAccount`; purpose is compliance review of control-plane audit events.

### Chapter 02 — Pattern B: Agent Engine

**Before** (code snippet in requirements-export section):
```python
if result.returncode != 0:
    print(f"Warning: uv export failed, using empty requirements: {result.stderr}")
    req_file.write_text("")
```

**After** (matches actual `scripts/deploy_agent.py`):
```python
if result.returncode != 0:
    raise SystemExit(f"uv export failed for {agent_dir}: {result.stderr}")
req_file.write_text(result.stdout)
```

### Chapter 05 — Archetypes

**Before (drafting archetype)**: Mermaid diagram showed `fetch_sharepoint_document` / `list_sharepoint_files`; prose and tool section also referenced `fetch_sharepoint_document` and `list_sharepoint_files`.

**After**: Mermaid diagram and prose both use `mcp_fetch_document` and `mcp_list_files` (matching `src/archetypes/drafting/agent.py`); prose also notes the import source (`src/workflows/core/tools.py`).

**Before (conversational archetype)**: Mermaid diagram and prose referenced `mcp_data_query`.

**After**: Corrected to `mcp_query_data` throughout (matching `src/archetypes/conversational/agent.py`).

**Before (conversational archetype — session/memory)**: No mention of session or memory services.

**After**: Added "Session and memory" paragraph describing `VertexAiSessionService` and `VertexAiMemoryBankService`, toggled by `AGENT_ENGINE_ID` env var, with fallback to in-memory for local development.

### Chapter 07 — CI/CD and Guardrails

**Before**: Deploy pipeline described as running "three jobs in sequence"; Mermaid diagram showed only `deploy-infra → deploy-agent → register-agent`.

**After**: Updated to six jobs (`deploy-infra`, `deploy-agent`, `register-agent`, `register-mcp-server`, `create-binding`, `deploy-gateway`). Mermaid diagram updated to show the full fan-out. Prose updated to say "six jobs".

**Before**: Scripts table row for `security_scan.sh` listed "CI: guardrails job" as the workflow equivalent.

**After**: Row corrected to "Local only (not in CI)"; "Deploy: all 3 jobs" corrected to "Deploy: all 6 jobs". Added clarifying paragraph: CI guardrails job runs only `pattern_verifier.py`; Model Armor check (`model_armor_check.py`) runs only locally via `security_scan.sh` and is gated on `MODEL_ARMOR_TEMPLATE_ID`.

### Chapter 09 — Testing

**Before**: Section heading and test matrix table referenced `test_deploy_agent.py` (file does not exist).

**After**: All occurrences corrected to `test_deploy.py`.

**Before**: Contract test section documented 4 of 7 contract test files.

**After**: Added entries for `test_deploy_config.py`, `test_mcp_server_registration_api.py`, and `test_platform_eval.py` with descriptions of what each validates.

**Before**: `test_integrations_auth.py` (10 tests added in branch `023`) was entirely absent.

**After**: Added section describing the 10 tests covering `verify_google_id_token`, `verify_service_token`, and `validate_token`; added row to test matrix.

**Before**: Test matrix omitted 6 integration test files.

**After**: Added rows for `test_conversational_session_service.py`, `test_generic_ui.py`, `test_headless.py`, `test_sandbox_environment.py`, `test_shared_vpc_placement.py`, `test_vpc_sc_spiffe.py`.

### Glossary

**Before**: 37 entries; missing 6 widely-referenced terms.

**After**: 43 entries. Added: **Cloud Trace**, **Google Search (grounding)**, **IAP (Identity-Aware Proxy)**, **SPIFFE**, **VPC-SC (VPC Service Controls)**, **Vertex AI Search** — all alphabetically inserted, style-consistent with existing entries.

---

## Files changed

| File | Change type | Findings addressed |
|------|-------------|-------------------|
| `docs/technical-overview/01-infrastructure.md` | Prose addition | F08 |
| `docs/technical-overview/02-pattern-b-agent-engine.md` | Code snippet replacement | F03 |
| `docs/technical-overview/05-archetypes.md` | Tool name corrections + new paragraph | F01, F02, F11 |
| `docs/technical-overview/07-cicd-guardrails.md` | Job count + diagram + prose + table correction | F04, F06 |
| `docs/technical-overview/09-testing.md` | File name + new sections + matrix additions | F05, F07, F10, F12 |
| `docs/technical-overview/appendix-glossary.md` | 6 new entries | F09 |
| `specs/024-docs-audit-technical-overview/spec.md` | New spec artifact | — |
| `specs/024-docs-audit-technical-overview/plan.md` | New plan artifact | — |
| `specs/024-docs-audit-technical-overview/research.md` | New research artifact | — |
| `specs/024-docs-audit-technical-overview/tasks.md` | New task list | — |
| `docs/024-docs-audit-technical-overview.md` | This branch doc | — |

---

## Verification

Run these to confirm all fixes are in place:

```bash
# SC-001: no stale placeholder/TODO language in any chapter
grep -rn "fetch_sharepoint_document\|list_sharepoint_files\|mcp_data_query\|test_deploy_agent\.py\|three jobs in sequence" docs/technical-overview/
# Expected: no output

# SC-002: all 11 Terraform module directories exist on disk
ls terraform/modules/
# Expected: artifact-registry cloud-dns iam kms model-armor networking observability
#           pattern-b-agent-engine pattern-c-external secure-web-proxy vpc-sc

# SC-003: corrected tool names present in ch05 and exist in src/
grep "mcp_fetch_document\|mcp_list_files\|mcp_query_data\|mcp_execute_action" docs/technical-overview/05-archetypes.md
grep -rl "mcp_fetch_document\|mcp_list_files\|mcp_query_data\|mcp_execute_action" src/

# SC-004: key env vars documented and present in src/
grep -oh "AUTH_DISABLED\|AUTH_AUDIENCE\|AGENT_ENGINE_ID" docs/technical-overview/ -r | awk -F: '{print $NF}' | sort -u | xargs -I{} grep -rl "{}" src/

# SC-005: deploy pipeline now shows six jobs
grep "six jobs\|deploy-gateway\|register-mcp-server\|create-binding" docs/technical-overview/07-cicd-guardrails.md
# Expected: matches

# SC-006: required glossary terms present
grep -c "^\*\*IAP\|^\*\*SPIFFE\|^\*\*VPC-SC\|^\*\*Vertex AI Search\|^\*\*Cloud Trace\|^\*\*Google Search" docs/technical-overview/appendix-glossary.md
# Expected: 6

# security-audit-logs sink documented
grep "security-audit-logs\|CreateReasoningEngine\|SetIamPolicy" docs/technical-overview/01-infrastructure.md

# test_integrations_auth.py documented in ch09
grep "test_integrations_auth" docs/technical-overview/09-testing.md

# raise SystemExit in ch02
grep "raise SystemExit" docs/technical-overview/02-pattern-b-agent-engine.md

# 3 contract tests documented in ch09
grep "test_deploy_config\|test_mcp_server_registration_api\|test_platform_eval" docs/technical-overview/09-testing.md

# VertexAiSessionService in ch05
grep "VertexAiSessionService\|VertexAiMemoryBankService" docs/technical-overview/05-archetypes.md
```
