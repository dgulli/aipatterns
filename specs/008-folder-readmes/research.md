# Phase 0 Research: Per-Folder AI-Readable READMEs

**Feature**: `008-folder-readmes` | **Date**: 2026-04-15

## R-1: What counts as a "code folder" in this repo?

**Decision**: A folder is in scope if it contains at least one file matching `*.py`, `*.sh`, `*.tf`, or `*.tfvars` **or** if it contains a canonical design document (e.g. `tdd.md`) that is the primary artifact for that folder. Folders containing only `.md`, `.png`, `.json`, `.lock`, `.yaml`/`.yml` configuration, or lock/cache files are NOT in scope on their own.

**Rationale**: Matches the active technologies declared in `CLAUDE.md` (Python, Bash, HCL/Terraform, Markdown-with-Mermaid design docs). Config-only folders would produce low-value READMEs that just restate the config file's contents.

**Alternatives considered**:
- *"Any folder with any file"* — produces a README for `.github/` as a whole, empty folders, etc. Rejected: too noisy, fails SC-004 (accuracy) by diluting meaning.
- *"Only `.py` files"* — under-covers Terraform and Bash, the two other mandatory languages per Principle VI. Rejected.

## R-2: Which folders are excluded by ignore rules?

**Decision**: The scan excludes any folder whose path contains any of these segments (anchored as whole path components):

```
.git .venv __pycache__ .pytest_cache .ruff_cache .desloppify node_modules
.specify .claude specs Documentation
```

Plus the repo-root `docs/technical-overview/` because it already has a README.

**Rationale**:
- `.git`, `.venv`, `__pycache__`, `.pytest_cache`, `.ruff_cache`, `node_modules`: generated / vendored.
- `.desloppify`: tool state.
- `.specify`, `specs/`: Spec-Kit workflow output and tooling; owned by the harness, not by this repo's source.
- `.claude`: editor / agent tooling; not project code.
- `Documentation/`: legacy, essentially empty.
- Root `docs/` is not excluded wholesale — individual subfolders under `docs/` may still be in scope, but `docs/technical-overview/` already has a README and is therefore filtered out by FR-010 (no-overwrite).

**Alternatives considered**:
- *Excluding all of `docs/`* — rejected because future `docs/<topic>/` folders with scripts/examples should get READMEs.
- *Excluding `.github/` wholesale* — rejected because `.github/actions/guardrails/` contains Python code (`pattern_verifier.py`) that is real source and benefits from a README.

## R-3: Enumeration — what is the target set?

**Decision**: The following folders are in scope for README generation (based on the Phase 0 scan of the working tree):

**`src/` Python source**
- `src/` (top-level package root; added by verifier T053 discovery)
- `src/agent_registration/`
- `src/archetypes/` (+ `conversational/`, `drafting/`, `foundational/`, `research/`, `verification/`)
- `src/connectors/` (+ `sharepoint/`)
- `src/evaluation/` (+ `test_cases/`)
- `src/integrations/` (+ `generic_ui/`, `headless/`)
- `src/rag/`
- `src/workflows/` (+ `core/`, `loop/`, `mcp/`, `multi_agent/`, `parallel/`, `sequential/`)

**`terraform/` IaC**
- `terraform/`
- `terraform/environments/` (+ `dev/`, `staging/`)
- `terraform/modules/` (+ `artifact-registry/`, `cloud-dns/`, `iam/`, `kms/`, `model-armor/`, `networking/`, `observability/`, `pattern-b-agent-engine/`, `pattern-c-external/`, `vpc-sc/`)

**`scripts/`** (Bash automation)
- `scripts/`
- `scripts/ci/`

**`tests/`**
- `tests/`
- `tests/contract/`
- `tests/integration/`
- `tests/evaluation/`
- `tests/unit/`

**`.github/`** (code-bearing pieces only)
- `.github/actions/guardrails/`
- `.github/workflows/`

The authoritative, machine-enumerated list is produced at task-generation time by the scan script in [quickstart.md](./quickstart.md). If the scan finds additional folders not listed here (e.g. a new module added after this plan), those additional folders are in scope and MUST also receive READMEs in the same task batch.

**Rationale**: Covers every active technology area in the repo while respecting the no-overwrite rule (the repo root already has a `README.md` and `docs/technical-overview/README.md`, both of which are filtered out by FR-010).

**Alternatives considered**:
- Hand-writing the list without a scan — rejected; violates SC-001 (verifiability) and SC-006 (reproducible scan under 30 s).

## R-4: What shared structure should every generated README follow?

**Decision**: A fixed section order behind a YAML frontmatter metadata block. Full schema lives in [contracts/readme-schema.md](./contracts/readme-schema.md). Top-level sections (in order):

1. **YAML frontmatter** (machine block).
2. **Purpose** — one paragraph, what and why.
3. **Contents** — table of notable files/subfolders with one-line descriptions.
4. **Usage** — how to invoke, import, or apply; real commands/symbols only.
5. **Dependencies & Environment** — external libs, tools, env vars, GCP APIs, IAM.
6. **Related Folders** — links to parent and sibling/child folders by repo-relative path.
7. **Conventions & Gotchas** — non-obvious rules (optional; omit if nothing to say).

**Rationale**: Matches what an AI agent actually needs in a cold-start: a parseable metadata block first, then a short prose explanation, then executable "how do I use it" content, then pointers to neighbours. The order mirrors the hierarchy of questions an agent asks. YAML frontmatter is standard-enough to parse with `awk`/`grep` — no new dependency required.

**Alternatives considered**:
- *JSON sidecar file* (`README.md` + `readme.json`) — rejected as redundant: frontmatter is parseable *and* human-readable.
- *Free-form Markdown* — rejected; violates FR-005 and SC-003 (structural check).
- *RST / Sphinx* — rejected; repo is Markdown-native and no doc site is planned.

## R-5: How are READMEs authored — hand-written, templated, or via skill?

**Decision**: Authoring MUST go through the `technical-writer:technical-writer` skill, invoked once per in-scope folder, operating on the shared template from `contracts/readme-schema.md`. A fixed closed list of five "framing" folders (`src/archetypes/`, `src/workflows/`, `terraform/`, `terraform/modules/`, `tests/`) MUST additionally invoke `technical-writer:technical-overview` first to inject repo-level context; no other folder uses it. This closes the determinism gap: the tool sequence is a function of the folder path, not executor judgement.

**Rationale**: The skill is purpose-built for the audience requirement (technical readers + AI agents), enforces consistent voice and scannable structure, and the user explicitly required it. Using a single skill per README also keeps the authoring step reproducible: a reviewer can re-run the skill against any folder and compare results.

**Alternatives considered**:
- *Pure templating* (fill blanks in a Jinja template) — rejected: produces hollow READMEs that parrot folder contents without explaining *why*, failing SC-004/SC-005.
- *One big pass over the whole repo* — rejected: loses folder-specific accuracy, invites hallucinated cross-folder references, blows the skill's context budget.
- *Auto-generated from docstrings* — rejected: Terraform and Bash folders have no docstrings; Python docstrings alone don't produce folder-level framing.

## R-6: Enforcement in CI — now or later?

**Decision**: **Later.** This feature ships the verifier (`scripts/ci/verify_folder_readmes.sh`) but does NOT wire it into `ci.yml`. Adding a CI gate is a separate follow-up feature.

**Rationale**: Principle VII requires that any workflow change be verified green in real CI before merge. Adding a gate in the same PR that introduces ~40 new READMEs would conflate two failure modes (missing README vs. bad verifier) and lengthen the review loop. The verifier is still runnable locally and satisfies SC-001/SC-003 today.

**Alternatives considered**:
- *Gate on the same PR* — rejected for the reason above, and because the spec explicitly lists CI enforcement as a potential follow-up.

## R-7: How is accuracy enforced during authoring?

**Decision**: The per-folder authoring task MUST, before handing work to `technical-writer:technical-writer`, do a grounded read of the target folder (list files, grep for public symbols/commands/module outputs) and feed those concrete names into the skill's input. The skill's output MUST then be checked by the verifier's "referenced files exist" pass (see `contracts/readme-schema.md` §Verification Rules). Any broken reference fails the task for that folder.

**Rationale**: Directly addresses SC-004 (zero hallucinated references). The verifier provides a mechanical safety net; the grounded input reduces the rate of broken references in the first place.

**Alternatives considered**:
- *Trust the skill's output without a verifier* — rejected; fails SC-004.
- *Ship READMEs without grounded input and verify after* — rejected; wastes skill budget on re-drafts.

## Open Questions

None. All NEEDS CLARIFICATION items from the spec were already resolved during `/speckit.specify`.
