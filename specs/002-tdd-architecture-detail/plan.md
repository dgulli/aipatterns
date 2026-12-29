# Implementation Plan: TDD Architecture Detail Expansion

**Branch**: `002-tdd-architecture-detail` | **Date**: 2026-03-30 | **Spec**: [spec.md](spec.md)
**Input**: Expand all remaining TDD sections to match infrastructure detail level

## Summary

Expand `docs/tdd.md` sections 6-12 (CI/CD Guardrails, Workflow
Templates, AI Archetypes, Interaction Patterns, Security Controls,
Data Flow, Testing Strategy) to the same level of architectural
detail as sections 3-5 (Foundational Infrastructure, Pattern B,
Pattern C) which were already expanded.

Each section must explain what every component does at the file
level, how components connect, what design decisions were made
and why, and include mermaid diagrams.

## Technical Context

**Language/Version**: Markdown with Mermaid diagrams
**Target File**: `docs/tdd.md`
**Current State**: Lines 109-739 are detailed; lines 740-1173 are shallow
**Source Files to Read**: All `.py` files in `src/`, `scripts/`,
  `.github/`, and `tests/` to extract architecture details

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| VII. CI & Testing Strategy | ✅ PASS | TDD section must document the testing pyramid |
| IV. Meaningful TDD | ✅ PASS | Constitution requires TDD updated alongside code |
| V. Deployability First | ✅ PASS | TDD documents deploy paths |

## Sections to Expand

Each section needs: architecture explanation, mermaid diagram(s),
file-level detail, design decision rationale.

### Section 6: CI/CD Guardrails (line 740)

**Source files to read**:
- `.github/workflows/ci.yml` — pipeline structure, job dependencies
- `.github/workflows/deploy.yml` — deploy flow
- `.github/workflows/evaluate.yml` — evaluation flow
- `.github/actions/guardrails/pattern_verifier.py` — AST scanning logic
- `.github/actions/guardrails/model_armor_check.py` — sanitization check
- `src/evaluation/runner.py` — evaluation framework
- `src/evaluation/criteria.py` — criteria types
- `scripts/ci/*.sh` — local CI scripts

**What to document**: Each workflow's job graph with dependencies,
what each guardrail checks at the code level, how the evaluation
framework loads YAML and applies criteria, the relationship between
CI scripts and GitHub Actions steps.

### Section 7: Workflow Templates (line 832)

**Source files to read**:
- `src/workflows/sequential/agent.py`
- `src/workflows/loop/agent.py`
- `src/workflows/parallel/agent.py`
- `src/workflows/multi_agent/agent.py`
- `src/workflows/mcp/agent.py`
- `src/workflows/core/session.py`
- `src/workflows/core/tools.py`

**What to document**: Each template's agent graph (which sub-agents,
how they connect, what data flows between them), the ADK classes
used and why, output_key wiring for state passing, exit conditions
for loops, A2A server wrapping, MCP toolset connection.

### Section 8: AI Archetypes (line 909)

**Source files to read**:
- `src/archetypes/*/agent.py` (5 files)
- `src/archetypes/*/prompt.py` (5 files)
- `src/evaluation/test_cases/*.yaml` (5 files)

**What to document**: Each archetype's complete agent composition
graph showing sub-agents, tools, and workflow patterns. The prompt
strategy for each (what the LLM is instructed to do). How tools
connect to external services. How the evaluation test cases validate
behaviour.

### Section 9: Interaction Patterns (line 993)

**Source files to read**:
- `src/integrations/generic_ui/app.py`
- `src/integrations/headless/handler.py`
- `src/integrations/common.py`
- `src/integrations/*/Dockerfile`

**What to document**: FastAPI endpoint detail, session lifecycle,
async task flow, auth dependency chain, shared common.py lazy
loading pattern, Docker deployment configuration.

### Section 10: Security Controls (line 1077)

**Source files to read**: Cross-reference all security-relevant code
from other sections.

**What to document**: Defence-in-depth layers, how each control maps
to a threat, the complete auth chain from user to agent to external
service.

### Section 11: Data Flow (line 1115)

**What to document**: Expand the existing flow diagrams with more
detail — trace a query from user input through every component to
the final response, showing where Model Armor, auth, logging, and
tool calls happen.

### Section 12: Testing Strategy (line 1147)

**Source files to read**:
- `tests/contract/*.py`
- `tests/integration/*.py`
- `tests/evaluation/*.py`
- `tests/unit/*.py`

**What to document**: What each test file covers, how tests map to
production modules, the test pyramid with concrete examples, what
failures each layer catches.

## Project Structure

No new files created. Single file updated: `docs/tdd.md`.
