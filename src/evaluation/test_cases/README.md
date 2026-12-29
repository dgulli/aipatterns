---
path: src/evaluation/test_cases
purpose: YAML test-case fixtures consumed by the evaluation runner to score archetype agents against contains/length/not_contains criteria.
languages: [yaml]
entry_points:
  - kind: import
    name: src.evaluation.runner.load_test_cases
    example: "from src.evaluation.runner import load_test_cases; cases = load_test_cases('src/evaluation/test_cases/foundational.yaml')"
  - kind: cli
    name: scripts/run_evaluation.py
    example: "uv run python scripts/run_evaluation.py --agent-module src.archetypes.foundational.agent --test-cases src/evaluation/test_cases/foundational.yaml"
depends_on:
  - pyyaml
related:
  - src/evaluation
  - src/archetypes/foundational
  - src/archetypes/drafting
  - src/archetypes/research
  - src/archetypes/conversational
  - src/archetypes/verification
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Evaluation Test Cases

## Purpose

This folder holds YAML fixtures that drive the agent evaluation framework in `src/evaluation`. Each file is a flat list of `test_cases`, one file per archetype, with per-case input prompts and expected-output criteria. The runner loads these files, sends each `input_prompt` to an agent, and scores the response against `expected_criteria`. The fixtures are the contract between the evaluation runner and the archetype agents under test, and they are the inputs the GitHub Actions and GitLab CI evaluation jobs consume.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `conversational.yaml` | fixture | Four cases for the conversational archetype: data lookup, task execution, ambiguous routing, and a multi-step lookup-then-flag flow. |
| `drafting.yaml` | fixture | Three cases for the drafting archetype: single-source memo, multi-source compliance report, and draft-with-review checklist. |
| `foundational.yaml` | fixture | Three cases for the foundational archetype: basic status query, API interaction, and a no-hallucination check via `not_contains`. |
| `research.yaml` | fixture | Three cases for the research archetype: open-banking regulation, APAC digital lending, and AI in fraud detection. |
| `verification.yaml` | fixture | Four cases for the verification archetype: complete document, missing fields, format error, and an iterative-fix prompt. |

Every file follows the schema enforced by `src/evaluation/runner.py::load_test_cases`:

```yaml
test_cases:
  - test_id: "<unique id>"
    input_prompt: "<prompt sent to the agent>"
    expected_criteria:
      contains: ["substring1", "substring2"]   # or min_length / not_contains
    timeout_seconds: 30
```

Supported `expected_criteria` keys are defined in `src/evaluation/criteria.py` (`EvalCriteria`): `contains`, `not_contains`, and `min_length`.

## Usage

Consumers load these fixtures through `src.evaluation.runner.load_test_cases`, which calls `yaml.safe_load` and returns the `test_cases` list as `list[TestCase]`. The CLI wrapper `scripts/run_evaluation.py` is the standard entry point and is what both `.github/workflows/evaluate.yml` and `.gitlab-ci.yml` invoke.

Run the foundational suite from a shell:

```bash
uv run python scripts/run_evaluation.py \
  --agent-module src.archetypes.foundational.agent \
  --test-cases src/evaluation/test_cases/foundational.yaml
```

Load and iterate cases programmatically:

```python
from src.evaluation.runner import load_test_cases, run_evaluation

cases = load_test_cases("src/evaluation/test_cases/conversational.yaml")
results = run_evaluation(my_agent_query_fn, cases)
```

To add a new archetype suite, drop a new `<archetype>.yaml` file in this folder using the schema above and pass its path with `--test-cases`. No code change to `runner.py` is required.

## Dependencies & Environment

- **External libraries**: `pyyaml` (transitive, parsed by `src/evaluation/runner.py`)
- **Tools**: `uv`, `pytest`
- **Env vars**: None needed to load the fixtures. Running them end-to-end against an archetype agent inherits whatever credentials and project configuration that agent requires (typically `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` for Vertex AI).

## Related Folders

- Parent: [`src/evaluation`](../) — runner, criteria, and the rest of the evaluation framework.
- Consumers:
  - [`src/archetypes/foundational`](../../archetypes/foundational/) — target of `foundational.yaml`.
  - [`src/archetypes/drafting`](../../archetypes/drafting/) — target of `drafting.yaml`.
  - [`src/archetypes/research`](../../archetypes/research/) — target of `research.yaml`.
  - [`src/archetypes/conversational`](../../archetypes/conversational/) — target of `conversational.yaml`.
  - [`src/archetypes/verification`](../../archetypes/verification/) — target of `verification.yaml`.

## Conventions & Gotchas

- `test_id` values are used as report keys; keep them unique within a file and stable across runs so CI history stays comparable.
- `contains` matching is substring-based and case-sensitive — see `src/evaluation/criteria.py` before adding new cases.
- One archetype per file. The runner has no notion of "all suites"; CI jobs invoke `scripts/run_evaluation.py` once per file.
