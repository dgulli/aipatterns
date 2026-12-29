# Data Model: Gemini Enterprise Agent Platform Assessment

**Feature**: `012-agent-platform-assessment`

This is a documentation-only feature. The "data model" describes the entities used in the assessment capability matrix, not any runtime schema.

---

## Entities

### Announcement

A single capability released as part of the Gemini Enterprise Agent Platform rebranding or expansion.

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Identifier (e.g., `agent-identity`, `agent-gateway`) |
| `name` | string | Human-readable name |
| `launch_stage` | enum | `GA | Preview | Private Preview` |
| `doc_url` | string | Canonical Google documentation URL |
| `release_date` | date | Date of release note announcement |

### RepoArtifact

An existing AIPatterns artifact evaluated against each announcement.

| Field | Type | Description |
|-------|------|-------------|
| `path` | string | Relative path from repo root |
| `type` | enum | `script | terraform_module | archetype | workflow | doc` |
| `description` | string | One-line summary of the artifact's purpose |

### Assessment

The intersection of an Announcement with a RepoArtifact.

| Field | Type | Description |
|-------|------|-------------|
| `announcement_id` | string | FK to Announcement |
| `artifact_path` | string | FK to RepoArtifact |
| `verdict` | enum | `ADOPT | PARTIAL | DEFER | SKIP | INFORMATIONAL` |
| `priority` | enum | `HIGH | MEDIUM | LOW | —` |
| `rationale` | string | Why this verdict was reached |
| `blocker` | string? | If `DEFER`, what must be true before re-evaluating |
| `github_issue` | int? | Issue number created for this recommendation |

---

## Assessment Table (populated from research.md)

| Announcement | Artifact | Verdict | Priority |
|---|---|---|---|
| Agent Identity (GA) | `scripts/deploy_agent.py` | ADOPT | HIGH |
| Agent Identity (GA) | `terraform/modules/iam` | ADOPT | HIGH |
| Agent Identity (GA) | `.github/workflows/deploy.yml` | ADOPT | HIGH |
| Agent Identity (GA) | `terraform/modules/vpc-sc` | DEFER | LOW |
| Agent Gateway (Private Preview) | `terraform/modules/networking` | DEFER | — |
| Agent Gateway (Private Preview) | `terraform/modules/vpc-sc` | SKIP | — |
| Agent Gateway (Private Preview) | `terraform/modules/secure-web-proxy` | DEFER | — |
| Agent Registry (Public Preview) | `scripts/register_agent.py` | PARTIAL | MEDIUM |
| Agent Registry (Public Preview) | `.github/workflows/deploy.yml` | ADOPT | MEDIUM |
| Sessions + Memory Bank (GA) | `src/archetypes/conversational/agent.py` | ADOPT | MEDIUM |
| Sessions + Memory Bank (GA) | `src/archetypes/drafting/agent.py` | DEFER | LOW |
| Agent Observability (Preview) | `terraform/modules/observability` | INFORMATIONAL | LOW |
| Eval SDK (`client.evals`) | `scripts/run_evaluation.py` | SCOPE | MEDIUM |
| Eval SDK (`client.evals`) | `src/evaluation/` | SCOPE | MEDIUM |
| Platform rebrand | `scripts/*.py`, `docs/` | ADOPT | LOW |
| SDK v1.112.0 client pattern | `scripts/deploy_agent.py` | ALREADY COMPLIANT | — |
| Agent Runtime improvements | All | INFORMATIONAL | — |
