---
path: src/evaluation
purpose: Lightweight YAML-driven agent evaluation framework that runs prompt test cases against a callable agent and checks responses against criteria.
languages: [python]
entry_points:
  - kind: import
    name: src.evaluation.runner.run_evaluation
    example: "from src.evaluation.runner import load_test_cases, run_evaluation, print_results"
  - kind: import
    name: src.evaluation.criteria.evaluate_response
    example: "from src.evaluation.criteria import evaluate_response"
  - kind: test
    name: tests/evaluation/test_foundational.py
    example: "uv run pytest tests/evaluation/"
depends_on:
  - pyyaml
related:
  - src
  - src/evaluation/test_cases
  - tests/evaluation
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Agent Evaluation Framework

## Purpose

This folder provides a small, dependency-light evaluation harness for ADK agents. It loads prompt-based test cases from YAML files, sends each prompt to a caller-supplied agent function, and validates the response against declarative criteria (`contains`, `not_contains`, `regex`, `min_length`). It is designed to plug into CI and to be reused across every archetype in the repository.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `runner.py` | module | `load_test_cases`, `run_evaluation`, and `print_results` — load YAML cases, drive an agent callable, and report PASS/FAIL. |
| `criteria.py` | module | `EvalCriteria` TypedDict and `evaluate_response` — pure-Python checker supporting `contains`, `not_contains`, `regex`, and `min_length`. |
| `__init__.py` | package init | Empty marker — makes the folder an importable Python package. |
| `test_cases/` | subfolder | YAML test-case files, one per archetype (`foundational.yaml`, `conversational.yaml`, `drafting.yaml`, `research.yaml`, `verification.yaml`). |

## Usage

Wire an agent query function (any `Callable[[str], str]`) into `run_evaluation` together with a list of test cases loaded from one of the YAML files in `test_cases/`.

```python
from src.evaluation.runner import load_test_cases, run_evaluation, print_results


def agent_query_fn(prompt: str) -> str:
    # Replace with a real ADK runner call that returns the final agent response.
    return "ok"


cases = load_test_cases("src/evaluation/test_cases/foundational.yaml")
results = run_evaluation(agent_query_fn, cases)
all_passed = print_results(results)
```

Each YAML file under `test_cases/` follows the schema documented in `runner.load_test_cases`:

```yaml
test_cases:
  - test_id: "foundational_basic_query"
    input_prompt: "What is the status of the system?"
    expected_criteria:
      min_length: 10
    timeout_seconds: 30
```

The pytest suites in `tests/evaluation/` (`test_foundational.py`, `test_conversational.py`, `test_drafting.py`, `test_research.py`, `test_verification.py`) consume these helpers and can be executed with:

```bash
uv run pytest tests/evaluation/
```

## Dependencies & Environment

- **External libraries**: `pyyaml` (used by `runner.load_test_cases` to parse the YAML test-case files); standard library `re` and `pathlib`.
- **Tools**: `uv` (package manager), `pytest` (used by the consuming suites in `tests/evaluation/`).
- **Env vars**: None required by this folder. The agent callable passed into `run_evaluation` may itself require ADK / Vertex AI credentials.

## Related Folders

- Parent: [`src`](../README.md) — top of the source tree.
- Children: [`src/evaluation/test_cases`](./test_cases/) — YAML prompt fixtures grouped by archetype.
- Consumers: [`tests/evaluation`](../../tests/evaluation/) — pytest modules that drive `run_evaluation` against each archetype.

## Conventions & Gotchas

- `evaluate_response` does case-insensitive matching for `contains` and `not_contains` (both sides are lower-cased). Regex matching via `re.search` is case-sensitive unless the pattern itself sets a flag.
- `timeout_seconds` is part of the YAML schema but is **not** enforced by `run_evaluation`; the caller's `agent_query_fn` is responsible for honouring timeouts.
- `pyyaml` is imported as `yaml` in `runner.py` but is pulled in transitively via `google-adk` — there is no direct entry in the top-level `pyproject.toml` `dependencies` list.
