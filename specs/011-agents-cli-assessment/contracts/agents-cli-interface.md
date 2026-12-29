# Contract: `agents-cli` — consumed external interface

**Kind**: External CLI surface (we document what we consume, not what we publish)
**Version pinned at assessment**: `google-agents-cli v0.1.1`
**Feature**: `011-agents-cli-assessment`

This document captures the subset of `agents-cli`'s CLI + skills surface that this assessment references. It serves two purposes: (1) anchor the assessment to a specific version so re-assessments (per revisit triggers R9 in `research.md`) can diff precisely, and (2) record what we adopt vs what we consciously skip.

## Installation contract

### Adopted

| Path | How | Why |
|------|-----|-----|
| Skills under `skills/google-agents-cli-*/SKILL.md` | `uvx google-agents-cli setup` OR `npx skills add google/agents-cli` | Loaded by the developer's coding assistant; zero runtime footprint on this repo |

### Not adopted (reference for future re-assessment)

| Path | Not adopted because |
|------|---------------------|
| `agents-cli` binary on developer PATH | Not needed — we don't call the CLI from any committed script or workflow |
| Scaffolded project structure (`deployment/terraform/{single-project,cicd}/`, `app/app_utils/deploy.py`, `tests/eval/evalsets/`) | Incompatible with existing structure; see research.md R3 + R4 |

## CLI command surface (v0.1.1)

For each command, the assessment records: our position today and the revisit condition.

### Setup / metadata

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli setup` | Use for skill installation ONLY | Not applicable |
| `agents-cli info` | N/A — no `agents-cli` project in this repo | Not applicable |
| `agents-cli update` | Use for skill refresh | Not applicable |
| `agents-cli login` | N/A — `gcloud auth` is already our auth flow | Never |

### Scaffolding

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli scaffold create <name> --prototype --agent <template>` | Use for greenfield A2A prototypes in scratch dirs (throwaway) | Never adopted wholesale — our archetypes are the canonical source |
| `agents-cli scaffold enhance .` | Not applicable — our repo is already "enhanced" in our own shape | Would require rewriting the repo's project model |
| `agents-cli scaffold upgrade` | Not applicable | Tied to `enhance` adoption |

### Develop

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli run "prompt"` | Not adopted — we have our own dev loop | Low priority; consider if we add `agents-cli playground` for local testing |
| `agents-cli install` | Not adopted — `uv sync` works | Never |
| `agents-cli lint` | Not adopted — `scripts/ci/lint.sh` already runs `ruff check` + `ruff format --check` | Never |

### Evaluate

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli eval run` | Not adopted — see research.md R2 (custom `criteria.py` incompatible) | When `src/evaluation/criteria.py` is being substantially rewritten, OR agents-cli adds pluggable custom-criteria |
| `agents-cli eval compare` | Coupled to `eval run`; same verdict | Same |

### Deploy & Publish

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli deploy` | Not adopted — Terraform-managed Reasoning Engine conflicts with our SDK-based `scripts/deploy_agent.py` | GA + Shared VPC support + state-migration path for existing deployments |
| `agents-cli publish gemini-enterprise` | Not adopted — our `scripts/register_agent.py` is standalone; agents-cli requires `deployment_metadata.json` from `agents-cli deploy` | After `agents-cli deploy` adoption (if ever) |

### Infrastructure

| Command | Today | Revisit when |
|---------|-------|--------------|
| `agents-cli infra single-project --project <ID>` | Not adopted — does NOT cover Shared VPC / VPC-SC / Model Armor / SWP | When agents-cli's scaffolded infra supports `host_project_id` cross-project placement + VPC-SC perimeter + Model Armor template |
| `agents-cli infra cicd --cicd-runner <github_actions\|cloud_build>` | Not adopted — GitLab CI not supported; feature 006 mirrors CI in GitLab | When `--cicd-runner gitlab_ci` lands, or for GitHub Actions-only deployments |
| `agents-cli infra datastore` | Track — we don't use RAG yet | Assess when we first add RAG (new feature scope) |
| `agents-cli data-ingestion` | Track — paired with `infra datastore` | Same trigger as `infra datastore` |

## Skills surface (adopted, v0.1.1)

Each skill is a markdown file with YAML frontmatter. Loaded by coding assistants when the relevant topic arises.

| Skill ID | Topic |
|----------|-------|
| `google-agents-cli-workflow` | Dev lifecycle, phases, code preservation |
| `google-agents-cli-adk-code` | ADK Python API reference (agents, tools, callbacks, state) |
| `google-agents-cli-scaffold` | Scaffold CLI flags + template mapping |
| `google-agents-cli-eval` | Eval metrics reference, LLM-as-judge, conversation simulation |
| `google-agents-cli-deploy` | Deploy-target decision matrix, Terraform patterns, testing |
| `google-agents-cli-publish` | Gemini Enterprise registration |
| `google-agents-cli-observability` | Cloud Trace, prompt-response logging, BigQuery analytics |

## Breakage contract

If `agents-cli` (upstream) changes in a way that breaks the above:

- **Skills renamed/removed**: developer's coding assistant fails to load them; low-impact (fall back to general Google ADK docs). No repo change needed.
- **New commands added**: re-assess whether any new command (e.g. `infra gitlab` if it ever lands) flips a "not adopted" verdict. Update this contract doc in a new feature branch.
- **Removed commands**: the ones we listed as "not adopted" are by definition not our problem. If a listed command disappears, remove its row in the next re-assessment.
- **Major version bump (v1.x)**: this contract is no longer normative; re-run the full assessment in a new feature branch (`012-agents-cli-v1-assessment` or similar).

## Non-contracts

- We do not constrain `agents-cli`'s own behaviour. They're free to change it.
- We do not commit to any version of `agents-cli` beyond the skills installation (which updates independently).
- This document is read-only to the assessment; it is not consumed by any script or CI pipeline.
