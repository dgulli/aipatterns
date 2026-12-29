# Implementation Plan: Sessions + Memory Bank for Conversational Archetype

**Branch**: `016-sessions-memory-bank` | **Date**: 2026-04-25 | **Spec**: `specs/016-sessions-memory-bank/spec.md`  
**Input**: Feature specification from `specs/016-sessions-memory-bank/spec.md`

## Summary

Add managed session persistence and cross-session memory to the conversational archetype.
When `AGENT_ENGINE_ID` is set, the archetype exports `VertexAiSessionService` and
`VertexAiMemoryBankService` for Agent Runtime to wire into the ADK runner. Falls back to
`InMemorySessionService` / `None` when absent, keeping CI and local dev unchanged.
`deploy.yml` and `deploy_agent.py` gain `AGENT_ENGINE_ID` propagation.

## Technical Context

**Language/Version**: Python 3.11  
**Primary Dependencies**: `google-adk` (already installed), `google-cloud-aiplatform[agent_engines,adk]` (already installed)  
**Storage**: Agent Platform Sessions (GCP-managed) when `AGENT_ENGINE_ID` set; in-memory otherwise  
**Testing**: pytest  
**Target Platform**: Agent Runtime (GCP) for production; local Python for tests  
**Project Type**: ADK agent archetype + CI/CD workflow update  
**Performance Goals**: N/A — sessions managed entirely by the platform  
**Constraints**: CI must pass with no GCP credentials (`AGENT_ENGINE_ID` absent → no external calls)  
**Scale/Scope**: 5 files changed; ~80 lines of new Python; no new infrastructure

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| §I GCP-First | PASS | `VertexAiSessionService` is GCP-native; in-memory fallback for CI only |
| §II Terraform | PASS | No new Terraform resources; Agent Identity (013) covers IAM |
| §III Simplicity | PASS | Env-var gate is the simplest toggle; no abstractions added |
| §IV TDD | PASS | Evaluation tests updated first (RED), then implementation (GREEN) |
| §V Deployability | PASS | Bootstrap via `vars.AGENT_ENGINE_ID` GitHub Actions variable |
| §VI Python/Bash | PASS | Python only; no new Bash; `ruff` clean |
| §VII CI/Testing | PASS | All tests run without GCP credentials; live test is `pytest.mark.skip` |

## Project Structure

### Documentation (this feature)

```text
specs/016-sessions-memory-bank/
├── plan.md              # This file
├── spec.md              # Feature specification
├── research.md          # Phase 0 findings (all unknowns resolved)
├── data-model.md        # Session config model + state machine
├── quickstart.md        # Verification steps
└── tasks.md             # Task breakdown (/speckit.tasks output)
```

### Source Code (repository root)

```text
src/archetypes/conversational/
└── agent.py             # Add session_service + memory_service exports

scripts/
└── deploy_agent.py      # Add --agent-engine-id → env_variables in config

.github/workflows/
└── deploy.yml           # Output resource_id from deploy-agent; pass --agent-engine-id when vars.AGENT_ENGINE_ID set

tests/evaluation/
└── test_conversational.py   # Add session/memory service structure tests

tests/integration/
└── test_conversational_session_service.py   # NEW: live session test (skippable)

docs/
└── 016-sessions-memory-bank.md   # Branch documentation (constitution §Development Workflow)

docs/technical-overview/
└── 02-pattern-b-agent-engine.md  # Update to document session service wiring pattern
```

## Complexity Tracking

No constitution violations.
