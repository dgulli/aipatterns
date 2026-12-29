# Phase 0 Research: Gemini Enterprise Agent Platform — AIPatterns Assessment

**Feature**: `012-agent-platform-assessment`
**Date**: 2026-04-24
**Source**: [Gemini Enterprise Agent Platform release notes](https://docs.cloud.google.com/gemini-enterprise-agent-platform/release-notes)
**Platform version reviewed**: Post-April 2026 rebranding (all features current as of 2026-04-24)

---

## Summary

**Overall recommendation**: Seven new Agent Platform features were announced. Two warrant **immediate adoption** on concrete follow-up branches (Agent Identity + deploy script simplification; Agent Registry registration). Two warrant **partial/deferred adoption** (Sessions/Memory Bank in conversational archetype; Agent Identity in VPC-SC rules). One should be **tracked but not adopted** (Agent Gateway — VPC-SC incompatibility was a hard blocker for regulated FSI deployments at initial review). The new Eval SDK warrants a dedicated scoping issue. The `agent_engines` SDK refactor in v1.112.0 already matches our current script — no emergency migration required.

---

## R0. Platform rebrand — what changed and what it means for the repo

Vertex AI has been absorbed into **Gemini Enterprise Agent Platform**. Key renames:

| Old name | New name |
|----------|----------|
| Vertex AI Agent Engine | Agent Runtime (Gemini Enterprise Agent Platform) |
| Agent Builder Sessions | Agent Platform Sessions |
| Memory Bank | Agent Platform Memory Bank |
| `vertexai.preview.agent_engines` | `vertexai.agent_engines` (client-based, v1.112.0+) |

The underlying API resource (`reasoningEngines`) has not changed — existing deployed agents continue to function. However, all docstrings, CLI help text, and display strings in our codebase still say "Agent Engine". These should be updated for clarity, but it is a polish task, not an emergency.

**Verdict**: Create a docs/naming cleanup issue (low priority, can be bundled with any other script touch).

---

## R1. SDK migration — is `scripts/deploy_agent.py` broken?

In SDK v1.112.0 (September 2025), the `agent_engines` module was refactored from the old `vertexai.preview.agent_engines` pattern to a **client-based design**:

Old pattern (pre-v1.112.0):
```python
import vertexai
vertexai.init(project=..., location=...)
remote_agent = vertexai.preview.agent_engines.create(...)
```

New pattern (v1.112.0+):
```python
from google.cloud.aiplatform import vertexai
client = vertexai.Client(project=..., location=...)
remote_agent = client.agent_engines.create(config=...)
```

**Our scripts/deploy_agent.py (line 62, 98)**:
```python
client = vertexai.Client(project=project_id, location=region)
...
remote_agent = client.agent_engines.create(config=config)
```

**Our scripts/run_evaluation.py (line 30–34)**:
```python
client = vertexai.Client(project=project_id, location=region)
remote_agent = client.agent_engines.get(agent_engine_id)
```

Both scripts are **already on the new client-based API**. No emergency migration is required. The breaking change in v1.112.0 does not affect this repo's current code.

**Verdict**: No immediate action. Include a pinned SDK version floor (`google-cloud-aiplatform >= 1.112.0`) in `pyproject.toml` as a safety net. Low-priority cleanup.

---

## R2. Agent Identity — ADOPT (Priority: HIGH)

**What it is**: Agent Identity (now **GA**) assigns each deployed agent a unique SPIFFE-based identity (`spiffe://agents.global.org-ORGID.system.id.goog/resources/aiplatform/projects/.../reasoningEngines/AGENT_ID`). This SPIFFE ID acts as an IAM principal for all the agent's GCP calls — replacing the need for a custom service account attached to the reasoning engine at deploy time.

**Current state in AIPatterns**:
- `terraform/modules/iam/main.tf` creates `agent-engine-sa` (a conventional GCP service account).
- `scripts/deploy_agent.py` accepts `--service-account` and passes `config["service_account"]` to `client.agent_engines.create()`.
- `deploy.yml` presumably passes `--service-account` to the deploy script.

**What changes with Agent Identity**:
- Instead of passing `service_account`, pass `"identity_type": types.IdentityType.AGENT_IDENTITY` in the deploy config.
- The platform auto-provisions a per-agent SPIFFE identity and manages its X.509 credential (24-hour rotation, no long-lived keys).
- The agent authenticates to GCP services using this identity — no shared SA, no service account keys.
- The SPIFFE principal is used in IAM allow policies: `principal://agents.global.org-ORGID.system.id.goog/resources/aiplatform/...`.

**Impact on `agent-engine-sa`**:
- The `agent-engine-sa` service account exists to give the deployed agent GCP access (`roles/aiplatform.user`, `roles/storage.objectViewer`). Once Agent Identity is adopted, these roles are granted to the SPIFFE principal instead.
- `agent-engine-sa` becomes **redundant for Agent Runtime deployments**. It can be removed from `terraform/modules/iam` for the agent-engine use case. (Keep `mcp-server-sa` for Cloud Run; keep `ci-pipeline-sa` for CI.)
- Important note: `agent-engine-sa` is NOT the same as the Vertex AI Service Agent (`service-{PROJECT_NUMBER}@gcp-sa-aiplatform.iam.gserviceaccount.com`) — the Vertex AI Service Agent is still needed for PSC networking IAM (feature 010 `pattern-b-agent-engine` module). That resource stays.

**Security improvement**:
- Per-agent isolation: each deployed agent has its own identity, not a shared SA used by all deployments.
- No long-lived keys: credentials rotate automatically every 24 hours.
- Audit logs show the per-agent SPIFFE ID rather than a shared SA name.

**Verdict**: **ADOPT — HIGH PRIORITY**. File issue to: (1) add `identity_type=types.IdentityType.AGENT_IDENTITY` to `scripts/deploy_agent.py`; (2) remove `--service-account` as a required deploy step; (3) remove `agent_engine` SA + its IAM bindings from `terraform/modules/iam`; (4) update `deploy.yml` accordingly.

---

## R3. Agent Gateway — DEFER (Banking constraint: VPC-SC incompatibility)

**What it is**: Agent Gateway (Private Preview, allowlist required) is a managed networking component that governs all agent traffic — ingress from clients, egress to tools/MCP servers, agent-to-agent. Integrates with Agent Identity, Agent Registry, Agent Observability, and Model Armor. Provides centralized auth policies, mTLS, DPoP.

**Why it's interesting**: Could eventually replace or complement our custom PSC subnet + network attachment networking in `terraform/modules/networking`. Provides egress governance for agent-to-MCP calls that our SWP module today handles separately.

**Hard blocker — VPC Service Controls**:
From the official documentation: *"Agent Gateway doesn't support VPC Service Controls."*

Our `terraform/modules/vpc-sc` creates a VPC-SC service perimeter that wraps Vertex AI APIs — a non-negotiable control for regulated FSI environments. At the time of this assessment (April 2026), Agent Gateway explicitly did not support VPC-SC, meaning traffic routed through it would have bypassed perimeter controls. (Update 2026-12: Agent Gateway reached GA in June 2026 and added VPC-SC support via VPC connectivity templates in September 2026.)

**Additional blockers**:
- Private Preview requires allowlist access (contact Google account team).
- No Terraform resource for `google_network_services_agent_gateway` exists in the hashicorp/google provider yet (confirmed by provider search).
- Gemini Enterprise: only egress mode supported (not ingress).

**Verdict for banking environments (`dev`, `staging`)**: **DEFER** — VPC-SC blocker remains. Do not adopt Agent Gateway in any environment where the VPC-SC perimeter is active.

**Verdict for non-regulated pattern**: **ADOPT in sandbox**. Create `terraform/environments/sandbox/` — an environment that uses the existing module library without VPC-SC — and include an Agent Gateway activation block (`count = var.enable_agent_gateway ? 1 : 0`) with a bool variable defaulting to `false` until Private Preview access is granted and the Terraform resource is available. The sandbox gives us a working, tested pattern for Agent Gateway ahead of GA. See #39 (updated).

---

## R4. Agent Registry — PARTIAL ADOPT (Priority: MEDIUM)

**What it is**: Agent Registry (Public Preview) is a centralized catalog for agents, MCP servers, and endpoints within Google Cloud. Auto-registers agents deployed to Agent Runtime. Supports keyword/prefix search, binding management (OAuth, API key delegation), and integration with Agent Gateway and Agent Identity.

**Overlap with `scripts/register_agent.py`**:
Agent Registry is NOT the same as Gemini Enterprise registration. The two serve different purposes:

| Dimension | `scripts/register_agent.py` | Agent Registry |
|-----------|----------------------------|----------------|
| Audience | End users of Gemini Enterprise (chat apps) | Developers/admins discovering agents within GCP |
| API | Discovery Engine API (`discoveryengine.googleapis.com`) | Agent Registry API (`agentregistry.googleapis.com`) |
| Outcome | Agent appears in Gemini Enterprise chat | Agent is discoverable by other agents/tooling in the project |
| Status | Production path | Public Preview |

**What can be adopted now**:
- Agent Runtime auto-registers deployed agents in Agent Registry upon deploy — no extra code needed.
- Our Pattern C MCP server (Cloud Run) is NOT auto-registered. A registration step should be added to the `deploy.yml` workflow after MCP server deploy.
- The `google_cloud_api_registry` / `agentregistry.googleapis.com` API should be enabled in the IAM module's API list.

**Verdict**: **PARTIAL — Medium priority**. The existing `register_agent.py` (Gemini Enterprise) stays as-is. File issue to: (1) enable Agent Registry API in environments; (2) add a `scripts/register_mcp_server.py` script that registers Pattern C in Agent Registry after deploy; (3) add this as a step in `deploy.yml`.

---

## R5. Sessions + Memory Bank — PARTIAL ADOPT for Conversational Archetype (Priority: MEDIUM)

**What it is**: Agent Platform Sessions (GA) and Memory Bank (GA) provide managed conversation history and long-term user memory for agents deployed on Agent Runtime. ADK integration is native: pass `--memory_service_uri=agentengine://AGENT_ENGINE_ID` or configure the memory service on the ADK agent directly.

**Current state**: Our `conversational` archetype (`src/archetypes/conversational/agent.py`) uses in-memory state only. Each conversation starts fresh. No cross-session user memory.

**Impact per archetype**:

| Archetype | Sessions benefit | Memory Bank benefit | Verdict |
|-----------|-----------------|--------------------|---------| 
| `conversational` | **HIGH** — turn history managed by Sessions instead of in-memory buffer | **HIGH** — persistent user preferences across sessions | ADOPT |
| `foundational` | Low — single-turn or demo usage | None | SKIP |
| `drafting` | Medium — long drafting sessions would benefit | Low | DEFER |
| `research` | Medium — multi-step research could benefit | Low | DEFER |
| `verification` | Low — verification is stateless by design | None | SKIP |

**For `conversational` archetype specifically**:
- Add ADK memory service configuration using `agentengine://` URI.
- This requires the archetype to know its own `reasoning_engine_id` at runtime (passed via env var after deploy).
- `run_evaluation.py` already uses `remote_agent.create_session(user_id="eval-runner")` — Sessions are already being used in eval; enabling them in production is the natural next step.

**Verdict**: **ADOPT for conversational archetype — Medium priority**. File issue to update `src/archetypes/conversational/agent.py` to optionally use `AGENT_ENGINE_ID` env var for Sessions + Memory Bank. Default to in-memory if env var not set (maintains local dev compatibility).

---

## R6. Agent Observability — COMPLEMENT (no replacement needed, Priority: LOW)

**What it is**: Agent Observability (Preview) provides managed dashboards in the GCP console showing topology, traces, session counts, token usage, latency percentiles, error rates, tool latency, and evaluation scores. For ADK agents: telemetry is emitted automatically via OpenTelemetry — no custom instrumentation required. Includes Model Armor spans.

**Overlap with `terraform/modules/observability`**:
Our observability module creates `google_logging_project_sink` for security audit logs and a regional log bucket with configurable retention. These serve **compliance-grade log retention** requirements — exactly what Agent Observability does not provide (it's developer-facing, not compliance-facing).

The two layers are complementary:
- **Agent Observability** (platform): developer debugging, latency, topology maps, trace DAGs. Free with ADK agents.
- **Our observability module**: security audit log routing to regional bucket, configurable retention period, BQ export for compliance reporting.

**Verdict**: **COMPLEMENT — no replacement, Low priority**. Add a note to `docs/tdd.md` (or the observability module README) clarifying which layer serves which purpose. No Terraform changes needed. File a tracking issue to verify that ADK's OpenTelemetry telemetry integrates correctly with the existing logging sink when the agent is deployed in the PSC/Shared VPC topology.

---

## R7. Agent Runtime improvements — NO ACTION REQUIRED

These improvements to Agent Runtime (sub-second cold starts, <1 minute provisioning, 7-day long-running operations, BYOC containers) are automatic for all deployed agents. No code or configuration changes are required in this repo. They improve the operational characteristics of deployed agents without any action on our part.

**BYOC containers** (Bring Your Own Container): interesting for future workloads that have complex dependencies not supported by the standard runtime, but not relevant to current archetypes.

**Verdict**: **INFORMATIONAL** — no action. Update `docs/tdd.md` to note the improved cold start and provisioning times as part of the Agent Runtime overview section.

---

## R8. Eval SDK — SCOPING NEEDED (Priority: MEDIUM)

**What it is**: The new `client.evals` API (`client.evals.run_inference()`, `client.evals.create_evaluation_run()`) provides platform-managed agent evaluation with built-in metrics: `FINAL_RESPONSE_QUALITY`, `TOOL_USE_QUALITY`, `HALLUCINATION`, `SAFETY`. It integrates with Agent Registry (passes the `reasoning_engine_resource_name` directly), uses the deployed agent, and produces structured evaluation reports accessible via `evaluation_run.show()`.

**Current state**: `scripts/run_evaluation.py` uses our custom `src/evaluation/runner.py` + `src/evaluation/criteria.py` with YAML test cases. This was assessed in feature 011 as "keep for now — porting criteria is non-trivial."

**New consideration**: The `client.evals` API now supports:
- Running inference against a deployed agent by resource name (no need to manage sessions manually).
- Rubric-based metrics (LLM-as-judge) without custom criteria definitions.
- Integration with Agent Registry traces for post-hoc analysis.

**Key question**: Can `client.evals` serve as a supplement (run platform evals alongside our custom criteria) rather than a replacement? The answer appears to be yes — the two can coexist. Our YAML test cases test specific domain criteria (banking compliance, response accuracy for specific financial questions); the platform rubrics test general quality, safety, and hallucination. Both are valuable.

**Verdict**: **SCOPE — Medium priority**. Feature 011 said "revisit when evaluation scope expands." That time is now approaching. File issue to: (1) add a `--platform-eval` flag to `run_evaluation.py` that optionally calls `client.evals.run_inference()` + `client.evals.create_evaluation_run()` alongside our existing suite; (2) integrate results reporting; (3) add to `evaluate.yml`.

---

## R9. VPC-SC + Agent Identity — PARTIAL ADOPT (Priority: LOW)

**What it is**: Agent Identity SPIFFE principals are now supported (Preview) in VPC-SC ingress/egress rules. Instead of granting ingress to a service account, you can grant ingress to the per-agent SPIFFE principal.

**Impact on `terraform/modules/vpc-sc`**: Our VPC-SC module likely uses service account identities in ingress/egress rules. Once Agent Identity is adopted (R2), the deployed agent's principal changes from a service account to a SPIFFE ID. The VPC-SC rules would need to be updated to reference the SPIFFE principal.

**Timing dependency**: This should follow R2 (Agent Identity adoption) on a subsequent branch. The SPIFFE principal format is: `principal://agents.global.org-ORGID.system.id.goog/resources/aiplatform/projects/PROJECT_NUM/locations/REGION/reasoningEngines/AGENT_ID`. This is known only after deploy, which makes it trickier to manage in Terraform (the Terraform resource would need to accept the deployed agent's resource ID as an input variable).

**Verdict for banking environments**: The VPC-SC ingress/egress update for SPIFFE principals (issue #38) remains a follow-up: it depends on R2 (Agent Identity) being implemented first and the SPIFFE principal being known post-deploy.

**Verdict for sandbox pattern**: The `sandbox` environment (see R3 updated verdict and US6 in spec.md) does not use VPC-SC at all, so this question is moot for sandbox. In sandbox, Agent Identity is the sole access control mechanism — no perimeter ingress rules needed. This makes sandbox the ideal environment for demonstrating clean Agent Identity adoption before VPC-SC complexity is layered on. Issue #38 (banking VPC-SC update) remains open but deferred until after #34 lands.

---

## R10. Recommendation Matrix

| Feature | Repo area affected | Verdict | Priority | Issue |
|---------|-------------------|---------|----------|-------|
| Agent Identity adoption | `scripts/deploy_agent.py`, `terraform/modules/iam`, `deploy.yml` | **ADOPT** | HIGH | #34 |
| Remove agent-engine-sa | `terraform/modules/iam` | **ADOPT** (follows Agent Identity) | HIGH | #34 (bundled) |
| Agent Registry for MCP server | `scripts/`, `deploy.yml`, environments | **ADOPT** | MEDIUM | #35 |
| Sessions + Memory Bank (conversational) | `src/archetypes/conversational/` | **ADOPT** | MEDIUM | #36 |
| Eval SDK integration | `scripts/run_evaluation.py`, `src/evaluation/`, `evaluate.yml` | **SCOPE** | MEDIUM | #37 |
| VPC-SC + Agent Identity principals (banking) | `terraform/modules/vpc-sc` | **DEFER** (after #34) | LOW | #38 |
| Agent Observability clarification | `docs/tdd.md` | **DOCUMENT** | LOW | Bundle with #34 |
| SDK version floor | `pyproject.toml` | **ADOPT** | LOW | Bundle with #34 |
| Agent Gateway (banking envs) | None | **DEFER** (VPC-SC blocker) | — | #39 |
| Sandbox environment (no VPC-SC) | `terraform/environments/sandbox/` (new) | **IMPLEMENT on this branch** | HIGH | #39 (updated) |
| Agent Identity in sandbox | `terraform/environments/sandbox/` | **IMPLEMENT on this branch** | HIGH | #39 (updated) |
| Naming cleanup (Agent Engine → Agent Runtime) | Scripts, docs, comments | **ADOPT** | LOW | Bundle with #34 |

---

## R11. Revisit Triggers

Re-evaluate Agent Gateway adoption when:
1. Agent Gateway reaches GA.
2. Agent Gateway supports VPC Service Controls.
3. A Terraform resource for `google_network_services_agent_gateway` is available in `hashicorp/google`.

Re-evaluate the eval SDK (R8) scoping issue urgency when:
- The `evaluate.yml` workflow needs a new metric (hallucination, safety) that our custom `criteria.py` cannot provide without significant custom code.
