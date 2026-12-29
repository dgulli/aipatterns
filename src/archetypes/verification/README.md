---
path: src/archetypes/verification
purpose: ADK verification archetype - a LoopAgent that iteratively validates documents against completeness, format, and policy rules until they pass.
languages: [python]
entry_points:
  - kind: import
    name: src.archetypes.verification.agent.root_agent
    example: "from src.archetypes.verification.agent import root_agent"
  - kind: test
    name: tests/evaluation/test_verification.py::TestVerificationArchetypeStructure
    example: "uv run pytest tests/evaluation/test_verification.py"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src/archetypes
  - src/archetypes/drafting
  - src/archetypes/research
  - src/archetypes/foundational
  - src/archetypes/conversational
  - tests/evaluation
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Verification Archetype

## Purpose

This folder implements the **verification** archetype: an ADK `LoopAgent` that wraps a single `LlmAgent` validator and re-runs it until the validator emits `VALIDATION_PASSED` or the iteration cap is reached. The validator inspects an input document against a fixed rule set (completeness, consistency, format, compliance, accuracy) using `FunctionTool` helpers, and on each pass either reports failures with suggested corrections or signals success. Use this archetype when a task requires iterative "check, fix, re-check" behavior rather than a single-shot evaluation.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `agent.py` | module | Defines the `check_field_completeness` and `check_format_rules` tools, the `validation_agent` `LlmAgent`, and the `root_agent` `LoopAgent` (`max_iterations=10`). |
| `prompt.py` | module | Holds `VALIDATION_PROMPT`, the validator instruction enumerating the rule set and the `VALIDATION_PASSED` exit signal. |
| `__init__.py` | package init | Empty marker - makes the folder an importable Python package. |
| `pyproject.toml` | uv workspace member | Declares this archetype as a uv workspace package depending on `google-adk` and `google-cloud-aiplatform[agent_engines,adk]`. |

## Usage

Import `root_agent` from `agent.py` and run it with any ADK runner. The loop terminates when the validator outputs the literal string `VALIDATION_PASSED` or after 10 iterations.

```python
from src.archetypes.verification.agent import root_agent

# root_agent is a google.adk.agents.LoopAgent named "verification_agent"
# wrapping a single LlmAgent ("validator") with the completeness and
# format FunctionTools. Pass the document or data to validate as the
# user input to your ADK runner.
```

The structural tests assert that `root_agent` is a `LoopAgent` with `max_iterations == 10`, that the wrapped validator is an `LlmAgent` with both tools attached, and that the prompt enumerates the expected rule keywords:

```bash
uv run pytest tests/evaluation/test_verification.py -v
```

Note that `check_format_rules` in `agent.py` is currently a placeholder that always returns `passed: True`; replace it with real format logic before relying on this archetype in production.

## Dependencies & Environment

- **External libraries**: `google-adk` (provides `LlmAgent`, `LoopAgent`, `FunctionTool`), `google-cloud-aiplatform[agent_engines,adk]`
- **Tools**: `uv` (workspace + package manager), `pytest` (structural tests)
- **Env vars**: None required for the structural tests in `tests/evaluation/test_verification.py`. Running the agent live against Vertex AI requires standard ADK credentials and a Gemini-enabled GCP project (`GOOGLE_CLOUD_PROJECT`, `GOOGLE_CLOUD_LOCATION`).
- **GCP APIs / IAM**: Vertex AI API (`aiplatform.googleapis.com`) when run live; requires a principal with `roles/aiplatform.user`.
- **Model**: `validation_agent` uses `gemini-3.8-flash`.

## Related Folders

- Parent: [`src/archetypes`](../) - catalogue of ADK agent archetypes.
- Siblings:
  - [`src/archetypes/drafting`](../drafting/) - iterative drafting archetype.
  - [`src/archetypes/research`](../research/) - research archetype.
  - [`src/archetypes/foundational`](../foundational/) - minimal foundational agent.
  - [`src/archetypes/conversational`](../conversational/) - conversational archetype.
- Consumers: [`tests/evaluation`](../../../tests/evaluation/) - `test_verification.py` validates this module's structure.

## Conventions & Gotchas

- The loop exit signal is the literal string `VALIDATION_PASSED` produced by the validator's LLM output; changing the wording in `prompt.py` will break loop termination.
- `check_format_rules` is an explicit stub (`TODO` in source) and unconditionally returns `passed: True`. Do not interpret a green format check as evidence of real validation until this is implemented.
- `max_iterations=10` is hard-coded on `root_agent`; adjust at the construction site in `agent.py` rather than at call time.
