# Implementation Plan: Assess `google/agents-cli` for simplifying AIPatterns

**Branch**: `011-agents-cli-assessment` | **Date**: 2026-04-23 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/011-agents-cli-assessment/spec.md`

## Summary

Produce a structured, decision-focused assessment of `google-agents-cli` v0.1.1 against every AIPatterns artifact it could plausibly replace: 4 lifecycle scripts, 11 Terraform modules, 5 archetypes, 3 CI workflows, and 1 evaluation harness. Output is documentation-only on this branch — no code, infra, or workflow files change. The deliverable is `research.md` with evidence tables + `plan.md` with a single overall recommendation (adopt fully / adopt partially / do not adopt yet) and, where applicable, a migration roadmap.

Technical approach: (1) read `agents-cli` upstream (README + SKILL.md files + referenced Terraform patterns) via the GitHub API; (2) scaffold a reference project locally via `uvx google-agents-cli` in a scratch directory (out of repo tree); (3) inventory the generated `deployment/terraform/` and compare resource-by-resource against our `terraform/modules/`; (4) compare CLI commands against our lifecycle scripts flag-for-flag; (5) write findings into `research.md` with explicit `FULL | PARTIAL | NONE` coverage annotations; (6) land a single recommendation that respects our banking-grade non-negotiables.

## Technical Context

**Language/Version**: Markdown (CommonMark) for all deliverables. No source code is added on this branch.
**Primary Dependencies**: `gh` CLI (to read agents-cli upstream), `uv` + `uvx` (to scaffold a reference `agents-cli` project locally for inspection), `terraform` CLI (to `terraform validate` / `terraform plan` the reference scaffold if useful), standard POSIX tools (`diff`, `find`, `grep`).
**Storage**: N/A — no persistent state. The reference scaffold lives in `/tmp/agents-cli-reference/` or similar, outside the repo working tree and not committed.
**Testing**: No automated tests. Validation is manual — the acceptance criteria (SC-001..SC-006 from `spec.md`) are inspected against the produced `research.md` / `plan.md` / `quickstart.md`.
**Target Platform**: N/A — deliverables are repo-local markdown files.
**Project Type**: Assessment / research feature. Documentation-only. Not a library, CLI, or infrastructure change.
**Performance Goals**: N/A.
**Constraints**:
- Time-boxed: aim for a 3000-word `research.md`, not 10000 words. Decisions over exhaustive detail.
- Documentation-only: this branch MUST NOT modify any `.tf`, `.py`, `.sh`, or `.github/workflows/*.yml` file. Migration work lives on future branches gated on this assessment's recommendation.
- Must respect committed production patterns: Shared VPC topology (feature 010), Model Armor floor settings (feature 009), VPC-SC perimeter design, banking-grade networking.
- `agents-cli` is PRE-GA — any adoption recommendation must factor stability risk.
**Scale/Scope**: 5 output documents (`research.md`, `plan.md` this file, `data-model.md`, `quickstart.md`, `tasks.md` generated later). No new directories added outside `specs/011-agents-cli-assessment/`.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Evaluated against `.specify/memory/constitution.md` v1.5.0.

| Principle | Compliance | Notes |
|-----------|------------|-------|
| I. GCP-First Infrastructure | Pass (trivially) | No infra changes on this branch. Assessment may *recommend* infra changes, but those land in a future branch. |
| II. Terraform Best Practices | Pass (trivially) | No `.tf` files edited. `research.md` evaluates whether a *future* migration would still satisfy this principle. |
| III. Simplicity Over Abstraction | Pass | This feature's entire purpose is to evaluate whether adopting `agents-cli` *would* simplify the repo. The assessment itself adds no abstraction — it's a decision document. |
| IV. Meaningful TDD | Pass (N/A) | No Python code added. TDD mandate does not apply to markdown research documents. |
| V. Deployability First | Pass (trivially) | No deployables. `quickstart.md` provides reproducible steps for a reader to recreate the assessment locally. |
| VI. Python and Bash | Pass (trivially) | No code added. Any commands referenced in `quickstart.md` (e.g. `uvx google-agents-cli`) are existing tools. |
| VII. CI & Testing Strategy | Pass (trivially) | No workflow changes. Existing `ci.yml` passes unchanged on this branch (docs-only diff). |

**Result**: All gates pass. No Complexity Tracking entries needed.

### Post-Design Re-check (after Phase 1)

Re-evaluated after writing `research.md`, `data-model.md`, `contracts/agents-cli-interface.md`, and `quickstart.md`.

| Principle | Result | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | Pass | No infra changes landed. `research.md` recommends keeping all existing GCP-native modules. |
| II. Terraform Best Practices | Pass | No `.tf` edits. `research.md` R3 explicitly protects committed Terraform from being replaced by a less-capable scaffold. |
| III. Simplicity Over Abstraction | Pass | The recommendation is minimal: adopt skills only. No new abstractions introduced on this branch. |
| IV. Meaningful TDD | Pass | Documentation-only; TDD mandate is for Python code changes. |
| V. Deployability First | Pass | `quickstart.md` provides 30-min reproducible steps for a reader to verify the findings locally. |
| VI. Python and Bash | Pass | No code added. All referenced commands (`uvx`, `gh`, `terraform`, `grep`) are existing tools. |
| VII. CI & Testing Strategy | Pass | No workflow modifications. Existing `ci.yml` unaffected by this docs-only branch. |

No new violations introduced in Phase 1. Recommendation (from `research.md §Summary`): **Adopt partially — install the seven `google-agents-cli-*` skills into coding-assistant configs; do NOT replace any script, Terraform module, archetype, or CI workflow. Revisit per §R9 triggers.**

## Project Structure

### Documentation (this feature)

```text
specs/011-agents-cli-assessment/
├── spec.md              # Feature spec — already written
├── plan.md              # This file
├── research.md          # Phase 0 — the actual assessment (command matrix, tf coverage table, recommendation)
├── data-model.md        # Phase 1 — minimal (entities already in spec); defines the capability-matrix shape
├── contracts/
│   └── agents-cli-interface.md   # Phase 1 — documents the agents-cli CLI surface we consume (for future re-assessment)
├── quickstart.md        # Phase 1 — "how a reader can reproduce this assessment in 30 minutes"
└── tasks.md             # /speckit.tasks output — NOT created by /speckit.plan
```

### Source Code (repository root)

**No source code changes on this branch.** This feature is documentation-only. The assessment may recommend changes to the below artifacts, but those land in future branches:

```text
# Candidate artifacts the assessment EVALUATES (but does not modify):
scripts/
├── deploy_agent.py              # Evaluated in US1
├── register_agent.py            # Evaluated in US1
├── deregister_agent.py          # Evaluated in US1
└── run_evaluation.py            # Evaluated in US1

src/
├── archetypes/                  # Evaluated in US3
│   ├── conversational/
│   ├── drafting/
│   ├── foundational/
│   ├── research/
│   └── verification/
└── evaluation/                  # Evaluated in US1 (linked to run_evaluation.py)

terraform/
├── modules/                     # Evaluated in US2 (11 modules)
│   ├── artifact-registry/
│   ├── cloud-dns/
│   ├── iam/
│   ├── kms/
│   ├── model-armor/
│   ├── networking/
│   ├── observability/
│   ├── pattern-b-agent-engine/
│   ├── pattern-c-external/
│   ├── secure-web-proxy/
│   └── vpc-sc/
└── environments/                # Evaluated in US2 (2 roots)
    ├── dev/
    └── staging/

.github/workflows/               # Evaluated in US4
├── ci.yml
├── deploy.yml
└── evaluate.yml
```

**Structure Decision**: This feature adds only documentation under `specs/011-agents-cli-assessment/`. No source directories, no configuration, no scripts. Any future migration work will create its own feature branches with its own `specs/NNN-*` directory and may alter the above artifacts; this assessment just produces evidence for those decisions.

## Complexity Tracking

> No Constitution Check violations. Section intentionally empty.
