# Feature Spec: Vertex AI Networking Technical Briefing

**Branch**: `009-vertex-ai-networking-briefing` | **Date**: 2026-04-17

## Overview

Create a technical briefing document for a technical review meeting covering reusable architecture patterns for Vertex AI networking. The briefing covers two connectivity vectors:

1. **Outbound**: Project VPC → Model Armor → Gemini API (how traffic egresses to Gemini through Model Armor guardrails)
2. **Inbound**: External clients → Agent Engine (how traffic ingresses to deployed agents, including VPC-SC perimeter configuration and Private Service Connect)

## User Stories

- **US-1** (P1): As a solutions architect, I need a briefing document that explains the outbound connectivity path from a customer VPC through Model Armor to Gemini, so I can present reusable patterns in the technical review.
- **US-2** (P1): As a solutions architect, I need a briefing document that explains the inbound connectivity path to Agent Engine via VPC-SC and PSC, so I can present reusable patterns in the technical review.
- **US-3** (P2): As a solutions architect, I need architecture diagrams (Mermaid) showing data flow for both vectors, so the audience can visualize the network topology.

## Functional Requirements

- FR-1: Document the outbound path: VPC → Model Armor (sanitize) → Gemini API, including required APIs, IAM, and network configuration.
- FR-2: Document the inbound path: External client → PSC endpoint → VPC-SC perimeter → Agent Engine, including perimeter configuration.
- FR-3: Include Mermaid architecture diagrams for both connectivity vectors.
- FR-4: Reference existing Terraform modules in this repo that implement these patterns.
- FR-5: Cover VPC-SC service perimeter configuration for Vertex AI and Agent Engine.
- FR-6: Cover PSC configuration for private connectivity to Google APIs.
- FR-7: Identify gaps in the current repo implementation vs. a production-ready deployment.

## Deliverable

A single Markdown briefing document at `specs/009-vertex-ai-networking-briefing/briefing.md`.
