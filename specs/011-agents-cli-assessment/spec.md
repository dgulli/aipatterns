# Feature Specification: Assess `google/agents-cli` for simplifying AIPatterns

**Feature Branch**: `011-agents-cli-assessment`
**Created**: 2026-04-23
**Status**: Draft
**Input**: User request: *"review https://github.com/google/agents-cli and assess how this new cli could help simplify this repo"*

## Context

Google published [`google/agents-cli`](https://github.com/google/agents-cli) (PyPI: `google-agents-cli`, current `v0.1.1`, PRE-GA) in 2026. It bundles:

- A Python CLI (`agents-cli`) with commands for `scaffold`, `deploy`, `publish gemini-enterprise`, `eval`, `infra single-project`, `infra cicd`, `infra datastore`, `data-ingestion`.
- Seven "agent skills" (markdown) that any coding-assistant (Claude Code, Gemini CLI, Codex) can load to learn ADK development, evaluation, deployment, publishing, observability, and scaffolding.
- Scaffolded Terraform patterns under `deployment/terraform/single-project/` and `deployment/terraform/cicd/` plus pre-canned GitHub Actions / Cloud Build CI pipelines.

The AIPatterns repo today implements many of these capabilities as bespoke code:

- `scripts/deploy_agent.py` — wraps Vertex AI Reasoning Engine deployment; consumed by `ci.yml` and `deploy.yml`.
- `scripts/register_agent.py` / `scripts/deregister_agent.py` — Gemini Enterprise agent registration.
- `scripts/run_evaluation.py` + `src/evaluation/{criteria.py,runner.py,test_cases/}` — bespoke evaluation harness.
- `terraform/modules/` — 11 custom modules (`networking`, `cloud-dns`, `iam`, `artifact-registry`, `model-armor`, `observability`, `pattern-b-agent-engine`, `pattern-c-external`, `vpc-sc`, `kms`, `secure-web-proxy`).
- `terraform/environments/{dev,staging}/` — 2 root modules; `dev` self-creates VPC, `staging` consumes existing VPC (including Shared VPC per feature 010).
- `src/archetypes/` — 5 archetypes (`conversational`, `drafting`, `foundational`, `research`, `verification`).
- `.github/workflows/` — 3 workflows (`ci.yml`, `deploy.yml`, `evaluate.yml`).

This feature produces a written assessment + recommendation (adopt fully, partially, or not yet) across each replacement surface. The goal is evidence-based simplification, not a speculative migration.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Agent-lifecycle scripts: can `agents-cli` replace them? (Priority: P1)

As the engineer maintaining `scripts/deploy_agent.py`, `scripts/register_agent.py`, `scripts/deregister_agent.py`, and `scripts/run_evaluation.py`, I want a clear answer on whether `agents-cli deploy` / `agents-cli publish gemini-enterprise` / `agents-cli eval run|compare` can replace them, what I'd lose, and what I'd gain.

**Why this priority**: These four scripts are thin-but-brittle wrappers around Vertex AI / Gemini Enterprise APIs. They drift from upstream API changes and we pay a maintenance tax. If `agents-cli` covers our use cases, deleting them is the biggest simplification win available.

**Independent Test**: For each candidate replacement, I can read the assessment matrix and cite: (a) which of our scripts' command-line flags map to which `agents-cli` flags; (b) which flags have no counterpart; (c) whether the functional gap is acceptable. The matrix ships as part of `research.md` and a small set of side-by-side command examples in `quickstart.md`.

**Acceptance Scenarios**:

1. **Given** `scripts/deploy_agent.py --agent-dir <dir> --project-id <p> --region <r> --display-name <n>`, **When** the assessment is read, **Then** a reader can determine the exact `agents-cli deploy` invocation that would replace it (including deployment target — `agent_runtime` by default — and any missing flags documented explicitly).
2. **Given** `scripts/register_agent.py --project-id --app-id --agent-name --reasoning-engine-id`, **When** the assessment is read, **Then** a reader can see the `agents-cli publish gemini-enterprise` equivalent and any behavioural differences.
3. **Given** `scripts/run_evaluation.py --test-cases <file> --agent-engine-id <id> --project-id <p>`, **When** the assessment is read, **Then** a reader understands whether `agents-cli eval run` supports our `src/evaluation/criteria.py` custom criteria or requires migration to agents-cli's evaluation format.
4. **Given** any gap identified in (1)-(3), **When** the assessment is read, **Then** each gap carries a stated mitigation or a recommendation to keep the bespoke script for that code path.

---

### User Story 2 — Terraform modules: could `agents-cli infra` replace any of them? (Priority: P1)

As the engineer maintaining 11 Terraform modules + 2 environment roots, I want to know whether `agents-cli infra single-project` and `agents-cli infra cicd` obviate any of our custom modules, and specifically whether our **Shared VPC / PSC / VPC-SC / Model Armor / Secure Web Proxy / Cross-Project IAM** patterns are representable in `agents-cli`'s generated Terraform.

**Why this priority**: Infrastructure is the biggest body of code (12 `.tf` files in modules alone, plus 2 environment roots). If `agents-cli`-generated Terraform covers any non-trivial fraction, we should adopt it. If it doesn't cover our enterprise networking requirements, that's a sharp stake in the ground — we keep our modules and the decision is settled.

**Independent Test**: Given a scaffolded sample project (`agents-cli scaffold create <name> --deployment-target agent_runtime --region australia-southeast1 --prototype`) with `--cicd-runner github_actions`, I can:
- Enumerate every file under `deployment/terraform/` it generates.
- Match each generated resource against our `terraform/modules/*/main.tf` by Google provider resource type + purpose.
- Identify what `agents-cli` covers vs our gaps (Shared VPC inputs, VPC-SC perimeter, Model Armor template + floor settings, Secure Web Proxy for internet egress, cross-project IAM).
- Conclude: none, some, or all of our modules could be replaced, with a written rationale per module.

**Acceptance Scenarios**:

1. **Given** a fresh scaffold of an `agent_runtime` project with GitHub Actions CI, **When** the generated `deployment/terraform/` is inspected, **Then** the assessment lists every resource it creates and maps it to (or flags its absence vs) our modules.
2. **Given** the enterprise networking patterns in feature `010-shared-vpc-support` (PSC subnet in host project, DNS zone in host project, cross-project Vertex AI SA IAM bindings, network attachment in service project), **When** the assessment is read, **Then** it states explicitly whether `agents-cli`-generated Terraform supports this topology, and if not, what the gap is.
3. **Given** the security modules (VPC-SC perimeter, Model Armor floor settings, Secure Web Proxy, KMS CMEK), **When** the assessment is read, **Then** it states whether `agents-cli` covers them out-of-box, as opt-in flags, or not at all.
4. **Given** any coverage gap, **When** the assessment is read, **Then** the recommendation makes it unambiguous whether we keep our module(s) or plan a hybrid (e.g. `agents-cli` handles the service-project-side basics while our modules stay for networking/security).

---

### User Story 3 — Scaffold templates vs our archetypes (Priority: P2)

As the engineer maintaining `src/archetypes/{conversational,drafting,foundational,research,verification}/`, I want to know whether the `agents-cli scaffold` templates (`agentic_rag`, `adk_a2a`, etc.) cover the same territory, and whether starting **new** archetypes with `agents-cli scaffold enhance` would be a cleaner path.

**Why this priority**: Archetypes are the consumer-facing surface. We don't want two scaffolding systems; pick one and stick with it. But archetypes are already shipped, and rewriting them has no business value if the current ones work.

**Independent Test**: I can read the assessment and, for each of our five archetypes, see: (a) which `agents-cli` scaffold template (if any) is the closest match; (b) whether a port would be material churn or cosmetic; (c) whether our archetype's distinctive features (e.g. the A2A protocol wiring in `multi-agent-a2a-complete`) are present in any scaffold template. The recommendation states "keep existing archetypes as-is + use `agents-cli scaffold enhance` for future work" OR "migrate archetype X" with clear rationale.

**Acceptance Scenarios**:

1. **Given** our five archetypes, **When** the assessment is read, **Then** each archetype has an "agents-cli equivalent" (name + flags) or an explicit "no equivalent — keep as-is".
2. **Given** a greenfield archetype request in the future, **When** the assessment is read, **Then** the recommendation on whether to scaffold it with `agents-cli` or add it to `src/archetypes/` is unambiguous.

---

### User Story 4 — CI/CD integration given GitLab-CI plans (Priority: P2)

As a platform engineer adapting the repo's GitHub Actions to an enterprise GitLab CI environment (feature `006-gitlab-ci-adaptation`), I want to know whether `agents-cli infra cicd --cicd-runner github_actions | cloud_build` helps or hinders the GitLab migration, because many regulated financial services enterprises standardize on GitLab CI rather than GitHub Actions or Cloud Build.

**Why this priority**: If `agents-cli` only generates pipelines for the two runners it supports, and we need GitLab, then the `infra cicd` command is not a straight substitute. We need to understand whether agents-cli's scaffolded pipelines are portable to GitLab or whether adopting them traps us on GitHub Actions.

**Independent Test**: I can read the assessment and see: (a) which runners `agents-cli` supports natively; (b) whether its scaffolded pipelines are thin enough to port to GitLab CI; (c) a concrete recommendation for the GitLab adaptation path that accounts for `agents-cli` (use it, wrap it, ignore it).

**Acceptance Scenarios**:

1. **Given** the `agents-cli infra cicd` supported runners (`github_actions`, `cloud_build`), **When** the assessment is read, **Then** the impact on feature `006-gitlab-ci-adaptation` is stated explicitly.
2. **Given** a GitLab CI enterprise target, **When** the assessment is read, **Then** the recommended CI/CD path (keep our GitHub Actions, adopt agents-cli's, or build a thin GitLab port) is clear.

---

### User Story 5 — Migration roadmap (Priority: P3)

As the engineer who will execute any recommended adoption, I want a phased roadmap that sequences the adoption to minimise disruption, names owners/artifacts per step, and defines go/no-go gates.

**Why this priority**: Lowest priority because nothing here is actionable until US1-US4 conclude. But if the conclusion is "adopt partially", the roadmap needs to exist before implementation starts — otherwise we end up with a hybrid maintained inconsistently.

**Independent Test**: If and only if US1-US4 recommend adopting some parts of `agents-cli`, a roadmap exists that names: the first script to migrate (with acceptance criteria), what changes in CI, what the rollback plan is, and what the "done" signal is.

**Acceptance Scenarios**:

1. **Given** a "adopt partially" recommendation from US1/US2, **When** the roadmap is read, **Then** it sequences changes in a way that keeps `ci.yml` green throughout (no big-bang switches).
2. **Given** a "do not adopt yet" recommendation, **When** the roadmap is read, **Then** it states the re-assessment trigger (e.g. "revisit after `agents-cli` reaches GA" or "revisit when VPC-SC support lands").

---

### Edge Cases

- **`agents-cli` is PRE-GA (`v0.1.1`)**: Its interface is subject to change, and Google explicitly notes "Pre-GA features are available 'as is' and might have limited support." Any adoption recommendation MUST account for this risk — do not recommend production-critical adoption without a stability gate.
- **Private wheel distribution**: The CLI is shipped as a pre-built `.whl` from PyPI; the source is not in the GitHub repo. Any deep customisation would require wheel-extraction, which is documented but not trivially CI-friendly.
- **Regulated FSI context**: This reference architecture targets regulated financial services (e.g., APRA-aligned) networking, VPC-SC, and Model Armor requirements. A recommendation that "simplifies" by removing those modules is NOT a simplification — it's a regression.
- **Existing production state**: We have real deployments (feature `010-shared-vpc-support` just merged). Any adoption path must avoid destroying-and-recreating live state.
- **Multi-tool confusion**: If we adopt `agents-cli` partially, developers must know when to use it vs when to use our custom tooling. The assessment MUST include a decision table to prevent foot-guns.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The assessment MUST reference `agents-cli` version `v0.1.1` explicitly and flag its PRE-GA status in the Summary of `research.md`.
- **FR-002**: The assessment MUST enumerate every `agents-cli` CLI command (from `README.md` + `skills/*/SKILL.md`) and classify each as (a) directly applicable to this repo, (b) not applicable, or (c) worth tracking for future consideration.
- **FR-003**: For each of the four lifecycle scripts (`deploy_agent.py`, `register_agent.py`, `deregister_agent.py`, `run_evaluation.py`), the assessment MUST produce a side-by-side flag comparison with the corresponding `agents-cli` command.
- **FR-004**: For each of the 11 Terraform modules in `terraform/modules/`, the assessment MUST state whether `agents-cli`-generated Terraform covers it (fully / partially / not at all), citing specific resources from a reference scaffold output.
- **FR-005**: The assessment MUST confirm whether `agents-cli`-generated Terraform supports the Shared VPC topology that feature `010-shared-vpc-support` just implemented (host-project subnet, host-project DNS zone, cross-project Vertex AI SA IAM, service-project network attachment).
- **FR-006**: The assessment MUST confirm whether `agents-cli`-generated Terraform supports each of: VPC-SC perimeter (service perimeter + ingress/egress policies), Model Armor template with floor settings, Secure Web Proxy for egress, KMS CMEK.
- **FR-007**: For each of the five archetypes in `src/archetypes/`, the assessment MUST name the closest `agents-cli` scaffold template (or "no match").
- **FR-008**: The assessment MUST state the impact on feature `006-gitlab-ci-adaptation` of adopting `agents-cli infra cicd` (which generates GitHub Actions or Cloud Build pipelines).
- **FR-009**: The assessment MUST produce one of three overall recommendations: "Adopt fully", "Adopt partially (with scope)", "Do not adopt yet (with revisit trigger)". Hedging is not an acceptable outcome.
- **FR-010**: If the recommendation is "Adopt partially", the assessment MUST include a phased migration roadmap with at least: first-deliverable script/module, success criteria, and rollback plan.
- **FR-011**: If the recommendation is "Do not adopt yet", the assessment MUST specify the objective trigger for re-evaluation (e.g. version reaches GA, specific feature lands, customer request).
- **FR-012**: The assessment MUST include a decision table ("when to use agents-cli vs when to use our tooling") sufficient to prevent tool-choice confusion for a developer joining the team.
- **FR-013**: The assessment MUST NOT recommend any change that would regress a committed production feature (e.g. feature `010-shared-vpc-support`'s Shared VPC topology, feature `009`'s Model Armor floor settings).
- **FR-014**: The `docs/tdd.md` technical design document MUST gain an "agents-cli skills integration" entry when the skills adoption recommendation (from `research.md §Summary` + `§R10`) is executed. This satisfies constitution §Development Workflow's TDD requirement for integrations. The entry MUST include: the chosen install command, a pointer to `research.md`, and a revisit trigger summary.

### Key Entities

- **Assessment target**: `google-agents-cli` v0.1.1 — upstream artifact being evaluated.
- **Replacement candidates** (AIPatterns artifacts possibly obviated):
  - 4 lifecycle scripts under `scripts/`
  - 11 Terraform modules under `terraform/modules/`
  - 5 archetypes under `src/archetypes/`
  - 3 CI workflows under `.github/workflows/`
  - 1 evaluation harness under `src/evaluation/`
- **Capability matrix**: The structured mapping of `agents-cli` commands/skills → repo artifacts they could replace → coverage gap.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `research.md` contains a side-by-side command-flag comparison for all 4 lifecycle scripts, with zero "TBD" / "unknown" entries.
- **SC-002**: `research.md` contains a module-by-module coverage table for all 11 Terraform modules, each annotated with `FULL | PARTIAL | NONE` and a rationale linking to specific `agents-cli` scaffolded resources.
- **SC-003**: `research.md` states unambiguously whether feature `010-shared-vpc-support`'s host-project topology is supported by `agents-cli`'s generated Terraform.
- **SC-004**: `plan.md` contains a single overall recommendation that fits exactly one of the three allowed outcomes in FR-009, with a named revisit trigger if applicable.
- **SC-005**: `quickstart.md` provides a reproducible command sequence for a developer to scaffold a reference `agents-cli` project locally, enumerate its generated Terraform, and verify the coverage claims in `research.md §R3` via targeted `grep -rEn` checks against the reference scaffold's `deployment/terraform/` — total time ≤ 30 min. (Targeted greps are preferred over a full `diff` against `terraform/environments/dev/` because only specific resource types — `google_access_context_manager_service_perimeter`, `google_model_armor_template`, `google_kms_crypto_key`, etc. — are load-bearing for the assessment.)
- **SC-006**: `research.md` contains two complementary tables serving FR-002 and FR-012: (a) a command-enumeration table (R1) listing every `agents-cli` CLI command with a YES/NO/TRACK verdict per repo applicability; and (b) a scenario-oriented decision table (R8) of ≤ 15 rows guiding developer tool-choice ("if a developer wants to X, use agents-cli / use our tooling"). R1 satisfies "covers every command"; R8 satisfies "fits on one screen for developer guidance".

## Assumptions

- We will NOT install `agents-cli` into the main branch environment as part of this assessment — research is conducted against a locally-scaffolded reference project that is not committed.
- The reference scaffold used for the assessment is **prototype-only** (`--prototype`) and targets `australia-southeast1` + `agent_runtime`, matching our repo's regional default and most-used deployment target.
- This feature produces **documentation only** — no Terraform, script, archetype, or workflow files change on this branch. Any approved migration work will occur on a separate feature branch.
- `agents-cli` releases are semver-compatible within a MAJOR version; `v0.x` carries breaking-change risk per PRE-GA labelling.
- Regulated FSI infrastructure controls (Shared VPC, VPC-SC, Model Armor, cross-project IAM) are non-negotiable and take precedence over any "simplification" that would remove them.
- Feature `006-gitlab-ci-adaptation` remains on the roadmap as committed; any `agents-cli` recommendation must be compatible with that eventual migration.
- The assessment is time-boxed: it is NOT exhaustive, it is decision-focused. A 3000-word research document is a success; a 10000-word research document is a failure.
