---
path: tests/evaluation
purpose: Evaluation tests that validate deployed archetypes produce domain-appropriate output and have correct agent structure.
languages: [python]
entry_points:
  - kind: test
    name: tests/evaluation/
    example: "uv run pytest tests/evaluation"
depends_on:
  - pytest
  - google-adk
related:
  - tests
  - tests/contract
  - tests/integration
  - src/archetypes
  - src/evaluation
  - .github/workflows
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Archetype Evaluation Tests

## Purpose

This folder holds the evaluation-tier tests defined by the project constitution (§VII): one test module per archetype in `src/archetypes/`, asserting that each archetype's agent graph is wired correctly and behaves appropriately for its domain. Per the constitution, evaluation tests split into two layers — structural tests that import the archetype and inspect its agent graph without contacting GCP, and behavioral tests that run against deployed agents on live Vertex AI through the `evaluate.yml` GitHub Actions workflow.

### Structural tests (no GCP)

The test modules in this folder are structural. Each module imports the archetype's `root_agent` directly and asserts on agent type, sub-agent composition, model IDs, tool names, and prompt content. They run with no credentials, no network calls, and no Vertex AI access — suitable for the standard `ci.yml` pipeline and local development.

### Behavioral tests (live Vertex AI)

Behavioral evaluation against deployed archetypes runs in the `evaluate.yml` workflow per constitution §VII. That workflow exercises the deployed agents end-to-end and is triggered manually (workflow dispatch), separate from the lint/test pipeline in `ci.yml`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `__init__.py` | package init | Empty marker — makes the folder a pytest-discoverable package. |
| `test_foundational.py` | test module | Structural tests for the foundational archetype: `SequentialAgent` wrapping a single `LlmAgent` with the `api_get` tool. |
| `test_conversational.py` | test module | Structural tests for the conversational archetype: routing `LlmAgent` with `data_lookup_agent` and `task_executor_agent` sub-agents and their MCP tools. |
| `test_drafting.py` | test module | Structural tests for the drafting archetype: `SequentialAgent` running `drafter` (with SharePoint MCP tools) then `reviewer`. |
| `test_research.py` | test module | Structural tests for the research archetype: `SequentialAgent` of a `ParallelAgent` (Vertex + Google search) followed by a `LoopAgent` containing the synthesis agent. |
| `test_verification.py` | test module | Structural tests for the verification archetype: `LoopAgent` with a `validator` `LlmAgent` carrying `check_field_completeness` and `check_format_rules` tools and the `VALIDATION_PASSED` exit keyword. |

## Usage

Run the full structural evaluation suite from the repository root:

```bash
uv run pytest tests/evaluation
```

Run a single archetype's tests, for example the research archetype:

```bash
uv run pytest tests/evaluation/test_research.py -v
```

Each test module imports `root_agent` from the matching module under `src/archetypes/` (e.g. `src.archetypes.research.agent`) and asserts on its structure. No fixtures, no mocks, no credentials.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `SequentialAgent`, `ParallelAgent`, `LoopAgent` used in assertions)
- **Tools**: `uv` (package manager), `pytest` (test runner)
- **Env vars**: None required for the structural tests in this folder. Behavioral tests run by `evaluate.yml` against live Vertex AI require standard ADK credentials (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`) and a deployed archetype.
- **GCP APIs / IAM**: None for structural tests. Behavioral tests require the Vertex AI API (`aiplatform.googleapis.com`) and a principal with `roles/aiplatform.user`.

## Related Folders

- Parent: [`tests`](../) — top-level test tree.
- Siblings:
  - [`tests/contract`](../contract/) — contract tests for external API shapes.
  - [`tests/integration`](../integration/) — integration tests for module wiring and Terraform validation.
- Subjects under test: [`src/archetypes`](../../src/archetypes/) — each archetype in this folder has a matching `test_*.py` module here.
- Supporting code: [`src/evaluation`](../../src/evaluation/) — evaluation harness used by the behavioral suite.
- Workflows: [`.github/workflows`](../../.github/workflows/) — `ci.yml` runs the structural tests; `evaluate.yml` runs the behavioral suite against deployed agents.
