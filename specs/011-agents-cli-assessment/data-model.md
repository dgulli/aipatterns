# Phase 1 Data Model: `agents-cli` Assessment

**Feature**: `011-agents-cli-assessment`
**Date**: 2026-04-23

This assessment is documentation-only. The "data model" here is the structured shape of the capability matrices used throughout `research.md` — codified here so future re-assessments (R9 revisit triggers) produce comparable output.

## Entities

### Assessment target (external)

| Field | Value |
|-------|-------|
| `name` | `google-agents-cli` |
| `version_at_assessment` | `v0.1.1` |
| `stability` | PRE-GA (per Google service terms) |
| `distribution` | PyPI wheel (`uvx google-agents-cli setup`) |
| `upstream` | <https://github.com/google/agents-cli> |
| `docs` | <https://google.github.io/agents-cli/> |

### Repo artifact (under assessment)

Each AIPatterns artifact evaluated against `agents-cli`.

| Field | Type | Example |
|-------|------|---------|
| `path` | string (repo-relative) | `terraform/modules/networking` |
| `kind` | enum | `script` \| `tf_module` \| `tf_env_root` \| `archetype` \| `workflow` \| `lib` |
| `owner_feature` | string | `009-vertex-ai-networking-briefing`, `010-shared-vpc-support`, etc. |
| `agents_cli_equivalent` | string | `agents-cli infra single-project` (or `NONE`) |
| `coverage` | enum | `FULL` \| `PARTIAL` \| `NONE` |
| `verdict` | enum | `REPLACE` \| `KEEP` \| `HYBRID` \| `TRACK` |
| `rationale` | string | One-line explanation |

### Capability matrix (the research.md artefact)

The matrix is the join:

```text
(agents-cli command or resource) × (our artifact) → (coverage, verdict, rationale)
```

Rendered in `research.md` as:

- Per-command row in R1 (US1/FR-002 support)
- Per-flag comparison table in R2 (US1/FR-003)
- Per-module row in R3 (US2/FR-004)
- Per-archetype row in R4 (US3/FR-007)
- Decision table (R8) as the final join for developer guidance (FR-012)

## Validation rules

- Every row in the R3 Terraform-coverage table MUST have a non-empty `rationale` — no "???" or "TBD" entries (FR-004 + SC-002).
- Every row in R1 MUST classify the command as YES / NO / TRACK / N/A (FR-002).
- `coverage = FULL` MUST cite at least one specific Terraform resource from the agents-cli scaffold (not just an assertion).
- `verdict = REPLACE` is only valid when `coverage = FULL` AND `agents-cli`'s GA stability OR an explicit risk-acceptance statement is present.
- `verdict = HYBRID` is discouraged for this assessment (FR-009 requires a single overall recommendation; hybrid per-artifact verdicts are acceptable, but the `research.md` summary must still resolve to one of three overall outcomes).

## Relationships

```text
agents-cli (external)
     ↓ referenced-by
capability-matrix (in research.md)
     ↓ joined-with
repo-artifact (our code/modules/workflows)
     ↓ maps-to
verdict (KEEP | REPLACE | HYBRID | TRACK)
     ↓ rolls-up-to
overall recommendation (in plan.md §Summary)
     ↓ drives (if applicable)
migration roadmap (in plan.md §Complexity Tracking OR tasks.md)
```

## State transitions (for the external target)

`google-agents-cli` versioning is the input that drives re-assessment:

| From | To | Trigger | Action |
|------|----|---------|--------|
| PRE-GA v0.x | GA v1.0 | Google product release | Re-run this assessment against GA surface; update recommendation |
| v0.1.1 | v0.x.(1+n) | Minor release | Check release notes for Shared VPC / VPC-SC / GitLab support; if any land, re-run relevant section |
| v0.1.1 | deprecated | Google deprecation | Remove skills; no other adoption to unwind |

No state transitions for AIPatterns artifacts on this branch — this is a documentation-only feature.

## Anti-goals

- This data model does NOT define a machine-readable schema (JSON Schema / Protobuf). The matrices in `research.md` are human-authored tables. Automation would require a stability signal from `agents-cli` that v0.1.1 does not offer.
- This data model does NOT persist state between feature branches. Each re-assessment produces its own markdown under a new `specs/NNN-*` directory.
