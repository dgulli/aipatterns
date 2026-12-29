# Feature Spec: Documentation audit — technical-overview vs codebase

**Branch**: `024-docs-audit-technical-overview` | **Issue**: #58

## Overview

Issue #56 (PR #57) revealed that `docs/technical-overview/06-interaction-patterns.md`
described `src/integrations/auth.py` as a "non-production placeholder" — language
that was accurate when first written but became stale after the real OIDC
implementation was introduced. The doc was never updated.

This branch performs a systematic audit of every chapter in
`docs/technical-overview/` against the current codebase. Every concrete claim
(function names, module paths, env vars, Terraform module counts, service names,
example commands) is verified. Where a chapter is stale, it is fixed in-place on
this branch.

No new features are introduced. This is a documentation correctness pass only.

## User Stories

### US1 — Developer reads technical overview and gets accurate information (P1) 🎯 MVP

**As a** developer onboarding to AIPatterns,
**I want** every chapter in `docs/technical-overview/` to reflect the current codebase,
**So that** I don't waste time acting on stale function names, env vars, or architecture descriptions.

**Acceptance criteria**:
- All concrete claims in every chapter (function names, module paths, env vars,
  Terraform module counts, service names, example commands) match the actual code.
- No chapter retains placeholder language, TODO markers, or references to removed
  components.
- All cross-chapter links resolve to valid anchor targets.

### US2 — Technical writer updates a chapter and has a verified baseline (P2)

**As a** technical writer maintaining these docs,
**I want** a verification script or grep-based checks per chapter,
**So that** I can confirm the docs are still accurate after a code change without
reading every file manually.

**Acceptance criteria**:
- The branch doc (`docs/024-docs-audit-technical-overview.md`) includes
  verification steps (grep patterns, file checks) that can be re-run after
  future changes to confirm accuracy.

## Success Criteria

- SC-001: `grep -r "placeholder\|TODO\|non-production" docs/technical-overview/` returns no results
- SC-002: All Terraform module names cited in `01-infrastructure.md` exist as
  directories under `terraform/modules/`
- SC-003: All function/class names cited across all chapters exist in `src/`
  (verified by grep)
- SC-004: All env vars documented across all chapters are referenced in `src/`
- SC-005: All internal cross-links between chapters resolve (no dead anchors)
- SC-006: Glossary contains definitions for Agent Gateway, Agent Registry,
  Model Armor, and Agent Observability

## Out of Scope

- No changes to `src/` code
- No new Terraform resources
- No new test infrastructure (verification is grep/file-based)
- Chapter 06 auth section — already fixed in PR #57
