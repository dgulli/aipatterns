# Technical Design Document: AI Platform & Catalog

> **This document has been superseded by the
> [technical overview](technical-overview/README.md)** — an 11-chapter
> guide with mermaid diagrams, code walkthroughs, and Google Cloud
> documentation references.

## Quick links

| Topic | Chapter |
|-------|---------|
| System architecture | [Introduction](technical-overview/00-introduction.md) |
| Terraform modules | [Infrastructure foundations](technical-overview/01-infrastructure.md) |
| Agent Engine deployment | [Pattern B](technical-overview/02-pattern-b-agent-engine.md) |
| MCP and SharePoint | [Pattern C](technical-overview/03-pattern-c-mcp.md) |
| ADK workflow patterns | [Workflow templates](technical-overview/04-workflow-templates.md) |
| Agent archetypes | [AI archetypes](technical-overview/05-archetypes.md) |
| UI and headless integration | [Interaction patterns](technical-overview/06-interaction-patterns.md) |
| CI/CD pipelines | [CI/CD and guardrails](technical-overview/07-cicd-guardrails.md) |
| Security controls | [Security architecture](technical-overview/08-security.md) |
| Test pyramid | [Testing strategy](technical-overview/09-testing.md) |
| Key terms | [Glossary](technical-overview/appendix-glossary.md) |

## Tooling integrations

### agents-cli skills (Google ADK)

The seven `google-agents-cli-*` skills published by Google (Claude Code / Gemini CLI / Codex format) are installed into each developer's coding-assistant config to give authoritative, Google-authored guidance for ADK, scaffold, eval, deploy, publish, and observability workflows. The skills are markdown files loaded by the coding assistant; they add zero runtime dependency to this repo.

**Install (per developer, once)**:

```bash
npx skills add google/agents-cli
```

The full CLI (`uvx google-agents-cli setup`) is NOT installed repo-wide — only the skills are adopted. See [`specs/011-agents-cli-assessment/research.md`](../specs/011-agents-cli-assessment/research.md) for the full assessment and rationale.

**Revisit trigger**: re-evaluate CLI / Terraform adoption (beyond skills) when `google-agents-cli` reaches GA AND supports `host_project_id` / Shared VPC, AND supports `--cicd-runner gitlab_ci` (see `research.md §R9` for the full revisit conditions).

### Environments

#### Sandbox (`terraform/environments/sandbox/`)

Use sandbox when the target deployment does not require regulated FSI controls (no VPC-SC, no KMS, no Shared VPC). It is the canonical starting point for lightweight demos, Agent Identity showcasing, and Agent Gateway prototyping.

The sandbox uses the same module library as `dev`/`staging` but omits `vpc-sc`, `kms`, `secure-web-proxy`, `cloud-dns`, and `host_project_id`. Agent Gateway (GA) is gated by `var.enable_agent_gateway = false` (set `true` to deploy declaratively via `terraform/modules/agent-gateway/`). See [`terraform/environments/sandbox/README.md`](../terraform/environments/sandbox/README.md) for the module inclusion/exclusion table and Agent Gateway activation steps.

**When to use sandbox vs. dev/staging**:
- Sandbox: non-regulated demos, Agent Identity / Agent Gateway prototyping, experimentation without VPC-SC overhead.
- dev/staging: regulated financial services (FSI) deployments with VPC-SC perimeter, CMEK, and Shared VPC.

**Reference**: [`specs/012-agent-platform-assessment/research.md`](../specs/012-agent-platform-assessment/research.md) §R2, §R3.

