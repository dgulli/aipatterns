# Feature Specification: Per-Folder AI-Readable READMEs

**Feature Branch**: `008-folder-readmes`
**Created**: 2026-04-15
**Status**: Draft
**Input**: User description: "Review the entire repo and, for each subfolder containing code with no README, create a README specific to the code in that folder (and its subfolders). Audience: technical readers AND AI agents consuming READMEs — machine-readable / AI-useful structure. Apply technical-writing best practices so another AI agent can read a README and understand how to use the code."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - AI Agent Onboards to a Subfolder (Priority: P1)

An AI coding agent (or a new human engineer) is dispatched into a subfolder of the repository it has never seen before. It opens the folder's `README.md` and, from that single file, can determine: what the code in the folder does, how it fits into the parent project, how to invoke or import it, what its inputs/outputs and side effects are, and where to look next.

**Why this priority**: This is the core value of the feature — turning every code-bearing folder into a self-describing unit so automated agents can work effectively in narrow contexts without re-reading the whole repo.

**Independent Test**: Pick any folder that received a new README, drop a fresh agent into it with no other context, and ask it to (a) summarize the folder's purpose and (b) use one piece of code inside it. Both should succeed using only the README plus the folder's own files.

**Acceptance Scenarios**:

1. **Given** a subfolder containing code but no README prior to this feature, **When** the feature is complete, **Then** that folder contains a `README.md` whose content is specific to the code in that folder (not generic boilerplate).
2. **Given** a folder's new README, **When** an AI agent reads it in isolation, **Then** the agent can identify the folder's purpose, primary entry points, how to invoke/import the code, and the folder's place in the overall repo.
3. **Given** a folder that already had a README before this feature, **When** the feature is complete, **Then** that existing README is left untouched (no overwrites).

---

### User Story 2 - Consistent Machine-Parseable Structure Across Folders (Priority: P2)

A downstream tool or agent walks the repo and parses every folder README expecting a consistent section layout and metadata block. It can reliably extract the same fields (purpose, entry points, dependencies, usage, related folders) from every generated README.

**Why this priority**: Consistency is what makes the READMEs *machine-readable*. Without a shared schema, agents must re-learn each file's shape. This is secondary to P1 because a well-written but ad-hoc README still delivers most of the value.

**Independent Test**: Run a simple parser over every generated README and confirm each one contains the same top-level sections in the same order and a parseable frontmatter/metadata block.

**Acceptance Scenarios**:

1. **Given** any two generated READMEs from different folders, **When** compared, **Then** they share the same section headings in the same order.
2. **Given** a generated README, **When** a parser extracts its metadata block, **Then** fields such as folder path, purpose, language(s), and entry points are present and non-empty.

---

### User Story 3 - Accurate Reflection of Current Code (Priority: P3)

Each generated README accurately describes what the code in its folder actually does *today*, including real file names, real functions/classes/commands, and real dependencies — not invented or hallucinated ones.

**Why this priority**: Accuracy is a hard requirement but is achieved via the process of generation rather than a user-visible flow; P3 reflects that it gates quality rather than defining a new journey.

**Independent Test**: Spot-check a sample of generated READMEs against the folder contents and verify every named file, symbol, and command exists in the folder.

**Acceptance Scenarios**:

1. **Given** a generated README, **When** every file, symbol, and command it references is checked against the folder, **Then** all references resolve to real artifacts.
2. **Given** a folder whose code imports external libraries, **When** the README lists dependencies, **Then** the listed dependencies match what the code actually imports.

---

### Edge Cases

- **Folder contains only tests**: README frames the folder as a test suite, describes what it tests, and how to run it.
- **Folder is generated/vendored code** (e.g. `.venv`, `__pycache__`, `.git`, `node_modules`): skipped entirely.
- **Folder contains only configuration or data** (no executable code): out of scope — skip unless the folder is clearly a code module.
- **Folder is empty or contains only a single trivial file**: skip; a README would add noise.
- **Folder already has `README.md` or `README.rst`**: skip the folder entirely (no overwrite, no duplicate).
- **Nested folders both need READMEs**: each gets its own README scoped to its own contents; a parent README may cross-reference children but does not substitute for them.
- **Folder is Spec-Kit generated output** (e.g. `specs/NNN-*/`): skip — owned by the workflow, not source code.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The repository MUST be scanned to identify every subfolder that (a) contains one or more code files and (b) does not already contain a README file at the top level of that folder.
- **FR-002**: Folders matching standard ignore patterns (version-control metadata, virtual environments, dependency caches, build artifacts, IDE metadata, and generated spec/plan output folders) MUST be excluded from the scan.
- **FR-003**: For every in-scope folder identified, a new `README.md` MUST be created in that folder.
- **FR-004**: Each generated README MUST be specific to the code actually present in its folder — naming real files, real entry points (functions, classes, commands, endpoints), and real dependencies used by that folder.
- **FR-005**: Each generated README MUST follow a single shared section structure so every README in the repo has the same top-level layout and can be parsed mechanically.
- **FR-006**: Each generated README MUST include a machine-parseable metadata block (YAML frontmatter) containing at minimum: folder path relative to repo root, one-line purpose, primary language(s), and a list of entry points.
- **FR-007**: Each generated README MUST state the folder's relationship to its parent folder and to the overall repository, and link to any directly related sibling or child folders.
- **FR-008**: Each generated README MUST describe how to invoke or consume the code (import path, CLI command, script entry, or equivalent) using examples that reference real symbols or files in the folder.
- **FR-009**: Each generated README MUST list the folder's external dependencies and any environment or configuration it requires to run.
- **FR-010**: Generation MUST NOT overwrite, delete, or modify any README that already exists in a folder.
- **FR-011**: Generation MUST NOT modify any code files — only new README files are added.
- **FR-012**: All generated READMEs MUST land on the `008-folder-readmes` feature branch so the change is reviewable as a single unit.
- **FR-013**: The set of generated READMEs MUST be verifiable: after generation, it MUST be possible to list every folder that received a new README and confirm each one against its folder contents.

### Key Entities *(include if feature involves data)*

- **Code Folder**: A directory under the repository root that contains at least one source-code file and is not excluded by ignore rules. Attributes: path relative to repo root, languages present, list of code files, presence/absence of an existing README.
- **Folder README**: A `README.md` file generated for a Code Folder. Attributes: the folder it documents, a metadata block (path, purpose, languages, entry points), and the shared set of prose sections (purpose, structure, usage, dependencies, related folders).
- **Ignore Rule**: A pattern that excludes a folder from scanning (e.g., `.git`, `.venv`, `node_modules`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `specs/`, tool caches, IDE metadata).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After the feature lands, 100% of in-scope code folders in the repo contain a README (zero folders missing a README when the same scan is re-run).
- **SC-002**: Zero pre-existing READMEs are modified or deleted by this feature.
- **SC-003**: Every generated README passes a structural check that verifies it contains the shared section headings and a non-empty metadata block.
- **SC-004**: In a spot-check of at least 5 generated READMEs, every file, symbol, command, and dependency named in the README is confirmed to exist in the corresponding folder (target: 100% resolution, zero hallucinated references).
- **SC-005**: A fresh AI agent given only a single generated README and the folder it describes can correctly answer "what is this folder for?" and "how do I use one piece of code in it?" for at least 9 out of 10 sampled folders.
- **SC-006**: Scanning the repository to enumerate in-scope folders and missing READMEs completes in under 30 seconds on a developer workstation.

## Assumptions

- The repository is the source of truth; READMEs describe code as it currently exists on the `008-folder-readmes` branch at generation time. They are not expected to stay perfectly in sync with future refactors without a follow-up pass.
- "Code" means source files in the languages already active in this repo (Python, Bash, HCL/Terraform, and Markdown-with-Mermaid design docs that act as the canonical artifact for a folder). Pure-data, pure-config, and pure-asset folders are out of scope.
- Standard ignore patterns cover virtual environments (`.venv`), VCS metadata (`.git`), Python caches (`__pycache__`, `.pytest_cache`, `.ruff_cache`), tool caches (`.desloppify`), IDE metadata (`.claude`), and Spec-Kit generated folders under `specs/`. `.github/` is in scope only if it contains executable workflow code worth documenting.
- The root `README.md` already exists and is not in scope for regeneration.
- A shared README template (section order + metadata schema) will be defined during planning so every generated README has the same shape; the template itself is a planning artifact, not a user-visible deliverable.
- Human reviewers will read and approve the generated READMEs on the feature branch before merge; this spec does not require an automated grader beyond the structural check in SC-003.
- No CI enforcement (e.g., "fail build if a new code folder has no README") is included in this feature; that is a potential follow-up.
