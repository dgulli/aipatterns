# Research: Documentation audit — technical-overview vs codebase

**Branch**: `024-docs-audit-technical-overview` | **Date**: 2026-04-27

## Methodology

Each chapter was read in full and cross-referenced against the actual source files.
Every concrete claim (function names, module paths, env vars, Terraform counts,
service names, commands) was verified by reading the referenced code.

---

## Findings by chapter

### Chapter 00 — Introduction (`00-introduction.md`)

**Decision**: No changes needed.

All claims verified correct: SPIFFE identity format, Agent Identity GA date,
`IdentityType.AGENT_IDENTITY` constant, Agent Registry API name, workflow/archetype
counts, Python 3.11+ and Terraform 1.5+ requirements.

---

### Chapter 01 — Infrastructure (`01-infrastructure.md`)

**Decision**: Module count claim requires verification; one new finding on logging sinks.

**R01-A — Module count**: The `terraform/modules/` directory contains **11 modules**:
`artifact-registry`, `cloud-dns`, `iam`, `kms`, `model-armor`, `networking`,
`observability`, `pattern-b-agent-engine`, `pattern-c-external`, `secure-web-proxy`,
`vpc-sc`. Chapter 01 and the README both state 11. **Count is accurate.**

**R01-B — Third logging sink undocumented**: `terraform/modules/observability/main.tf`
defines three log sinks: `agent-engine-logs`, `agent-gateway-logs`, and
`security-audit-logs`. Chapter 01 documents only the first two. The
`security-audit-logs` sink captures audit events for `CreateReasoningEngine`,
`DeleteReasoningEngine`, `SetIamPolicy`, and `CreateServiceAccount` — a compliance-
relevant sink entirely absent from the docs.

---

### Chapter 02 — Pattern B: Agent Engine (`02-pattern-b-agent-engine.md`)

**R02-A — `deploy_agent.py` error handling is wrong (HIGH)**:

Doc claim (in code snippet):
```python
if result.returncode != 0:
    print(f"Warning: uv export failed, using empty requirements: {result.stderr}")
    req_file.write_text("")
```

Actual `scripts/deploy_agent.py`:
```python
if result.returncode != 0:
    raise SystemExit(f"uv export failed for {agent_dir}: {result.stderr}")
```

The doc describes graceful degradation; the code does a hard stop (`raise SystemExit`).
A developer following the doc would have incorrect expectations about deployment
failure behaviour.

---

### Chapter 03 — Pattern C: MCP (`03-pattern-c-mcp.md`)

**Decision**: No changes needed.

All claims verified: FastMCP server path, tool function signatures and names,
WIF token exchange sequence, port 8080, OTel instrumentation call, Dockerfile
pattern, Agent Registry registration script path, and Terraform IAM settings.

---

### Chapter 04 — Workflow Templates (`04-workflow-templates.md`)

**Decision**: No changes needed.

All claims verified: workflow file paths, ADK class names (`SequentialAgent`,
`ParallelAgent`, `LoopAgent`), `RemoteA2aAgent` import path, `McpToolset` /
`SseConnectionParams` module paths, `create_api_get_tool()` existence, session
management location.

---

### Chapter 05 — Archetypes (`05-archetypes.md`)

**R05-A — Drafting archetype tool names wrong (HIGH)**:

Doc claims (diagram + text): `fetch_sharepoint_document`, `list_sharepoint_files`

Actual `src/archetypes/drafting/agent.py`:
```python
from src.workflows.core.tools import mcp_fetch_document, mcp_list_files
sharepoint_fetch_tool = FunctionTool(func=mcp_fetch_document)
sharepoint_list_tool = FunctionTool(func=mcp_list_files)
```

**R05-B — Conversational archetype tool name wrong (HIGH)**:

Doc claims (diagram + text): `mcp_data_query`

Actual `src/archetypes/conversational/agent.py`:
```python
from src.workflows.core.tools import mcp_execute_action, mcp_query_data
data_query_tool = FunctionTool(func=mcp_query_data)
```

The function is `mcp_query_data`, not `mcp_data_query`.

**R05-C — Session/memory services undocumented (LOW)**:
`src/archetypes/conversational/agent.py` imports and wires `VertexAiSessionService`
and `VertexAiMemoryBankService`. These are not mentioned in the conversational
archetype section.

---

### Chapter 06 — Interaction Patterns (`06-interaction-patterns.md`)

**Decision**: No changes needed. Auth section fixed in PR #57.

Verified: No placeholder/non-production language remains. Line 209 correctly states
"This is real OIDC verification, not a structural placeholder."

---

### Chapter 07 — CI/CD and Guardrails (`07-cicd-guardrails.md`)

**R07-A — Deploy pipeline job count wrong (HIGH)**:

Doc claim: "It runs three jobs in sequence"

Actual `.github/workflows/deploy.yml`: **6 jobs** — `deploy-infra`, `deploy-agent`,
`register-agent`, `register-mcp-server`, `create-binding`, `deploy-gateway`.

**R07-B — Model Armor check scope wrong (MEDIUM)**:

Doc claim: The guardrails section implies Model Armor check runs as part of CI.

Actual `.github/workflows/ci.yml` guardrails job: Only runs
`uv run python .github/actions/guardrails/pattern_verifier.py`. The Model Armor
check (`model_armor_check.py`) is invoked from `scripts/ci/security_scan.sh`
(local development script) but is **not** wired into the CI workflow job. A developer
reading the docs would expect Model Armor to block CI; it does not.

---

### Chapter 08 — Security Architecture (`08-security.md`)

**R08-A — AUTH_AUDIENCE production gap documented in PR #57**: Confirmed present
in ch06. Ch08 "Where to go next" links to ch06 auth story — no separate fix needed.

**R08-B — agentregistry API not mentioned**: The security chapter describes IAM and
network controls but does not mention that `agentregistry.googleapis.com` must be
enabled for Agent Registry to function. Minor omission; Agent Registry is covered
in ch10.

---

### Chapter 09 — Testing (`09-testing.md`)

**R09-A — `test_deploy_agent.py` does not exist (HIGH)**:

Doc references `tests/unit/test_deploy_agent.py` in section heading and the test
matrix table. The actual file is `tests/unit/test_deploy.py`. No file named
`test_deploy_agent.py` exists.

**R09-B — Three contract tests completely undocumented (MEDIUM)**:

`tests/contract/` contains 7 files. Docs cover 4. Missing from the docs:
- `test_deploy_config.py` — validates Agent Engine deploy configuration structure
- `test_mcp_server_registration_api.py` — validates MCP server registration API contract
- `test_platform_eval.py` — validates platform evaluation API contract

**R09-C — `test_integrations_auth.py` not reflected (LOW)**:

`tests/unit/test_integrations_auth.py` was added in PR #57 (10 tests for
`src.integrations.auth`). Ch09 does not reference it.

**R09-D — Several integration tests not documented (LOW)**:

`tests/integration/` contains tests not listed in the ch09 matrix:
`test_conversational_session_service.py`, `test_generic_ui.py`,
`test_headless.py`, `test_sandbox_environment.py`, `test_shared_vpc_placement.py`,
`test_vpc_sc_spiffe.py`.

---

### Appendix — Glossary (`appendix-glossary.md`)

**R-GL-A — 6 terms used in docs but absent from glossary (MEDIUM)**:

| Term | Uses in docs |
|------|-------------|
| IAP (Identity-Aware Proxy) | 14 references |
| SPIFFE | 27 references |
| VPC-SC (VPC Service Controls) | 9 references |
| Vertex AI Search | Multiple references |
| Cloud Trace | Multiple references |
| Google Search (grounding) | Multiple references |

All existing 37 glossary entries verified accurate and non-obsolete.

---

### README (`docs/technical-overview/README.md`)

**Decision**: No changes needed.

Table of contents correctly lists all 11 chapters (00–10) plus glossary.
All links and chapter descriptions verified accurate.

---

## Prioritised fix list

| ID | Chapter | Severity | Issue |
|----|---------|----------|-------|
| F01 | 05 | **HIGH** | Drafting tool names: `fetch_sharepoint_document` → `mcp_fetch_document`, `list_sharepoint_files` → `mcp_list_files` |
| F02 | 05 | **HIGH** | Conversational tool name: `mcp_data_query` → `mcp_query_data` |
| F03 | 02 | **HIGH** | `deploy_agent.py` error handling: graceful degradation → `raise SystemExit` |
| F04 | 07 | **HIGH** | Deploy pipeline: "three jobs" → 6 jobs; update diagram and description |
| F05 | 09 | **HIGH** | File name: `test_deploy_agent.py` → `test_deploy.py` |
| F06 | 07 | **MEDIUM** | Model Armor check: clarify it runs locally only, not in CI guardrails job |
| F07 | 09 | **MEDIUM** | Document 3 missing contract tests |
| F08 | 01 | **MEDIUM** | Document `security-audit-logs` third log sink |
| F09 | Glossary | **MEDIUM** | Add 6 missing terms: IAP, SPIFFE, VPC-SC, Vertex AI Search, Cloud Trace, Google Search |
| F10 | 09 | **LOW** | Add `test_integrations_auth.py` to ch09 unit test section |
| F11 | 05 | **LOW** | Note `VertexAiSessionService`/`VertexAiMemoryBankService` in conversational archetype |
| F12 | 09 | **LOW** | Add undocumented integration tests to ch09 matrix |
