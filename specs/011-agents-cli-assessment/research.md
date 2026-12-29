# Phase 0 Research: `google/agents-cli` vs AIPatterns

**Feature**: `011-agents-cli-assessment`
**Date**: 2026-04-23
**Target version**: `google-agents-cli v0.1.1` (PRE-GA, per Google's [service terms](https://cloud.google.com/terms/service-terms#1))

## Summary

**Overall recommendation**: **Adopt partially — install the seven `google-agents-cli-*` skills into coding-assistant configs; do NOT replace any script, Terraform module, archetype, or CI workflow.** Revisit CLI / infrastructure adoption when `agents-cli` reaches GA AND supports the four enterprise patterns this repo ships today (Shared VPC, VPC-SC, Model Armor floor settings, Secure Web Proxy). Adoption decision is narrow because `agents-cli v0.1.1` targets greenfield single-project ADK apps on Agent Runtime / Cloud Run / GKE — it does NOT model banking-grade Shared VPC + perimeter security + Gemini Enterprise registration the way this repo already does.

---

## R1. `agents-cli` CLI surface — what it offers

Source: [README.md](https://github.com/google/agents-cli), [skills/*/SKILL.md](https://github.com/google/agents-cli/tree/main/skills).

| Command | Purpose | Applicable here? |
|---------|---------|------------------|
| `agents-cli setup` | Install CLI + skills into coding agents | **YES (skills only)** — low risk, pure benefit |
| `agents-cli scaffold create <name>` | Create a new agent project from templates | NO — we have archetypes + bespoke layout; scaffold conventions differ |
| `agents-cli scaffold enhance .` | Add deploy/CI/RAG to an existing project | NO — our deploy/CI already exist with customer-specific constraints |
| `agents-cli scaffold upgrade` | Upgrade project to newer agents-cli version | N/A — irrelevant without initial scaffold |
| `agents-cli run "prompt"` | Run agent with a single prompt | Watch — similar to our dev-loop, but project layout is different |
| `agents-cli install` | Install project dependencies | N/A — `uv sync` already does this |
| `agents-cli lint` | Ruff code quality checks | N/A — our `scripts/ci/lint.sh` already does this |
| `agents-cli eval run` | Run agent evaluations | NO (today) — incompatible with `src/evaluation/criteria.py`; see R4 |
| `agents-cli eval compare` | Compare two eval result files | NO (today) — coupled to `eval run` output format |
| `agents-cli deploy` | Deploy to Google Cloud | NO (today) — Terraform-managed Reasoning Engine vs our SDK deploy; see R2 |
| `agents-cli publish gemini-enterprise` | Register with Gemini Enterprise | NO (today) — our `register_agent.py` is thinner; see R5 |
| `agents-cli infra single-project` | Provision single-project infrastructure | NO — does not cover Shared VPC / VPC-SC / Model Armor / SWP; see R3 |
| `agents-cli infra cicd` | Set up CI/CD pipeline + staging/prod infra | NO — `github_actions` / `cloud_build` only; GitLab not supported; see R6 |
| `agents-cli infra datastore` | Provision datastore infrastructure for RAG | Track — we don't use RAG yet; revisit when we do |
| `agents-cli data-ingestion` | Run data ingestion pipeline | Track — tied to `infra datastore`; revisit together |
| `agents-cli info` | Show project config and CLI version | N/A |
| `agents-cli login` | Authenticate with Google Cloud | N/A — `gcloud auth` already works |
| `agents-cli update` | Force reinstall skills to all IDEs | YES (skills only) |

**Seven skills** (`google-agents-cli-{workflow,adk-code,scaffold,eval,deploy,publish,observability}`). These are markdown files a coding assistant loads. All are high-quality, Google-authored, cover upstream API changes as Google releases them, and carry zero runtime dependency on `agents-cli` commands. **Adopt the skills.**

---

## R2. Lifecycle scripts — replacement assessment (US1, FR-003, SC-001)

### `scripts/deploy_agent.py` vs `agents-cli deploy`

| Concern | `scripts/deploy_agent.py` (ours) | `agents-cli deploy` | Verdict |
|---------|----------------------------------|---------------------|---------|
| **Deployment mechanism** | `vertexai.Client().agent_engines.create()` (Python SDK, imperative) | `uv run -m app.app_utils.deploy` which packages source + updates a Terraform-managed `google_vertex_ai_reasoning_engine` | Fundamentally different architecture |
| **Infrastructure ownership** | Resource NOT in Terraform — SDK is authoritative | Resource IS in Terraform — `deployment/terraform/single-project/service.tf` | Switching requires state migration (`terraform import`) per production deployment |
| **Flags** | `--agent-dir`, `--project-id`, `--region`, `--display-name`, `--service-account`, `--requirements-file`, `--env-vars`, `--staging-bucket` | `--deployment-target {agent_runtime|cloud_run|gke}` plus target-specific flags | Flag surfaces differ; our deploy has no direct analog that preserves SDK flow |
| **Agent Engine session state** | Default (in-memory) | Configurable via `--session-type {in_memory\|cloud_sql\|agent_platform_sessions}` | agents-cli richer here, but adds infrastructure tax |
| **Observability wiring** | Separate (`setup-model-armor-floor-settings.sh` + `observability` module) | Built into `telemetry.tf` (GCS bucket + BQ dataset for prompt-response logging) | Different telemetry model; would require workflow rewrite |

**Verdict: Keep `scripts/deploy_agent.py`.** Switching to `agents-cli deploy` forces adoption of Terraform-managed Reasoning Engine, which is a breaking change for any running deployment and is not covered by our existing state or CI. Revisit only if (a) agents-cli reaches GA and (b) we are starting a greenfield engagement.

### `scripts/register_agent.py` vs `agents-cli publish gemini-enterprise`

| Concern | `scripts/register_agent.py` (ours) | `agents-cli publish gemini-enterprise` | Verdict |
|---------|-------------------------------------|----------------------------------------|---------|
| **Inputs** | `--project-id`, `--app-id`, `--agent-name`, `--reasoning-engine-id` | Same concept, but auto-detects `reasoning_engine_id` from `deployment_metadata.json` written by `agents-cli deploy` | agents-cli is tightly coupled to its own deploy workflow |
| **Standalone use** | Standalone — works with any reasoning-engine ID | Requires `deployment_metadata.json` OR explicit agent-card URL for Cloud Run/GKE | Our script is more flexible for non-agents-cli deployments |
| **A2A support** | Not implemented | Native (`--mode a2a` + Cloud Run IAM binding to Discovery Engine SA) | agents-cli does more |

**Verdict: Keep `scripts/register_agent.py`.** Functional parity for our use case; adopting agents-cli here means dragging in its deploy workflow (see above).

### `scripts/deregister_agent.py` — no direct `agents-cli` equivalent

`agents-cli` has no listed `publish` deregister / delete command in v0.1.1. Keep our script.

### `scripts/run_evaluation.py` + `src/evaluation/` vs `agents-cli eval run|compare`

| Concern | `scripts/run_evaluation.py` (ours) | `agents-cli eval run` | Verdict |
|---------|-------------------------------------|------------------------|---------|
| **Criteria definition** | `src/evaluation/criteria.py` (Python subclasses, custom scoring) | `tests/eval/eval_config.json` + scaffolded `evalsets/` schema | Different schema. Our criteria need porting. |
| **Test case format** | `src/evaluation/test_cases/*.yaml` | agents-cli `evalset` format | Not compatible; test cases would need rewriting |
| **Metrics** | Custom + `gemini` LLM-as-judge | 8 built-in metrics including trajectory scoring, conversation simulation (ConversationScenario) | agents-cli is richer if criteria can be represented |
| **Integration with CI** | Called from `evaluate.yml` workflow | Designed for CI; fits scaffolded structure | Would require rewriting `evaluate.yml` |

**Verdict: Keep `scripts/run_evaluation.py`** for now. The upside of adopting agents-cli's eval is significant (more metrics, LLM judge defaults), but the cost is non-trivial (port `criteria.py`, convert all `test_cases/*.yaml`, rewrite `evaluate.yml`). Revisit when we next add major evaluation scope, OR when agents-cli supports pluggable custom criteria in a compatible form.

---

## R3. Terraform modules — coverage assessment (US2, FR-004, FR-005, FR-006, SC-002, SC-003)

What `agents-cli scaffold + infra single-project + infra cicd` generates (from `skills/google-agents-cli-deploy/references/{agent-runtime,terraform-patterns,cicd-pipeline}.md`):

- `deployment/terraform/single-project/` — service account, IAM bindings on service project, `google_vertex_ai_reasoning_engine` (Agent Runtime), GCS bucket + BigQuery dataset for telemetry, Cloud Run service (if target is Cloud Run), Artifact Registry (if Cloud Run/GKE).
- `deployment/terraform/cicd/` — staging + prod GCP projects, WIF pool + provider, GitHub Actions / Cloud Build service accounts, per-environment IAM.

Module-by-module coverage:

| Our module | Coverage | Rationale |
|------------|----------|-----------|
| `terraform/modules/iam` | **PARTIAL** | agents-cli creates service accounts for the app + CI; does NOT create our IAM roles around `ci-pipeline-sa`, `mcp-server-sa`, or the Gemini Enterprise registration SA in the shape our deploy pipeline expects. |
| `terraform/modules/artifact-registry` | **PARTIAL** | agents-cli creates an AR repo when targeting Cloud Run/GKE; NOT when targeting Agent Runtime. Ours creates `ai-agents` unconditionally. |
| `terraform/modules/networking` | **NONE** | No PSC subnet, no network attachment, no PSC firewall. No `host_project_id` concept. Our Shared VPC support (feature 010) is absent. |
| `terraform/modules/cloud-dns` | **NONE** | No private DNS zone creation. No DNS peering for Agent Engine service discovery. |
| `terraform/modules/pattern-b-agent-engine` | **PARTIAL** | agents-cli models Agent Runtime as a Terraform resource (`google_vertex_ai_reasoning_engine`) but does NOT wire the Vertex AI Service Agent IAM (`roles/compute.networkUser`, `roles/compute.networkAdmin`, `roles/dns.peer`, `roles/modelarmor.user`), nor the `google_project_service_identity` we added in #29. This omission is critical for PSC-interface deployments. |
| `terraform/modules/pattern-c-external` | **NONE** | No Cloud Run MCP-server pattern. agents-cli's Cloud Run target is for the agent itself, not for an MCP server the agent consumes. |
| `terraform/modules/observability` | **PARTIAL** | agents-cli provisions telemetry GCS + BQ for prompt-response logging; does NOT provision our `google_logging_project_sink.{agent_logs,security_audit_logs}` or the regional log bucket + retention. Different telemetry model. |
| `terraform/modules/model-armor` | **NONE** | No Model Armor template, no floor settings, no `setup-model-armor-floor-settings.sh` equivalent. Absent entirely. |
| `terraform/modules/vpc-sc` | **NONE** | No service perimeter, no access levels, no ingress/egress policies. Absent entirely. |
| `terraform/modules/kms` | **NONE** | No CMEK key ring / key. Absent entirely. |
| `terraform/modules/secure-web-proxy` | **NONE** | No Secure Web Proxy for agent egress. Absent entirely. |

**Answer to SC-003**: `agents-cli`-generated Terraform does **NOT** support the Shared VPC topology implemented in feature `010-shared-vpc-support`. There is no `host_project_id` input, no cross-project subnet/DNS placement, no cross-project Vertex AI Service Agent IAM, no concept of a service-project-side network attachment consuming a host-project subnet. This is a blocker for any direct replacement of our `networking`, `cloud-dns`, or `pattern-b-agent-engine` modules.

**Verdict: Keep every Terraform module as-is.** 7 of 11 modules have **NONE** coverage (networking, cloud-dns, pattern-c-external, model-armor, vpc-sc, kms, secure-web-proxy), and the 4 PARTIAL modules would still need us to retain the un-covered halves. Adopting agents-cli infra would add a second, thinner stack without removing any of ours — a strict complexity increase.

---

## R4. Archetypes vs scaffold templates (US3, FR-007)

`agents-cli scaffold create` templates (from the scaffold skill):

- **Prototype default** — simple ADK agent skeleton
- `--agent agentic_rag --datastore agent_platform_vector_search` — RAG with Vector Search
- `--agent agentic_rag --datastore agent_platform_search` — RAG with Agent Search
- `--agent adk_a2a` — A2A-protocol agent

Our archetypes (from `src/archetypes/`):

| Our archetype | Closest agents-cli template | Verdict |
|----------------|------------------------------|---------|
| `foundational` | Prototype default | No material overlap. Our archetype wires to our own deploy/eval harness; switching would break the pipeline for no gain. |
| `conversational` | Prototype default | Same as above. |
| `drafting` | Prototype default | Same. |
| `research` | `--agent agentic_rag` (if we add RAG) | Potential match if we ever migrate `research` to RAG. Not today. |
| `verification` | None | Verification-loop pattern not in agents-cli's current template set. |

Plus feature `003-multi-agent-a2a-complete` is A2A — `agents-cli scaffold create --agent adk_a2a` is the closest match for *future* A2A work.

**Verdict: Keep existing archetypes.** Scaffold templates don't address our customer patterns. **Consider using `agents-cli scaffold create --agent adk_a2a` for NEW greenfield A2A prototypes only**, and only if the output can be adapted back into our archetype layout without dragging in incompatible terraform. This is an opportunistic future option, not a current action.

---

## R5. Gemini Enterprise registration coupling (supplement to R2)

`agents-cli publish gemini-enterprise` relies on `deployment_metadata.json` produced by `agents-cli deploy`. Our `scripts/register_agent.py` takes a `reasoning_engine_id` as a CLI flag. The agents-cli approach is tighter IF you commit to their deploy; otherwise it's less flexible. See R2 verdict — keep ours.

---

## R6. CI/CD and GitLab impact (US4, FR-008)

`agents-cli infra cicd --cicd-runner {github_actions | cloud_build}` — GitLab is **not** a supported runner in v0.1.1.

Feature `006-gitlab-ci-adaptation` adapts the repo's GitHub Actions for enterprise GitLab CI environments. Adopting `agents-cli infra cicd` today would:

- Generate GitHub Actions workflows we'd need to port to GitLab anyway.
- Hardcode assumptions about `gh` CLI + WIF audience that don't translate cleanly to GitLab.
- Add a CLI-generated pipeline alongside our existing hand-crafted one, with no mechanism to keep them in sync.

**Verdict: Do not adopt `agents-cli infra cicd`.** Continue with our existing `.github/workflows/*.yml` and migrate to GitLab per feature 006 as planned. **Re-evaluate if agents-cli adds `--cicd-runner gitlab_ci` in a future release.**

---

## R7. Skills — the narrow "adopt" recommendation

Seven markdown skills under `skills/google-agents-cli-*/SKILL.md`. Each is a loadable skill file (Claude Code / Gemini CLI / Codex format) that gives coding agents authoritative, Google-authored guidance on:

- **workflow** — dev lifecycle, code preservation, model selection
- **adk-code** — ADK Python API cheatsheet (agents, tools, callbacks, state)
- **scaffold** — scaffold CLI + flag mapping
- **eval** — 8 eval criteria, LLM-as-judge config, conversation simulation
- **deploy** — Agent Runtime vs Cloud Run vs GKE decision matrix, Terraform patterns, testing
- **publish** — Gemini Enterprise registration, A2A flow
- **observability** — Cloud Trace, prompt-response logging, BigQuery analytics

**Value**: free, current, Google-authored, no code change.
**Cost**: disk space + a line in coding-assistant config.
**Risk**: low — skills are inert markdown; they don't execute anything.

**Verdict: Adopt**. Install via `npx skills add google/agents-cli` OR `uvx google-agents-cli setup` (developer choice), documented in a developer-facing guide we'd add in a follow-up feature.

---

## R8. Decision table (FR-012, SC-006)

| If a developer wants to… | Use `agents-cli` | Use our tooling |
|--------------------------|------------------|-----------------|
| Read ADK API guidance | Yes — load `google-agents-cli-adk-code` skill | — |
| Understand deploy trade-offs (Agent Runtime / Cloud Run / GKE) | Yes — load `google-agents-cli-deploy` skill | — |
| Deploy an agent to this repo's prod | — | `scripts/deploy_agent.py` via `ci.yml` + `deploy.yml` |
| Register an agent with Gemini Enterprise | — | `scripts/register_agent.py` |
| Run the repo's eval suite | — | `scripts/run_evaluation.py` + `src/evaluation/*` |
| Provision staging or prod infra | — | `terraform/environments/{dev,staging}/` |
| Add a new archetype | — | `src/archetypes/<name>/` following existing patterns |
| Prototype a greenfield A2A agent (throwaway) | Yes — `agents-cli scaffold create --agent adk_a2a` in a scratch dir | — |
| Add CI/CD | — | Our `.github/workflows/*.yml`, moving to GitLab per feature 006 |
| Change Shared VPC / VPC-SC / Model Armor / SWP config | — | Relevant module under `terraform/modules/` |
| Set up RAG (future work) | Track `agents-cli infra datastore` + `agents-cli data-ingestion`; revisit when feature scoped | — |
| Check agents-cli version | `agents-cli info` | — |

---

## R9. Revisit triggers (FR-011)

Re-evaluate CLI / Terraform adoption when **all** of the following are true:

1. `google-agents-cli` reaches **GA** (no longer PRE-GA / preview).
2. `agents-cli infra single-project` supports `host_project_id` / Shared VPC explicitly, OR cross-project resource placement via an equivalent mechanism.
3. `agents-cli infra cicd` supports `--cicd-runner gitlab_ci`, OR GitLab CI portability is no longer required.
4. `agents-cli deploy` supports a "don't manage the Reasoning Engine in Terraform" mode for projects that have state-migration concerns, OR for a greenfield deployment with no existing state.

Also re-evaluate independently when:

- Our evaluation scope expands meaningfully (new metrics, LLM-judge needs) — at that point, `agents-cli eval`'s built-in metrics + ConversationScenario become more attractive.
- We add RAG — at that point, `agents-cli infra datastore` + `data-ingestion` bear re-assessment.

---

## R10. Migration Roadmap (FR-010)

The "Adopt partially — skills only" recommendation is small enough that a full migration plan collapses to one action with a one-step rollback:

| Aspect | Value |
|--------|-------|
| **First deliverable** | Install the seven `google-agents-cli-*` skills into each developer's coding-assistant config via `uvx google-agents-cli setup` (CLI + skills) OR `npx skills add google/agents-cli` (skills only — preferred, matches the assessment scope) |
| **Success criteria** | (a) Running the developer's coding assistant and listing skills shows all seven `google-agents-cli-*` entries (e.g. Claude Code `/skills` listing). (b) `docs/tdd.md` contains a one-paragraph "agents-cli skills integration" section with the canonical install command for team onboarding. |
| **Rollback plan** | Uninstall the skills (`rm -rf ~/.claude/plugins/cache/google/agents-cli` or equivalent per coding assistant) + revert the `docs/tdd.md` paragraph. Zero infra, CI, or runtime state changes to unwind. |
| **Ownership** | Each developer runs the install once, locally. No CI, no infra, no shared state. |
| **Timing** | After this assessment merges. No deadline; skills are opportunistic. |
| **Observable success signal** | First pairing session where `google-agents-cli-adk-code` or `-deploy` skill auto-loads during an ADK task without the dev prompting it. |

No phased rollout is needed because skills are inert markdown loaded per-developer — there is no shared state to stage, no cross-team dependency, and no integration surface to validate beyond "skills listed by the assistant".

---

## Summary (one paragraph)

`google-agents-cli v0.1.1` is a well-engineered PRE-GA tool aimed at greenfield single-project ADK deployments on Agent Runtime / Cloud Run / GKE. Its scope does not match ours: it does not model Shared VPC, VPC-SC, Model Armor, Secure Web Proxy, KMS CMEK, or cross-project IAM — all of which are live in this repo. Its scaffolded Terraform omits 7 of our 11 modules entirely and covers the other 4 only partially. Its CLI commands for deploy / publish / eval would require migrating from our Python-SDK flow to a Terraform-managed Reasoning Engine flow, which is a breaking state change for running deployments. The highest-value thing `agents-cli` offers us is its seven coding-assistant skills — authoritative, Google-authored, zero-runtime-risk. Adopt those; keep everything else.
