# Quickstart: Vertex AI Networking Briefing

**Branch**: `009-vertex-ai-networking-briefing` | **Date**: 2026-04-17

## Purpose

This quickstart explains how to use the technical briefing document for the Vertex AI networking architecture review meeting.

## Step 1: Open the Briefing

The briefing document is at:

```
specs/009-vertex-ai-networking-briefing/briefing.md
```

It is a standalone Markdown document with Mermaid diagrams. Render it in any Markdown viewer that supports Mermaid (GitHub, VS Code with Mermaid extension, Obsidian, etc.).

## Step 2: Briefing Structure

The document is organized into 7 sections for the meeting:

| Section | Topic | Time Estimate |
|---------|-------|---------------|
| 1 | Outbound: Model Armor → Gemini (floor settings, inline screening) | 10 min |
| 2 | Inbound: PSC → Agent Engine (subnet, network attachment, deploy) | 15 min |
| 3 | VPC-SC Perimeter (restricted services, ingress/egress policies) | 10 min |
| 4 | Internet Egress (proxy + Cloud NAT for VPC-SC environments) | 5 min |
| 5 | Module Map (how Terraform modules wire together) | 5 min |
| 6 | Gaps and Recommendations (9 items) | 10 min |
| 7 | Discussion Points (6 topics) | Open |

## Step 3: Supporting Context

For deeper dives, the following repo files back up the briefing:

- `terraform/modules/model-armor/main.tf` — Model Armor template with 4 filter types
- `terraform/modules/networking/main.tf` — PSC subnet and network attachment
- `terraform/modules/vpc-sc/main.tf` — VPC-SC perimeter definition
- `terraform/modules/pattern-b-agent-engine/main.tf` — Agent Engine IAM and API enablement
- `terraform/modules/pattern-c-external/main.tf` — Cloud Run MCP with Cloud Armor
- `terraform/environments/dev/main.tf` — How all modules wire together
- `scripts/deploy_agent.py` — Agent deployment with PSC interface config
- `docs/technical-overview/08-security.md` — Four-layer security model

## Step 4: Research Findings

For the evidence base behind each section, see:

```
specs/009-vertex-ai-networking-briefing/research.md
```

This contains 6 research items (R-1 through R-6) with decisions, rationale, alternatives considered, and source attribution (repo files + Google developer knowledge).
