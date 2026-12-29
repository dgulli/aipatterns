#!/usr/bin/env bash
#
# verify_folder_readmes.sh
#
# Validates per-folder README.md files against the schema in
# specs/008-folder-readmes/contracts/readme-schema.md.
#
# Usage:
#   verify_folder_readmes.sh            # validate every in-scope folder
#   verify_folder_readmes.sh <folder>   # validate one folder only
#
# Exit code is non-zero if any check fails.

set -euo pipefail

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"

TARGET_FOLDER="${1:-}"

FAILURES=0
CHECKED=0

fail() {
    echo "FAIL: $1"
    FAILURES=$((FAILURES + 1))
}

# ---------------------------------------------------------------------------
# Scan: enumerate in-scope folders (same rule set as quickstart.md §Step 1,
# plus the container-folder list carried over from research.md §R-3).
# ---------------------------------------------------------------------------

scan_folders() {
    local container_folders=(
        "./terraform"
        "./terraform/environments"
        "./terraform/modules"
        "./src/evaluation/test_cases"
        "./.github/workflows"
    )
    {
        find . \
            \( -path '*/.git/*' -o -path '*/.venv/*' -o -path '*/__pycache__/*' \
               -o -path '*/.pytest_cache/*' -o -path '*/.ruff_cache/*' -o -path '*/.desloppify/*' \
               -o -path '*/node_modules/*' -o -path './specs/*' -o -path './.specify/*' \
               -o -path './.claude/*' \
               -o -path './docs/technical-overview/*' \) -prune \
            -o -type f \( -name '*.py' -o -name '*.sh' -o -name '*.tf' -o -name '*.tfvars' \) -print \
          | sed 's|/[^/]*$||'
        printf '%s\n' "${container_folders[@]}"
    } | sort -u | sed 's|^\./||'
}

# ---------------------------------------------------------------------------
# YAML frontmatter helpers (simple top-level scalar extraction).
# ---------------------------------------------------------------------------

extract_frontmatter() {
    local file="$1"
    awk '
        BEGIN { in_fm = 0; count = 0 }
        /^---$/ { count++; if (count == 1) { in_fm = 1; next } else { exit } }
        in_fm { print }
    ' "$file"
}

get_fm_field() {
    local file="$1" key="$2"
    extract_frontmatter "$file" \
        | awk -v k="$key" '
            $0 ~ "^"k":" {
                sub("^"k": *", "")
                print
                exit
            }'
}

# ---------------------------------------------------------------------------
# V-1 .. V-10: per-README checks.
# ---------------------------------------------------------------------------

check_readme() {
    local folder="$1"
    local readme="$folder/README.md"

    # V-1: README exists
    if [ ! -f "$readme" ]; then
        fail "$folder: V-1: README.md missing"
        return
    fi
    CHECKED=$((CHECKED + 1))

    # V-2: frontmatter delimiters
    if ! head -1 "$readme" | grep -q '^---$'; then
        fail "$folder: V-2: file does not start with '---'"
        return
    fi
    if ! awk 'BEGIN{c=0} /^---$/{c++; if(c==2){found=1; exit}} END{exit !found}' "$readme"; then
        fail "$folder: V-2: frontmatter has no closing '---'"
        return
    fi

    # V-3: required frontmatter fields
    local required_fields=(path purpose languages entry_points depends_on related generated_by generated_at)
    local field
    for field in "${required_fields[@]}"; do
        if ! extract_frontmatter "$readme" | grep -q "^${field}:"; then
            fail "$folder: V-3: missing frontmatter field '$field'"
        fi
    done

    # V-4: frontmatter.path matches folder
    local fm_path
    fm_path=$(get_fm_field "$readme" path || true)
    if [ "$fm_path" != "$folder" ]; then
        fail "$folder: V-4: frontmatter.path='$fm_path' != '$folder'"
    fi

    # V-5: generated_by literal
    local gen_by
    gen_by=$(get_fm_field "$readme" generated_by || true)
    if [ "$gen_by" != "technical-writer:technical-writer" ]; then
        fail "$folder: V-5: generated_by='$gen_by' (expected 'technical-writer:technical-writer')"
    fi

    # V-6: section headings in order
    local expected=("## Purpose" "## Contents" "## Usage" "## Dependencies & Environment" "## Related Folders")
    local actual
    actual=$(grep '^## ' "$readme" || true)
    local i=0
    local target
    while IFS= read -r line; do
        [ -z "$line" ] && continue
        if [ "$i" -lt "${#expected[@]}" ]; then
            target="${expected[$i]}"
            if [ "$line" = "$target" ]; then
                i=$((i + 1))
            fi
        fi
    done <<< "$actual"
    if [ "$i" -lt "${#expected[@]}" ]; then
        fail "$folder: V-6: required section headings missing or out of order (matched $i/${#expected[@]})"
    fi

    # V-7: backtick-quoted filenames with known extensions must exist
    #       either in the target folder or under a path mentioned in the README.
    local body
    body=$(awk '
        BEGIN{c=0}
        /^---$/{c++; if(c<=2){next}}
        c>=2 {print}
    ' "$readme")
    local tokens
    # shellcheck disable=SC2016  # backticks are literal regex chars, not command substitution
    tokens=$(echo "$body" \
        | grep -oE '`[^` <>]+\.(py|sh|tf|tfvars|md|yaml|yml|toml)`' \
        | tr -d '`' | sort -u || true)
    local tok
    while IFS= read -r tok; do
        [ -z "$tok" ] && continue
        # Whitelist conventional "user fills in" Terraform filenames that are
        # legitimately mentioned by name even though they do not exist until
        # an operator creates them from the corresponding *.example file.
        case "$tok" in
            terraform.tfvars|backend.tf|terraform.tfvars.json|*.example)
                continue
                ;;
        esac
        # Pass if the path-qualified reference exists verbatim.
        if [ -f "$tok" ]; then
            continue
        fi
        # Pass if the basename exists anywhere in the repo (excluding ignored dirs).
        local base
        base=$(basename "$tok")
        if find . \
            \( -path '*/.git/*' -o -path '*/.venv/*' -o -path '*/__pycache__/*' \
               -o -path '*/.pytest_cache/*' -o -path '*/.ruff_cache/*' -o -path '*/.desloppify/*' \
               -o -path '*/node_modules/*' \) -prune \
            -o -type f -name "$base" -print 2>/dev/null \
          | grep -q .; then
            continue
        fi
        fail "$folder: V-7: referenced file '$tok' not found anywhere in repo"
    done <<< "$tokens"

    # V-8: Python import paths in entry_points (kind: import) resolve under repo
    local imports
    imports=$(extract_frontmatter "$readme" \
        | awk '
            /^  - kind: import$/ { want=1; next }
            want && /^    name:/ {
                sub(/^    name: */, "")
                print
                want=0
            }' || true)
    while IFS= read -r imp; do
        [ -z "$imp" ] && continue
        # Take the module prefix: drop trailing .<symbol> segments until it points at a file or package
        local module="$imp"
        local resolved=""
        while [ -n "$module" ]; do
            local path_slash
            path_slash="${module//./\/}"
            if [ -f "${path_slash}.py" ] || [ -f "${path_slash}/__init__.py" ]; then
                resolved="$module"
                break
            fi
            # Drop the last dotted segment and try again (handles .symbol suffix)
            if [[ "$module" == *.* ]]; then
                module="${module%.*}"
            else
                break
            fi
        done
        if [ -z "$resolved" ]; then
            fail "$folder: V-8: Python import '$imp' does not resolve to a module under the repo"
        fi
    done <<< "$imports"

    # V-9: frontmatter depends_on entries must exist in pyproject.toml / uv.lock
    #      or as Terraform required_providers source.
    local deps
    deps=$(extract_frontmatter "$readme" \
        | awk '
            /^depends_on:/ { in_deps=1; next }
            in_deps && /^[a-zA-Z_]+:/ { in_deps=0 }
            in_deps && /^  - / {
                sub(/^  - */, "")
                print
            }' || true)
    while IFS= read -r dep; do
        [ -z "$dep" ] && continue
        if grep -qE "\"${dep}[\">=<~!]" pyproject.toml 2>/dev/null; then
            continue
        fi
        if grep -q "name = \"${dep}\"" uv.lock 2>/dev/null; then
            continue
        fi
        if grep -rq "source *= *\"[^\"]*/${dep}\"" terraform/ 2>/dev/null; then
            continue
        fi
        if grep -rq "source *= *\"${dep}\"" terraform/ 2>/dev/null; then
            continue
        fi
        # GCP API service names (e.g. "artifactregistry.googleapis.com") are
        # valid depends_on values per the schema contract. Accept any dep that
        # matches the well-known *.googleapis.com format without requiring it
        # to appear literally in a .tf file — many modules document APIs they
        # USE even when the API is enabled elsewhere (env root or sibling).
        if [[ "$dep" =~ ^[a-z][a-z0-9-]*\.googleapis\.com$ ]]; then
            continue
        fi
        # Allow generic tool references (uv, pytest, terraform, shellcheck) that
        # live in pyproject [dependency-groups] or in the constitution.
        case "$dep" in
            uv|pytest|ruff|shellcheck|terraform|docker|gcloud|gh|git|bash|python|make)
                continue
                ;;
        esac
        # Accept GitHub Action refs in `owner/name` format (used in workflow
        # READMEs for `uses:` step references). These are legitimate deps but
        # are not tracked in pyproject.toml.
        if [[ "$dep" =~ ^[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+$ ]]; then
            continue
        fi
        fail "$folder: V-9: dependency '$dep' not found in pyproject.toml, uv.lock, or terraform/"
    done <<< "$deps"

    # V-10: Related Folders section must link to parent README when the parent
    #       is itself a documented folder (i.e. has its own README).
    local parent
    parent=$(dirname "$folder")
    if [ "$parent" != "." ] && [ -f "$parent/README.md" ]; then
        local related_block
        related_block=$(awk '
            /^## Related Folders$/ { flag=1; next }
            /^## / { flag=0 }
            flag { print }
        ' "$readme")
        if ! echo "$related_block" | grep -Eq '(\.\./|'"$(basename "$parent")"')'; then
            fail "$folder: V-10: Related Folders does not link to parent '$parent'"
        fi
    fi
}

# ---------------------------------------------------------------------------
# V-11: no pre-existing README was modified (diff against merge-base with main).
# ---------------------------------------------------------------------------

check_no_modifications() {
    if ! git rev-parse --verify main >/dev/null 2>&1; then
        return
    fi
    local mb
    mb=$(git merge-base HEAD main 2>/dev/null || echo "")
    [ -z "$mb" ] && return
    local modified
    modified=$(git diff --name-status "$mb"...HEAD -- '**/README.md' '**/README.rst' 2>/dev/null \
        | awk '$1 != "A" {print $2}' || true)
    if [ -n "$modified" ]; then
        while IFS= read -r f; do
            [ -z "$f" ] && continue
            fail "V-11: pre-existing README modified or renamed: $f"
        done <<< "$modified"
    fi
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

if [ -n "$TARGET_FOLDER" ]; then
    check_readme "${TARGET_FOLDER#./}"
else
    while IFS= read -r folder; do
        [ -z "$folder" ] && continue
        check_readme "$folder"
    done < <(scan_folders)
    check_no_modifications
fi

if [ "$FAILURES" -eq 0 ]; then
    echo "verified $CHECKED README(s): OK"
    exit 0
else
    echo "verified $CHECKED README(s) with $FAILURES violation(s)"
    exit 1
fi
