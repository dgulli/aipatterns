# Quickstart: Per-Folder AI-Readable READMEs

**Feature**: `008-folder-readmes` | **Branch**: `008-folder-readmes`

This quickstart explains how to execute (and later verify) README generation for feature `008-folder-readmes`. It is the operator's guide for `/speckit.tasks` and `/speckit.implement`.

## Prerequisites

- Working tree is clean on branch `008-folder-readmes`.
- `technical-writer` plugin is installed and its skills are available:
  - `technical-writer:technical-writer` — **required** for authoring.
  - `technical-writer:technical-overview` — optional, for repo-level framing.
- Standard POSIX tools (`find`, `awk`, `grep`), plus `shellcheck` for validating the verifier script.
- You are familiar with [contracts/readme-schema.md](./contracts/readme-schema.md).

## Step 1 — Enumerate in-scope folders (scan)

Run the scan directly from the repo root. This is a disposable one-liner — it does not need to become a committed script.

```bash
find . \
  \( -path '*/.git/*' -o -path '*/.venv/*' -o -path '*/__pycache__/*' \
     -o -path '*/.pytest_cache/*' -o -path '*/.ruff_cache/*' -o -path '*/.desloppify/*' \
     -o -path '*/node_modules/*' -o -path './specs/*' -o -path './.specify/*' \
     -o -path './.claude/*' -o -path './Documentation/*' \
     -o -path './docs/technical-overview/*' \) -prune \
  -o -type f \( -name '*.py' -o -name '*.sh' -o -name '*.tf' -o -name '*.tfvars' \) -print \
  | sed 's|/[^/]*$||' | sort -u
```

Expected behaviour: prints every folder that contains at least one `.py`, `.sh`, `.tf`, or `.tfvars` file, excluding ignored paths. Cross-check against [research.md §R-3](./research.md#r-3-enumeration--what-is-the-target-set). Completes in well under 30 s (SC-006).

For each folder in the list, check whether it already has a README:

```bash
while read -r dir; do
  if [ ! -f "$dir/README.md" ] && [ ! -f "$dir/README.rst" ]; then
    echo "MISSING: $dir"
  fi
done < <(<scan-output>)
```

The `MISSING:` lines are the generation target set.

## Step 2 — Author each README via `technical-writer:technical-writer`

For every folder in the target set, perform a **grounded author pass**:

1. **Ground the context**. Before invoking the skill, collect the folder's real content so the skill has ground truth:
   - List files in the folder (`ls`).
   - `grep` for top-level `def`/`class`/`module` / Terraform `resource`/`module` / Bash function definitions.
   - Pull import lines / `required_providers` blocks to derive real dependencies.
2. **Invoke the skill** with a prompt that includes:
   - The target folder path.
   - The grounded file list + symbols + dependencies from step 1.
   - The schema contract from [contracts/readme-schema.md](./contracts/readme-schema.md) (section order, frontmatter fields, rules).
   - The instruction: "Produce `README.md` for this folder only. Reference only the symbols and files I listed. Conform exactly to the schema."
3. **For folders needing repo-level framing** (`src/archetypes/`, `terraform/modules/`, `src/workflows/`, `tests/`): first invoke `technical-writer:technical-overview` to pull authoritative architecture context from `docs/technical-overview/`, then feed that summary into the `technical-writer:technical-writer` prompt from step 2.
4. **Write the file** to `<folder>/README.md`. Never overwrite an existing README — if one has appeared since the scan, skip the folder.

This is the only authoring path permitted by the plan. READMEs drafted by other means do not satisfy FR-004/FR-005 and will fail verification.

## Step 3 — Add the verifier script

Create `scripts/ci/verify_folder_readmes.sh` (new file). Requirements:

- Bash, `set -euo pipefail`, passes `shellcheck`.
- Re-runs the Step 1 scan and the missing-README check.
- For every README that should exist per the scan, applies all checks V-1 through V-11 from [contracts/readme-schema.md §5](./contracts/readme-schema.md#5-verification-rules-enforced-by-scriptsciverify_folder_readmessh).
- Exits non-zero on any failure; prints `<folder>: <check-id>: <detail>` per violation.
- Does NOT modify any files.

The script lives under `scripts/ci/` so that a future task can wire it into `ci.yml` (see research.md §R-6). That wiring is explicitly **out of scope** for this feature.

## Step 4 — Verify locally

```bash
bash scripts/ci/verify_folder_readmes.sh
```

Expected output on success: a one-line summary `verified N README(s) across M folder(s): OK` and exit code `0`.

If any folder fails, re-run Step 2 for just that folder (grounded pass + skill) and re-verify. Repeat until clean.

## Step 5 — Commit and open PR

```bash
git add <every-new-README> scripts/ci/verify_folder_readmes.sh
git status                      # sanity-check: only NEW files, no modifications
git commit -m "docs: per-folder AI-readable READMEs (008)"
git push -u origin 008-folder-readmes
gh pr create --title "docs: per-folder AI-readable READMEs"
```

PR description MUST:

- Link to `specs/008-folder-readmes/spec.md` and `plan.md`.
- Include the verifier's success output.
- Explicitly confirm `git diff` shows no modifications to pre-existing READMEs (SC-002).

## Smoke test (one-folder dry run)

Before running generation across the whole target set, do a one-folder dry run to catch schema/template issues early:

1. Pick `src/workflows/parallel/` (small, self-contained, Python-only).
2. Execute Steps 1 → 4 for just that folder.
3. Read the generated README manually; confirm it matches the expectations in [contracts/readme-schema.md](./contracts/readme-schema.md).
4. Run the verifier against just that folder.

If the dry run passes, proceed with the full target set. If it fails, fix the prompt/template/verifier in-place — do not mass-generate until the dry-run README is clean.

## What success looks like

- Every folder listed in [research.md §R-3](./research.md#r-3-enumeration--what-is-the-target-set) has a `README.md` on this branch.
- The verifier reports zero violations.
- `git diff main...008-folder-readmes -- '**/README*'` shows only new files (SC-002).
- A fresh agent handed only a single generated README + its folder can answer "what is this for?" and "how do I use one piece of it?" for 9 of 10 sampled folders (SC-005).
