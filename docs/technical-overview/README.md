# AIPatterns technical overview

A comprehensive guide to the architecture, patterns, and design decisions behind the AIPatterns project — a catalog of agentic AI building blocks for Google Cloud Platform.

## Who this is for

You're a developer, platform engineer, or architect who needs to understand how this system works — either to deploy it, extend it, or build agents on top of it. You know your way around Python, Terraform, and GCP, but you might be new to ADK, Agent Runtime, or Model Context Protocol.

## How to read this guide

Each chapter stands alone. Jump to whatever interests you. If you're starting from scratch, read them in order — they build on each other.

## Chapters

| # | Chapter | What you'll learn |
|---|---------|-------------------|
| 00 | [Introduction](00-introduction.md) | What this project is, the two-layer architecture, and how everything fits together |
| 01 | [Infrastructure foundations](01-infrastructure.md) | The 11 Terraform modules that provision networking, IAM, DNS, observability, and container registry |
| 02 | [Pattern B: deploying agents to Agent Runtime](02-pattern-b-agent-engine.md) | How agents get from source code to a running service on Vertex AI Agent Runtime with PSC networking and Agent Identity |
| 03 | [Pattern C: external interactions via MCP](03-pattern-c-mcp.md) | How MCP servers on Cloud Run connect agents to SharePoint and other external data sources |
| 04 | [Workflow templates](04-workflow-templates.md) | The five ADK workflow patterns — sequential, loop, parallel, multi-agent A2A, and MCP integration |
| 05 | [AI archetypes](05-archetypes.md) | The five agent archetypes — foundational, drafting, research, conversational, and verification |
| 06 | [Interaction patterns](06-interaction-patterns.md) | Two ways to integrate agents into applications — user-present UI and headless service-to-agent |
| 07 | [CI/CD and guardrails](07-cicd-guardrails.md) | GitHub Actions pipelines, pattern verification, Model Armor checks, and the evaluation framework |
| 08 | [Security architecture](08-security.md) | Defence in depth — PSC, IAM, WIF, Model Armor, and CI guardrails working together |
| 09 | [Testing strategy](09-testing.md) | The four-layer test pyramid and what each layer catches |
| 10 | [Platform services](10-platform-services.md) | The four governance services: Agent Identity, Agent Registry (v1 GA), Agent Gateway (GA), Agent Observability |
| 11 | [FinOps and cost attribution](11-finops.md) | Label taxonomy, quota management, billing budget alerts, context caching |
| A | [Glossary](appendix-glossary.md) | Key terms and their definitions |
