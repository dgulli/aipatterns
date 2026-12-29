# Contract: Folder README Schema

**Feature**: `008-folder-readmes` | **Date**: 2026-04-15
**Status**: Normative — every generated README MUST conform.

This document is the **contract** other tools and agents rely on when parsing folder-level READMEs in this repository. Any deviation from the shape below is a verifier failure.

## 1. File location & name

- One `README.md` per in-scope `CodeFolder`, at the folder root.
- Filename is literally `README.md` (case-sensitive, `.md` extension).
- Encoding is UTF-8, LF line endings.

## 2. Top-of-file: YAML frontmatter (required)

Every generated README MUST begin with a YAML frontmatter block. The block MUST be the very first bytes of the file.

```yaml
---
path: src/workflows/parallel
purpose: Parallel fan-out/fan-in ADK workflow that runs independent sub-agents concurrently and merges results.
languages: [python]
entry_points:
  - kind: import
    name: aipatterns.workflows.parallel.build_parallel_workflow
    example: "from aipatterns.workflows.parallel import build_parallel_workflow"
  - kind: test
    name: tests/integration/test_parallel_workflow.py
    example: "uv run pytest tests/integration/test_parallel_workflow.py"
depends_on:
  - google-adk
  - google-cloud-aiplatform
related:
  - src/workflows
  - src/workflows/core
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---
```

**Frontmatter field rules**

| Field | Type | Required | Constraint |
|-------|------|----------|------------|
| `path` | string | yes | Repo-relative POSIX path of THIS folder. MUST match the actual location. |
| `purpose` | string | yes | ≤140 characters. No markdown. No line breaks. |
| `languages` | list<string> | yes | Non-empty. Lower-case. Allowed: `python`, `bash`, `terraform`, `markdown`. |
| `entry_points` | list<object> | yes | At least one. See §2.1. |
| `depends_on` | list<string> | yes | Package/tool/GCP API names. Empty list `[]` allowed. |
| `related` | list<string> | yes | Repo-relative paths. MUST include the parent folder if the parent is itself a documented `CodeFolder`. |
| `generated_by` | string | yes | Fixed literal: `technical-writer:technical-writer`. |
| `generated_at` | string | yes | ISO-8601 date (YYYY-MM-DD). |

### 2.1 EntryPoint object

```yaml
- kind: import          # enum: import | cli | script | terraform_module | workflow | test
  name: <identifier>    # language-appropriate name
  example: "<one-liner>"  # literal, runnable
```

- `kind=import` → `name` is a Python dotted path; `example` is a literal `from … import …` or `import …` line.
- `kind=cli` → `name` is the command name; `example` is the full invocation (e.g. `uv run ruff check src/`).
- `kind=script` → `name` is the repo-relative script path; `example` is the invocation (`bash scripts/ci/run_ci.sh`).
- `kind=terraform_module` → `name` is the module source path; `example` is the `module "..." { source = "..." }` stanza header.
- `kind=workflow` → `name` is the workflow filename under `.github/workflows/`; `example` is the trigger (`on: push`, `workflow_dispatch`, etc.).
- `kind=test` → `name` is a pytest node id or test file path; `example` is the invocation.

## 3. Section structure (required order)

After the frontmatter, the body MUST contain the following sections, in this exact order, with exactly these H2 headings:

```markdown
# <Human-friendly title>

## Purpose

<One short paragraph: WHAT this folder is and WHY it exists. No history, no changelog.>

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `parallel_agent.py` | module | Builds the parallel ADK workflow |
| `merge.py` | module | Result-merging helpers |
| `__init__.py` | package init | Public re-exports |

## Usage

<How to consume the code. MUST name real symbols, files, or commands. Include at least one runnable example fenced in a code block.>

## Dependencies & Environment

- **External libraries**: `google-adk`, `google-cloud-aiplatform`
- **Tools**: `uv`, `pytest`
- **Env vars**: `GOOGLE_CLOUD_PROJECT`, `VERTEX_AI_LOCATION`
- **GCP APIs / IAM**: Vertex AI API; requires `roles/aiplatform.user`

## Related Folders

- Parent: [`src/workflows`](../README.md)
- Siblings: [`src/workflows/sequential`](../sequential/README.md), [`src/workflows/loop`](../loop/README.md)
- Consumers: [`tests/integration`](../../../tests/integration/README.md)

## Conventions & Gotchas *(optional — omit if empty)*

- <Non-obvious rule or edge case>
```

**Section rules**

- The H1 title is required and MUST describe the folder (e.g. `# Parallel Workflow`, not `# README`).
- H2 headings MUST appear exactly as written above, in the order shown.
- `Contents` MUST be a Markdown table with columns `File / Subfolder`, `Kind`, `Description`.
- `Usage` MUST include at least one fenced code block with a runnable example.
- `Dependencies & Environment` uses bullets with bolded labels as shown; use the literal label `**External libraries**`, `**Tools**`, `**Env vars**`, `**GCP APIs / IAM**`. Any label with nothing to say MAY be omitted.
- `Related Folders` MUST link at minimum to the parent folder (if the parent is itself documented). Links use Markdown relative paths.
- `Conventions & Gotchas` is optional. If absent, the H2 header is also absent (do not write an empty section).

## 4. Prose rules

- **Audience**: a new technical contributor AND an AI agent arriving cold. Write for both.
- **Voice**: declarative, present tense. Prefer short sentences.
- **Grounding**: every file, symbol, command, or dependency named in prose MUST exist. See §5.
- **No history**: do not write changelogs, migration notes, or reference issue numbers.
- **No summaries of sibling folders**: link to them instead.
- **No generic boilerplate**: do not say "This folder contains code for the project." Say what it actually does.

## 5. Verification rules (enforced by `scripts/ci/verify_folder_readmes.sh`)

The verifier MUST pass ALL of these checks for every generated README:

| # | Check | Failure mode |
|---|-------|--------------|
| V-1 | File exists at `<folder>/README.md` for every in-scope `CodeFolder`. | Missing README → FAIL. |
| V-2 | First bytes of file are `---\n`; frontmatter parses as YAML; closes with `---\n`. | Malformed frontmatter → FAIL. |
| V-3 | All required frontmatter fields present and non-empty. | Missing field → FAIL. |
| V-4 | `frontmatter.path` equals the actual folder path. | Mismatch → FAIL. |
| V-5 | `generated_by` equals `technical-writer:technical-writer`. | Mismatch → FAIL. |
| V-6 | Body contains H2 headings `Purpose`, `Contents`, `Usage`, `Dependencies & Environment`, `Related Folders` in that order. | Out-of-order / missing → FAIL. |
| V-7 | Every file name appearing in backticks in the body exists in the target folder OR in an explicitly linked folder. | Broken file reference → FAIL (with list). |
| V-8 | Every Python import path in the frontmatter resolves to a real module under `src/`. | Broken import → FAIL. |
| V-9 | Every dependency in `depends_on` appears in `pyproject.toml`/`uv.lock` (Python) or a Terraform `required_providers` block (HCL). | Phantom dependency → FAIL. |
| V-10 | The `Related Folders` section includes a link to the parent folder's README, if the parent is itself a documented `CodeFolder`. | Missing parent link → FAIL. |
| V-11 | No pre-existing README was modified by this feature (git-diff check against the merge base). | Modified README → FAIL. |

Violations are reported as `<folder>: <check-id>: <detail>`. The verifier exits non-zero on any failure.

## 6. Non-goals of this contract

- No JSON schema export; the YAML frontmatter IS the schema.
- No template for the root repo `README.md` (already exists and is out of scope).
- No contract for `Conventions & Gotchas` content beyond "optional, omit if empty".
- No cross-repo contract; this schema is scoped to the AIPatterns repository only.
