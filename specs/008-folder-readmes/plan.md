# Implementation Plan: Per-Folder AI-Readable READMEs

**Branch**: `008-folder-readmes` | **Date**: 2026-04-15 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/008-folder-readmes/spec.md`

## Summary

Generate one `README.md` per in-scope code folder across the repo, using a shared machine-parseable structure (YAML frontmatter + fixed section order) so that both humans and AI agents can understand any folder in isolation. README authoring is performed with the `technical-writer:technical-writer` skill against a fixed template (see [contracts/readme-schema.md](./contracts/readme-schema.md)); folder-level framing may additionally draw on `technical-writer:technical-overview` for the repo's overall architecture context. This feature adds only new README files — no code or existing README is modified.

## Technical Context

**Language/Version**: Markdown (CommonMark + YAML frontmatter) for outputs; Bash (`set -euo pipefail`) for the scan/verification script; Python 3.11 is NOT required for this feature.
**Primary Dependencies**: `technical-writer:technical-writer` skill (authoring), `technical-writer:technical-overview` skill (repo-level framing — optional), standard POSIX tools (`find`, `grep`, `awk`) for scanning, `shellcheck` for the scan script.
**Storage**: Files on disk in the working tree; artifacts committed to the `008-folder-readmes` branch.
**Testing**: A Bash verification script (`scripts/ci/verify_folder_readmes.sh`) that enumerates in-scope folders, confirms each has a README, and validates the frontmatter schema + required section headings.
**Target Platform**: Developer workstation (Linux) and GitHub Actions `ci.yml` (optional enforcement is OUT OF SCOPE for this feature — see `research.md` R-6).
**Project Type**: Documentation-only change to an existing polyglot repo (Python + Bash + Terraform + Markdown design docs).
**Performance Goals**: Scan + verification completes in <30 s on a developer workstation (SC-006).
**Constraints**: Zero modifications to code or pre-existing READMEs (FR-010, FR-011, SC-002). No new runtime dependencies. No CI gate added in this feature.
**Scale/Scope**: Approximately 40–60 in-scope code folders across `src/`, `terraform/`, `scripts/`, `tests/`, `.github/actions/`, and selected `.specify/` tooling folders (final count produced in Phase 0 scan).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Evaluated against `.specify/memory/constitution.md` v1.5.0:

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | ✅ N/A | No cloud resources provisioned. |
| II. Terraform Best Practices | ✅ N/A | No Terraform changes. READMEs under `terraform/modules/*` document existing modules only. |
| III. Simplicity Over Abstraction | ✅ PASS | Pipeline is: scan folders → author README per folder via a shared template → verify. No new frameworks, no new tooling abstractions. No script generator, no doc site. |
| IV. Meaningful TDD | ✅ PASS (scoped) | This feature adds no Python. The one Bash verifier MUST have a smoke test (run it against the repo and confirm exit code + output). TDD does not apply to the README text itself. |
| V. Deployability First | ✅ PASS | Documentation-only change; the feature is "deployed" by merging the PR. |
| VI. Python and Bash | ✅ PASS | Verifier script is Bash, uses `set -euo pipefail`, must pass `shellcheck`. |
| VII. CI & Testing Strategy | ✅ PASS | No new CI workflow. The verifier lives under `scripts/ci/` so it CAN be wired into `ci.yml` later (follow-up), but enforcement is explicitly out of scope. |

**Result**: All gates pass. No complexity-tracking entries required.

## Project Structure

### Documentation (this feature)

```text
specs/008-folder-readmes/
├── plan.md                      # This file
├── research.md                  # Phase 0 output
├── data-model.md                # Phase 1 output (entity/schema model)
├── quickstart.md                # Phase 1 output (how to run scan + generate)
├── contracts/
│   └── readme-schema.md         # The shared README template + frontmatter schema
├── checklists/
│   └── requirements.md          # Spec quality checklist (already written)
└── tasks.md                     # Phase 2 output (NOT created by /speckit.plan)
```

### Source Code (repository root)

This feature only **adds** README files under existing folders. It also adds one new verification script. No existing file is modified.

```text
AIPatterns/
├── src/                         # Python source — candidate folders for READMEs
│   ├── agent_registration/      # → NEW README
│   ├── archetypes/              # → NEW README (+ one per subfolder: conversational, drafting, foundational, research, verification)
│   ├── connectors/              # → NEW README (+ sharepoint/)
│   ├── evaluation/              # → NEW README (+ test_cases/)
│   ├── integrations/            # → NEW README (+ generic_ui/, headless/)
│   ├── rag/                     # → NEW README
│   └── workflows/               # → NEW README (+ core/, loop/, mcp/, multi_agent/, parallel/, sequential/)
│
├── terraform/                   # → NEW README (root of IaC)
│   ├── environments/            # → NEW README (+ dev/, staging/)
│   └── modules/                 # → NEW README (+ one per module: artifact-registry/, cloud-dns/, iam/, kms/, model-armor/, networking/, observability/, pattern-b-agent-engine/, pattern-c-external/, vpc-sc/)
│
├── scripts/                     # → NEW README (+ ci/)
├── tests/                       # → NEW README (+ contract/, integration/, evaluation/, unit/)
│
├── .github/
│   ├── actions/guardrails/      # → NEW README (composite action / Python guardrail)
│   └── workflows/               # → NEW README (inventory of ci.yml / deploy.yml / evaluate.yml)
│
└── scripts/ci/
    └── verify_folder_readmes.sh # → NEW SCRIPT (verifier for SC-001/SC-003)
```

**Structure Decision**: No new source tree is introduced. READMEs are added to existing folders in place. The single new executable artifact is `scripts/ci/verify_folder_readmes.sh`, which lives alongside existing CI reproduction scripts per Principle VII. Final enumeration of in-scope folders is produced in Phase 0 and recorded in `research.md`; the exhaustive per-folder task list is generated by `/speckit.tasks`.

**Out of scope for this feature** (confirmed): `.venv/`, `.git/`, `.pytest_cache/`, `.ruff_cache/`, `.desloppify/`, `node_modules/`, `__pycache__/`, `specs/` (Spec-Kit output), `.specify/` (Spec-Kit tooling), `.claude/` (editor tooling), `Documentation/` (legacy, empty-ish), and `docs/technical-overview/` (already has a README).

## Authoring Tooling (binding)

Every generated README MUST be authored via the `technical-writer:technical-writer` skill, invoked once per in-scope folder, using the template and schema defined in [contracts/readme-schema.md](./contracts/readme-schema.md). Rationale: the skill enforces technical-writing best practices (audience framing, consistent section structure, scannable prose, accurate references) which directly satisfy FR-004, FR-005, FR-007, FR-008, FR-009 and SC-003 / SC-004.

For a fixed, closed list of "framing" folders, every authoring task MUST additionally invoke `technical-writer:technical-overview` first to pull authoritative context from `docs/technical-overview/`, then feed that context into the `technical-writer:technical-writer` pass. The framing list is:

1. `src/archetypes/`
2. `src/workflows/`
3. `terraform/`
4. `terraform/modules/`
5. `tests/`

No other folder uses `technical-writer:technical-overview`. Leaf folders (including every subfolder under the five above) receive only `technical-writer:technical-writer` with grounded per-folder context. This rule is deterministic: the same task list produces the same tool sequence every time, regardless of executor.

No other tool is permitted to generate README content in this feature. A folder-level README produced without the `technical-writer` skill does NOT satisfy FR-004 / FR-005.

## Complexity Tracking

No constitution violations — table intentionally omitted.
