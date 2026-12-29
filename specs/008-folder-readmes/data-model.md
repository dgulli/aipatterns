# Phase 1 Data Model: Per-Folder AI-Readable READMEs

**Feature**: `008-folder-readmes` | **Date**: 2026-04-15

This feature produces files, not database rows. "Entities" here describe the shape of those files and the scan state used to produce them. The canonical machine schema lives in [contracts/readme-schema.md](./contracts/readme-schema.md); this document captures the conceptual model and validation rules.

## Entities

### 1. CodeFolder

A directory under the repository root that holds source code and is eligible for a generated README.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `path` | string (repo-relative POSIX path) | yes | Unique identifier. Example: `src/workflows/parallel`. |
| `languages` | list<enum{python, bash, terraform, markdown}> | yes | Non-empty. Derived from file extensions present at scan time. |
| `code_files` | list<string> | yes | Filenames (not full paths) of every file in the folder matching the language filter. |
| `subfolders` | list<string> | yes | Immediate child folder names that are themselves `CodeFolder`s. May be empty. |
| `has_existing_readme` | bool | yes | True if `README.md` or `README.rst` is already present at the folder root. |
| `parent_path` | string \| null | yes | Repo-relative path of the nearest enclosing `CodeFolder`, or null for top-level folders. |

**Validation rules**

- `path` MUST NOT match any ignore pattern from [research.md §R-2](./research.md#r-2-which-folders-are-excluded-by-ignore-rules).
- `languages` MUST be non-empty — a folder with zero code files is not a `CodeFolder`.
- If `has_existing_readme == true`, the folder is **filtered out** of the generation set (FR-010) but remains in the enumeration for reporting.

**Lifecycle**

`discovered → eligible → authored → verified`

- `discovered`: found by the scan script.
- `eligible`: passed ignore filter and has `has_existing_readme == false`.
- `authored`: a `FolderReadme` has been produced for this folder.
- `verified`: the verifier confirms the README's schema and reference integrity.

### 2. FolderReadme

A `README.md` file generated for a `CodeFolder`. One-to-one with an `eligible` `CodeFolder`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `target_folder` | reference → `CodeFolder.path` | yes | The folder this README lives in. |
| `frontmatter` | `ReadmeFrontmatter` | yes | YAML block at the top of the file. Schema below. |
| `sections` | ordered list<enum> | yes | MUST contain the section headings in the exact order defined in `contracts/readme-schema.md`. |
| `references` | list<`CodeReference`> | yes | Every file/symbol/command/dependency named in the prose, with its resolution target. |

**Validation rules**

- `frontmatter.path` MUST equal `target_folder`.
- Required sections (Purpose, Contents, Usage, Dependencies & Environment, Related Folders) MUST all be present, in order. "Conventions & Gotchas" is optional.
- Every `CodeReference` MUST resolve (see `CodeReference` below) — a single unresolved reference fails the README.
- The `Related Folders` section MUST link at minimum to the parent folder's README (if the parent is itself a `CodeFolder`).

### 3. ReadmeFrontmatter

YAML block at the top of a `FolderReadme`. This is the contract other agents parse.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `path` | string | yes | Repo-relative POSIX path of the documented folder. |
| `purpose` | string (≤140 chars) | yes | One-line summary. |
| `languages` | list<string> | yes | Primary languages present, lower-case. |
| `entry_points` | list<`EntryPoint`> | yes | At least one, unless the folder is a pure test suite — then entry points are the test invocations. |
| `depends_on` | list<string> | yes | External libraries, tools, or GCP APIs required. Empty list allowed. |
| `related` | list<string> | yes | Repo-relative paths of directly related folders (parent, siblings, notable consumers). |
| `generated_by` | string | yes | Fixed value: `technical-writer:technical-writer`. Records the authoring tool. |
| `generated_at` | string (ISO-8601 date) | yes | Date of generation, e.g. `2026-04-15`. |

### 4. EntryPoint

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `kind` | enum{`import`, `cli`, `script`, `terraform_module`, `workflow`, `test`} | yes | How the code is consumed. |
| `name` | string | yes | For `import`: the Python dotted path. For `cli`/`script`: the command. For `terraform_module`: the module source path. For `workflow`: the workflow filename. For `test`: the pytest node id. |
| `example` | string | yes | A literal, runnable example (one line). |

### 5. CodeReference

Every concrete thing the README names in prose.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `kind` | enum{`file`, `symbol`, `command`, `dependency`, `folder`} | yes | Category of reference. |
| `value` | string | yes | The literal text appearing in the README (e.g. `parallel_agent.py`, `build_parallel_workflow`, `terraform apply`, `google-adk`, `src/workflows/core`). |
| `resolves_to` | string | yes | A path, symbol location, or package name that the verifier can confirm. |

**Resolution rules** (enforced by `verify_folder_readmes.sh`)

- `file` → path exists under `target_folder` (or an explicitly linked sibling folder).
- `symbol` → `grep` finds the symbol definition in the target folder.
- `command` → either (a) present in `pyproject.toml` / `[project.scripts]`, (b) a known tool listed in the constitution's Technology Constraints, or (c) defined in a script under `scripts/`.
- `dependency` → present in `pyproject.toml` / `uv.lock` (Python) or in a Terraform `required_providers` block (HCL).
- `folder` → the referenced path exists in the working tree.

## Relationships

```text
CodeFolder (1) ──── (0..1) FolderReadme
    │                      │
    │                      ├── ReadmeFrontmatter (1..1)
    │                      │       └── EntryPoint (1..n)
    │                      │
    │                      └── CodeReference (0..n)
    │
    └── parent → CodeFolder (0..1)
```

## State Transitions (generation pipeline)

```text
scan(repo)
   → { CodeFolder[] }
filter(has_existing_readme == false AND ignore rules)
   → { CodeFolder[] eligible }
for each eligible folder:
    ground(folder)                 # list files, grep symbols
    author via technical-writer    # produces FolderReadme
    write README.md
verify(all generated READMEs)
   → pass | list<violation>
```

A failure at `verify` does NOT delete the README — it reports which references/sections are broken so the authoring step can re-run for just those folders.
