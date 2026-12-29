# Implementation plan: integration layer refactor

**Branch**: `005-integration-layer-refactor` | **Date**: 2026-04-08 | **Spec**: [spec.md](spec.md)
**Input**: GitHub issues #17, #18, #19, #20, #21, #22

## Summary

Refactor the integration layer to fix all 6 desloppify dimensions
below 70%. Stories are sequentially dependent — each builds on
the previous to avoid rework.

## Technical context

**Language**: Python >= 3.11
**Dependencies**: FastAPI, Pydantic, google-auth, httpx
**Testing**: pytest with FastAPI TestClient, unittest.mock
**Model**: gemini-3-flash-preview

## Constitution check

| Principle | Status |
|-----------|--------|
| III. Simplicity | ✅ Shared models reduce duplication |
| IV. TDD | ✅ Tests last (refactor, not new feature) |
| VII. CI | ✅ All tests must pass, CI green |

## Execution order

```
US1: Shared models (#19) — shapes first
  ↓
US2: Design (#21) — restructure functions
  ↓
US3: Types (#22) — annotate stable shapes
  ↓
US4: Errors (#20) — standardize on stable code
  ↓
US5: Auth (#18) — real verification on stable surface
  ↓
US6: Tests (#17) — behavioral tests against final API
```

## Files changed

| File | Action | Stories |
|------|--------|---------|
| `src/integrations/models.py` | **Create** | US1 |
| `src/integrations/generic_ui/app.py` | Rewrite | US1-US5 |
| `src/integrations/headless/handler.py` | Rewrite | US1-US5 |
| `src/integrations/auth.py` | Update | US3, US5 |
| `src/integrations/common.py` | Update | US2, US3 |
| `src/workflows/core/session.py` | Update | US2 |
| `src/agent_registration/deregister.py` | Update | US2 |
| `scripts/deregister_agent.py` | **Create** | US2 |
| `tests/integration/test_generic_ui.py` | Rewrite | US6 |
| `tests/integration/test_headless.py` | Rewrite | US6 |
| `tests/unit/test_auth.py` | Update | US6 |
