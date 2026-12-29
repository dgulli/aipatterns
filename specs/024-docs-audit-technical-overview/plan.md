# Implementation Plan: Documentation audit — technical-overview vs codebase

**Branch**: `024-docs-audit-technical-overview` | **Date**: 2026-04-27 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/024-docs-audit-technical-overview/spec.md`

## Summary

Systematic audit of all 11 chapters of `docs/technical-overview/` against the
current codebase (research.md Phase 0 complete). 12 findings identified across 5
chapters and the glossary. No source code changes — documentation edits only.

## Technical Context

**Language/Version**: Markdown (CommonMark + Mermaid diagrams)
**Primary Dependencies**: `technical-writer:technical-writer` skill; standard POSIX grep for verification
**Storage**: N/A
**Testing**: grep-based verification checks per finding (no pytest)
**Target Platform**: GitHub Markdown rendering
**Project Type**: Documentation correctness pass
**Performance Goals**: N/A
**Constraints**: No changes to `src/`, `terraform/`, or test files — docs only
**Scale/Scope**: 6 files changed (ch02, ch05, ch07, ch09, glossary, branch doc)

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ Pass | No infrastructure changes |
| II. Terraform | ✅ Pass | No Terraform changes |
| III. Simplicity | ✅ Pass | Minimal scope — only what research identified |
| IV. TDD | ✅ Pass | N/A — no Python code added |
| V. Deployability | ✅ Pass | No deploy changes |
| VI. Python/Bash | ✅ Pass | N/A |
| VII. CI & Testing | ✅ Pass | No workflow changes |
| Branch docs | ✅ Required | `docs/024-docs-audit-technical-overview.md` must be created |
| Tech overview updates | ✅ This IS the tech overview pass | |
| Diagrams | ✅ Required | Mermaid for any new/updated diagrams |

## Project Structure

### Documentation (this feature)

```text
specs/024-docs-audit-technical-overview/
├── plan.md              # This file
├── spec.md              # Feature spec
├── research.md          # Phase 0 output (12 findings, F01–F12)
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Files changed

```text
docs/technical-overview/02-pattern-b-agent-engine.md  # F03: error handling description
docs/technical-overview/05-archetypes.md               # F01, F02, F11: tool names + session services
docs/technical-overview/07-cicd-guardrails.md          # F04, F06: deploy job count + Model Armor scope
docs/technical-overview/09-testing.md                  # F05, F07, F10, F12: test file names + coverage
docs/technical-overview/appendix-glossary.md           # F09: 6 missing terms
docs/technical-overview/01-infrastructure.md           # F08: security-audit-logs sink
docs/024-docs-audit-technical-overview.md              # Branch doc (constitution requirement)
```

### Files NOT changed

```text
src/                     # No source code changes
terraform/               # No Terraform changes
tests/                   # No test changes
docs/technical-overview/00-introduction.md   # Verified clean
docs/technical-overview/03-pattern-c-mcp.md # Verified clean
docs/technical-overview/04-workflow-templates.md # Verified clean
docs/technical-overview/06-interaction-patterns.md # Fixed in PR #57
docs/technical-overview/08-security.md      # No blocking issues
docs/technical-overview/README.md           # Verified clean
```

## Phase 0: Research — COMPLETE

See `research.md`. All 12 findings resolved:
- F01–F02: Wrong tool names in ch05 archetypes
- F03: Wrong error handling description in ch02
- F04: Wrong job count in ch07 deploy pipeline
- F05: Wrong test file name in ch09
- F06: Model Armor CI scope misleading in ch07
- F07: 3 missing contract tests in ch09
- F08: Third log sink missing from ch01
- F09: 6 missing glossary terms
- F10–F12: Minor additions to ch09

## Phase 1: Design

No data model, no contracts. This is a pure documentation pass.

### Fix ordering

Fixes are grouped by file for efficiency (one edit per file):

1. **ch05** (F01, F02, F11) — two wrong tool names + optional session services note
2. **ch02** (F03) — error handling code snippet
3. **ch07** (F04, F06) — deploy job count + Model Armor scope clarification
4. **ch09** (F05, F07, F10, F12) — test file name + three missing contract tests + auth test + integration tests
5. **ch01** (F08) — security-audit-logs sink
6. **Glossary** (F09) — 6 new terms
7. **Branch doc** — `docs/024-docs-audit-technical-overview.md`

### Verification strategy

After each file edit, run targeted grep checks to confirm the stale text is gone
and the correct text is present. Final verification sweeps:

```bash
# No placeholder/TODO language
grep -r "placeholder\|TODO\|non-production" docs/technical-overview/

# Tool names correct in ch05
grep "mcp_fetch_document\|mcp_list_files\|mcp_query_data" docs/technical-overview/05-archetypes.md

# Deploy job count updated in ch07
grep -c "deploy-infra\|deploy-agent\|register-agent\|register-mcp-server\|create-binding\|deploy-gateway" docs/technical-overview/07-cicd-guardrails.md

# Test file name correct in ch09
grep "test_deploy\.py\|test_integrations_auth" docs/technical-overview/09-testing.md

# Glossary terms present
grep "IAP\|SPIFFE\|VPC-SC\|Vertex AI Search\|Cloud Trace\|Google Search" docs/technical-overview/appendix-glossary.md
```
