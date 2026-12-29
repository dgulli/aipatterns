---
feature: 022-technical-overview-docs
title: "Update technical overview to explain new platform services (Agent Identity, Agent Registry, Agent Gateway, Agent Observability)"
branch: 022-technical-overview-docs
date: 2026-04-27
status: draft
---

# Feature Spec: Technical Overview Documentation Update

## Problem Statement

Four new platform services were shipped across branches 013–021:

| Service | Branch | What it is |
|---------|--------|------------|
| Agent Identity | 013 | Platform-managed SPIFFE identity replacing custom SA |
| Agent Registry | 020 | Centralized catalog with auto-ingestion and Binding resources |
| Agent Gateway | 019 | Network governance layer enforcing auth/authz/content policy |
| Agent Observability | 021 | OTel trace/metric/topology pipeline to Agent Observability UI |

The technical overview (`docs/technical-overview/`) was not updated when these features shipped. Specifically:

- `00-introduction.md`: Architecture diagram doesn't show Agent Gateway, Agent Registry, or
  the Observability pipeline. The "A few things to notice" section has 5 thin bullets with no
  explanation of what each service is, why it exists, or what gap it fills.
- `01-infrastructure.md`: Mentions new APIs and IAM roles in passing but doesn't explain the
  services conceptually.
- No chapter explains all four services together — what they are, what they do, and what they
  replaced or addressed.

## Goals

- G1. Update `00-introduction.md` architecture diagram to show Agent Gateway, Agent Registry,
  and the Observability pipeline alongside existing components.
- G2. Expand the "A few things to notice" section in `00-introduction.md` into a proper
  "Key platform services" section with one sub-heading per service explaining: what it is,
  what it does, and what gap it fills (or what it replaced).
- G3. Add a new chapter `docs/technical-overview/10-platform-services.md` that goes deeper —
  using the developer-knowledge tool to provide accurate GCP-sourced explanations of each
  service's purpose, architecture, and integration points.
- G4. Update `01-infrastructure.md` to cross-reference the new platform services chapter where
  relevant (observability module, IAM module sections).
- G5. Update `08-security.md` to add Agent Gateway as an explicit layer in the
  defence-in-depth diagram and discussion.

## Non-Goals

- N1. Adding new code, tests, or Terraform — this is documentation only.
- N2. Updating `tdd.md` — that is code-design-focused and is not the technical overview.

## User Stories

### US1 — Developer reads introduction and understands all platform services (Priority: P1)

A developer new to the project reads `00-introduction.md`. After reading it, they can answer:
"What is Agent Gateway and why do we have it?", "What is Agent Registry?", "What changed about
agent identity?", "How do we get observability?". The current introduction cannot answer any of
these questions.

**Acceptance criteria:**
- `00-introduction.md` architecture diagram includes Agent Gateway, Agent Registry, and the
  OTel/Telemetry pipeline as named nodes.
- The "Key platform services" section (replacing "A few things to notice") has a dedicated
  sub-heading for each of: Agent Identity, Agent Registry, Agent Gateway, Agent Observability.
- Each sub-heading answers: what it is (one sentence), what it does (2-3 sentences), and what
  gap it fills or what it replaced.

### US2 — Infrastructure engineer wants depth on each service (Priority: P2)

An infrastructure engineer wants to understand exactly how each platform service works. They
find `10-platform-services.md` from the introduction TOC. The chapter explains the service
architecture, integration points, and links to GCP documentation.

**Acceptance criteria:**
- `docs/technical-overview/10-platform-services.md` exists with sections for all four services.
- Each section uses developer-knowledge-sourced content for GCP-accurate descriptions.
- Each section links to the relevant branch docs file and spec.
- The chapter is listed in the cross-references in `00-introduction.md`.

### US3 — Security reviewer updates the threat model (Priority: P3)

A security reviewer reads `08-security.md` to understand the defence-in-depth model. Agent
Gateway is now a fifth layer (or a sub-layer of Layer 1) that enforces policy at the network
layer. The current diagram doesn't show it.

**Acceptance criteria:**
- `08-security.md` defence-in-depth diagram shows Agent Gateway as an explicit component.
- The Agent Gateway enforcement model section (already partially written) is integrated into
  the main defence-in-depth narrative rather than being an aside.

## Success Criteria

- SC-001: `00-introduction.md` architecture diagram renders correctly in GitHub Markdown preview
  and includes Agent Gateway, Agent Registry, and the Telemetry/Observability pipeline.
- SC-002: Reading the introduction's "Key platform services" section answers "what, why, gap"
  for all four services without needing to read individual branch docs.
- SC-003: `10-platform-services.md` exists and covers all four services with GCP-sourced
  explanations and links.
- SC-004: All Mermaid diagrams use the correct syntax (`flowchart TD`, `sequenceDiagram`,
  `graph LR`) and render without errors.
- SC-005: `README.md` in `docs/technical-overview/` lists `10-platform-services.md`.
