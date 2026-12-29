<!--
Sync Impact Report
- Version change: 1.6.1 → 1.6.2 (added technical overview update requirement)
- Modified sections:
  - Development Workflow: added "Technical overview updates" bullet requiring
    docs/technical-overview/ review before every PR
- Templates requiring updates:
  - .specify/templates/plan-template.md ✅ no changes needed
  - .specify/templates/spec-template.md ✅ no changes needed
  - .specify/templates/tasks-template.md ✅ no changes needed
- Follow-up TODOs: none

Prior history:
- Version change: 1.6.0 → 1.6.1 (added Mermaid diagrams requirement)
- Modified sections:
  - Development Workflow: updated "Branch documentation" bullet to reference
    Mermaid diagrams; added "Diagrams" bullet mandating Mermaid syntax for
    all diagrams in documentation
- Templates requiring updates:
  - .specify/templates/plan-template.md ✅ no changes needed
  - .specify/templates/spec-template.md ✅ no changes needed
  - .specify/templates/tasks-template.md ✅ no changes needed
- Follow-up TODOs: none

Prior history:
- Version change: 1.3.0 → 1.5.0 (added CI & Testing Strategy + Model Currency)
- Added principles:
  - VII. CI & Testing Strategy
- Added sections:
  - Model Currency (within Technology Constraints)
  - Testing Strategy (within principle VII)
  - GitHub Actions Workflows (within principle VII)
- Modified sections:
  - Technology Constraints: added CI workflow references
-->

# AIPatterns Constitution

## Core Principles

### I. GCP-First Infrastructure

All cloud services MUST use Google Cloud Platform. When multiple
providers could satisfy a requirement, GCP MUST be selected unless a
compelling, documented justification exists for an alternative.

- Default region: `us-central1` (supports the full Agent Platform stack:
  Agent Runtime, Sessions, Memory Bank, Agent Gateway, Agent Registry,
  full Model Armor including Malicious URI filtering, explicit Context
  Caching, and Secure Web Proxy; Gemini 3.x inference uses
  `--model-location global`).
- Regional overrides (e.g., `us-east1`, `europe-west4`,
  `australia-southeast1`/`australia-southeast2`) are supported via
  module variables; data residency policy is intentionally out of scope
  for this reference repository.
- All GCP resources MUST be provisioned through Terraform (see
  Principle II). No click-ops.

### II. Terraform Best Practices

All infrastructure MUST be defined as Terraform code following
HashiCorp and community best practices.

- Use modules for reusable components; keep root modules thin.
- Pin provider and module versions explicitly.
- Use `terraform fmt` and `terraform validate` in CI.
- State MUST be stored remotely (GCS backend) with state locking
  enabled.
- Separate environments (dev, staging, prod) via workspaces or
  directory structure — not variable toggles.
- Sensitive values MUST use Secret Manager or Terraform-native secrets
  handling; never commit secrets to source control.
- Plan output MUST be reviewed before any apply.

### III. Simplicity Over Abstraction

Start with the simplest solution that solves the current problem.
Do not design for hypothetical future requirements.

- Prefer flat, readable code over clever abstractions.
- Three similar blocks of code are better than a premature
  abstraction.
- Add indirection (interfaces, factories, registries) ONLY when a
  concrete, present need demands it — document the justification.
- YAGNI applies to infrastructure as well: do not provision services
  "just in case."
- Every layer of abstraction MUST justify its existence in terms of
  a real, current requirement.

### IV. Meaningful Test-Driven Development (NON-NEGOTIABLE)

When writing Python, TDD is mandatory. Tests MUST be written before
implementation. But tests MUST NOT be gamified.

- Red-Green-Refactor cycle: write a failing test, make it pass with
  the simplest code, then refactor.
- Test what matters: business logic, data transformations, error
  handling, edge cases that have real-world consequences.
- Do NOT write tests that merely mirror the implementation. A test
  that asserts `add(2, 3) == 5` when `add` literally returns `a + b`
  adds no value.
- Do NOT chase coverage numbers. 80% meaningful coverage is better
  than 100% hollow coverage.
- Integration and contract tests are preferred over unit tests that
  mock everything away.
- Every test MUST answer: "What real failure would this catch?"

### V. Deployability First

Every artifact MUST be deployable with minimal manual steps. If it
cannot be deployed easily, it is not done.

- Test whether the thing you are building actually deploys. Smoke
  tests and deployment validation are first-class concerns.
- Infrastructure changes MUST include a `terraform plan` dry-run in
  CI before merge.
- Python services MUST include a working Dockerfile or Cloud Run
  configuration and a documented deploy path.
- "Works on my machine" is not acceptable. Deployment must be
  reproducible from a clean checkout.
- Keep deployment scripts in bash; avoid bespoke deployment
  frameworks.

### VI. Python and Bash

The project's implementation languages are Python and Bash.

- Python for application logic, data processing, APIs, and tooling.
- Bash for glue scripts, CI/CD pipelines, and deployment automation.
- **`uv` is the mandatory Python package manager.** Use
  `pyproject.toml` for dependency declaration. No `requirements.txt`
  files — use `uv lock` for reproducible lockfiles and `uv sync`
  for installs.
- Follow PEP 8 and use type hints where they add clarity.
- Use `ruff` for linting and formatting.
- Bash scripts MUST use `set -euo pipefail` and pass `shellcheck`.
- Prefer standard library and well-maintained packages over niche
  dependencies.

### VII. CI & Testing Strategy (NON-NEGOTIABLE)

Every GitHub Actions workflow MUST pass before a task that creates
or modifies it is considered complete. "CI works locally" is not
sufficient — the workflow MUST be verified green in the actual
GitHub Actions environment.

#### GitHub Actions Workflows

Three workflows exist, each with a defined purpose:

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `ci.yml` | push/PR to main | Lint, guardrails, test, terraform validate + fmt |
| `deploy.yml` | manual dispatch | Terraform apply, agent deploy, Gemini registration |
| `evaluate.yml` | manual dispatch | Agent evaluation suite against deployed agents |

- Every workflow MUST have a corresponding local script in
  `scripts/ci/` that reproduces the same checks. A developer
  MUST be able to run the full CI suite locally before pushing.
- Workflow changes MUST be validated by pushing to a branch and
  confirming the run passes before the task is marked complete.
- Workflows MUST NOT use `continue-on-error: true` to mask
  failures.

#### Testing Strategy

The project uses a layered testing approach. Each layer tests
different failure modes:

**Contract tests** (`tests/contract/`):
- Validate API request/response shapes without calling live services.
- Cover: Discovery Engine registration API, Model Armor sanitization
  API, and any new external API integration.
- Run fast, no credentials needed, no network calls.
- Every external API integration MUST have a contract test.

**Integration tests** (`tests/integration/`):
- Validate that components work together correctly.
- Cover: Terraform module validation (`terraform validate`), pattern
  verifier behavior, MCP server tool exposure, workflow agent
  composition (correct sub-agents, correct types, correct wiring).
- May require local tools (terraform CLI) but MUST NOT require live
  GCP credentials.
- Every Terraform module and every workflow template MUST have an
  integration test.

**Evaluation tests** (`tests/evaluation/`):
- Validate that deployed archetypes produce domain-appropriate output.
- Cover: each archetype's agent structure, tool configuration, and
  expected behavioral properties.
- Structural tests (agent type, sub-agent count, tool presence) run
  without GCP. Behavioral tests against live agents run in the
  `evaluate.yml` workflow.
- Every archetype MUST have an evaluation test.

#### CI Guardrails

These checks run in `ci.yml` before tests and block the pipeline
on failure:

- **Ruff**: `uv run ruff check` and `uv run ruff format --check`
  on all Python code.
- **Shellcheck**: All `.sh` scripts in `scripts/` pass shellcheck.
- **Terraform fmt**: `terraform fmt -check -recursive` on all `.tf`
  files.
- **Terraform validate**: `terraform validate` on every module and
  environment.
- **Pattern verifier**: AST-based scan for unapproved model IDs and
  hardcoded secrets.
- **Model Armor check**: Sanitizes test prompts against the Model
  Armor template (when credentials available).

#### Definition of Done for CI Tasks

A task that creates or modifies a GitHub Actions workflow is NOT
complete until:

1. The workflow file is pushed to the branch.
2. The workflow runs in GitHub Actions (triggered by push or PR).
3. All jobs in the workflow pass (green check).
4. If a job requires secrets or infrastructure not yet available,
   the job MUST be conditional (`if: secrets.X != ''`) and the
   non-conditional jobs MUST still pass.

## Technology Constraints

- **Cloud provider**: Google Cloud Platform (GCP)
- **Default region**: `us-central1` (full Agent Platform service parity; override via Terraform/CLI variables as needed)
- **Infrastructure-as-code**: Terraform (>= 1.5)
- **Languages**: Python (>= 3.11), Bash
- **Package manager**: uv (pyproject.toml + uv.lock)
- **Testing framework**: pytest
- **Linting**: ruff (Python), shellcheck (Bash),
  terraform fmt + terraform validate (Terraform)
- **Container runtime**: Docker (for local dev and Cloud Run)
- **CI/CD**: GitHub Actions and GitLab CI (both supported via
  shared `scripts/ci/` scripts)
- **CI workflows**: ci.yml (lint/test), deploy.yml (infra/agent),
  evaluate.yml (agent evaluation)
- **Secrets management**: GCP Secret Manager
- **Default Gemini model**: `gemini-3.8-flash` (GA)
- **Approved models**: `gemini-3.8-flash`, `gemini-3.5-flash-lite`,
  `gemini-4-hydrogen`, `gemini-3.1-pro-preview`

### Model Currency

All agents MUST use the latest supported Gemini model. Prefer GA
models of the newest generation over preview or retiring models.

- The default model for all agents and workflows is
  `gemini-3.8-flash` (GA — fast, high-capability model optimised for
  agentic workflows).
- `gemini-4-hydrogen` (or `gemini-3.1-pro-preview`) MAY be used when
  the highest reasoning capability is required. Document the
  justification inline.
- `gemini-3.5-flash-lite` is permitted for latency- and
  cost-sensitive workloads.
- When a new Gemini generation reaches stable (GA), all agents MUST
  migrate to it within one sprint. Update the approved list in
  `.github/actions/guardrails/pattern_verifier.py` and all agent
  files.
- Deprecated/retired models (e.g., `gemini-2.0-flash`,
  `gemini-2.0-flash-lite`, `gemini-2.5-flash`, `gemini-2.5-pro`,
  `gemini-3-pro-preview`) MUST be removed from the codebase
  immediately upon deprecation.

## Development Workflow

- All changes go through pull requests with at least one review.
- CI MUST pass before merge: linting, tests, `terraform validate`,
  `terraform fmt`, and `terraform plan` (for infra changes).
- Commit messages follow conventional commits (`feat:`, `fix:`,
  `docs:`, `infra:`, `test:`, `refactor:`).
- Feature branches branch from `main` and merge back to `main`.
- Deployments to production require a successful staging deployment
  first.
- **Technical Design Document (TDD)**: A living markdown document
  (`docs/tdd.md`) MUST be updated before or alongside any code
  change. Every pattern, module, archetype, or integration MUST
  have its design documented in the TDD — including architecture
  decisions, component interactions, data flows, and security
  controls. Code without a corresponding TDD section is not
  considered complete.
- **Branch documentation**: Every feature branch MUST include a
  `docs/{branch-name}.md` file before the PR is opened. This file
  MUST cover: (1) what the branch introduces and why, (2) the
  architecture before and after (using Mermaid diagrams — see
  Diagrams rule below), (3) a table of files changed and what changed
  in each, and (4) verification steps a reader can run to confirm the
  changes. Use the `technical-writer:technical-writer` skill when
  authoring this document. A PR without a corresponding
  `docs/{branch-name}.md` is not complete.
- **Technical overview updates**: Before opening a PR, check whether
  any file in `docs/technical-overview/` needs updating to reflect
  the branch changes. If any chapter covers a component, module,
  pattern, or concept that changed on the branch, update it. Use the
  `technical-writer:technical-writer` skill. Chapters to check:
  `01-infrastructure.md` (Terraform modules/IAM), `02-pattern-b-agent-engine.md`
  (deploy script/SDK), `08-security.md` (identity/IAM/threat model),
  `appendix-glossary.md` (terminology). When in doubt, scan all
  chapters for stale references to changed resources or API shapes.
- **Diagrams**: All diagrams in documentation MUST use Mermaid syntax
  (fenced code blocks with language tag `mermaid`). ASCII art
  diagrams are NOT permitted. Use `flowchart TD` for dependency
  and data-flow diagrams, `sequenceDiagram` for request/response
  flows, and `graph LR` for horizontal component maps. Every
  Mermaid diagram MUST render correctly in GitHub's Markdown
  preview.

## Governance

This constitution is the authoritative source of project standards.
It supersedes ad-hoc decisions and informal conventions.

- **Amendments**: Any change to this constitution MUST be proposed via
  pull request, reviewed, and approved before merge. The amendment
  MUST include a version bump and updated Sync Impact Report.
- **Versioning**: MAJOR.MINOR.PATCH semantic versioning. MAJOR for
  principle removals or incompatible redefinitions, MINOR for new
  principles or material expansions, PATCH for clarifications.
- **Compliance**: All PRs and code reviews MUST verify adherence to
  these principles. Non-compliance MUST be flagged and resolved
  before merge.
- **Exceptions**: Any deviation from a principle MUST be documented
  inline with rationale and approved in the PR review.

**Version**: 1.6.2 | **Ratified**: 2026-03-27 | **Last Amended**: 2026-04-25
