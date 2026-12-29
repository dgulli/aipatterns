# 022 — Technical overview documentation update

## What this branch does

Branches 013–021 shipped four platform-level services — Agent Identity, Agent Registry, Agent Gateway, Agent Observability — without updating the main documentation. This branch closes that gap:

1. **New chapter** (`docs/technical-overview/10-platform-services.md`): a single reference for all four governance services, covering what each one is, what gap it fills, and how the four compose into a unified governance stack.
2. **Introduction update** (`00-introduction.md`): the architecture diagram now shows the governance layer, and "A few things to notice" is replaced with "Key platform services" — four properly explained sub-sections.
3. **Security update** (`08-security.md`): Agent Gateway is promoted from a footnote to its own defence-in-depth layer (Layer 1b), with two new threat-control rows in the threat table.
4. **Pattern B update** (`02-pattern-b-agent-engine.md`): the deploy flow now shows `--enable-telemetry`, Agent Registry auto-ingestion, and steps 4 and 5 (`create-binding`, `deploy-gateway`).
5. **Pattern C update** (`03-pattern-c-mcp.md`): an OpenTelemetry instrumentation sub-section explains how MCP tool calls emit OTLP spans correlated with agent-side traces.
6. **CI/CD update** (`07-cicd-guardrails.md`): deploy pipeline diagram and prose updated for `create-binding` and `deploy-gateway` jobs.
7. **Testing update** (`09-testing.md`): four new test file sections added (register_binding contract, sharepoint OTel contract, deploy_agent OTel unit, sandbox_gateway integration); Terraform module count corrected from 8 to 11.
8. **Infrastructure update** (`01-infrastructure.md`): module count corrected from 8 to 11; cross-reference sentences added to IAM and Observability sections.
9. **README update** (`docs/technical-overview/README.md`): chapter 10 row added; module count corrected.

## Architecture: before and after

### Before (branches 001–018)

```mermaid
flowchart TB
    subgraph "User Layer"
        GE[Gemini Enterprise]
        UI[Generic UI]
        HL[Headless]
    end

    subgraph "Agent Layer"
        AE_F[Foundational Agent]
        AE_D[Drafting Agent]
        AE_R[Research Agent]
        AE_C[Conversational Agent]
        AE_V[Verification Agent]
    end

    subgraph "Tool Layer"
        MCP_SP[SharePoint MCP<br/>Cloud Run]
        MA[Model Armor]
    end

    GE & UI & HL --> AE_F & AE_D & AE_R & AE_C & AE_V
    AE_C -->|A2A| AE_F & AE_D & AE_R & AE_V
    AE_F & AE_D & AE_R & AE_C & AE_V --> MCP_SP
    MA -.->|sanitize prompts/responses| AE_F
```

### After (branch 022 — all governance services documented)

```mermaid
flowchart TB
    subgraph "User Layer"
        GE[Gemini Enterprise]
        UI[Generic UI]
        HL[Headless]
    end

    subgraph "Platform Governance"
        AGW[Agent Gateway<br/>ingress + egress]
        AR_REG[Agent Registry<br/>catalog + bindings]
        AO[Agent Observability<br/>traces + topology]
    end

    subgraph "Agent Layer"
        AE_F[Foundational Agent<br/>Agent Identity]
        AE_D[Drafting Agent<br/>Agent Identity]
        AE_R[Research Agent<br/>Agent Identity]
        AE_C[Conversational Agent<br/>Agent Identity]
        AE_V[Verification Agent<br/>Agent Identity]
    end

    subgraph "Tool Layer"
        MCP_SP[SharePoint MCP<br/>Cloud Run]
        MA[Model Armor]
    end

    GE & UI & HL --> AGW
    AGW --> AE_F & AE_D & AE_R & AE_C & AE_V
    AE_C -->|A2A| AE_F & AE_D & AE_R & AE_V
    AGW -.->|egress governs| MCP_SP
    AR_REG -.->|binding lookup| AGW
    AE_F & AE_D & AE_R & AE_C & AE_V -.->|OTLP| AO
    MA -.->|sanitize| AGW
```

## Files changed

| File | Change type | Summary |
|------|-------------|---------|
| `docs/technical-overview/10-platform-services.md` | **New** | Full chapter: Agent Identity, Agent Registry, Agent Gateway, Agent Observability — what each is, what gap it fills, composition diagram |
| `docs/technical-overview/00-introduction.md` | Updated | Architecture diagram adds Platform Governance subgraph; "A few things to notice" → "Key platform services" with 4 sub-sections |
| `docs/technical-overview/01-infrastructure.md` | Updated | Module count 8 → 11; cross-reference sentences in IAM and Observability sections |
| `docs/technical-overview/02-pattern-b-agent-engine.md` | Updated | Deploy flow shows `--enable-telemetry`; Agent Registry auto-ingestion paragraph; steps 4 and 5 in full deploy pipeline |
| `docs/technical-overview/03-pattern-c-mcp.md` | Updated | OTel instrumentation sub-section; explains OTLP span emission and W3C trace context |
| `docs/technical-overview/07-cicd-guardrails.md` | Updated | Deploy pipeline diagram + prose for `create-binding` and `deploy-gateway` jobs |
| `docs/technical-overview/08-security.md` | Updated | New Layer 1b (Agent Gateway); two new rows in threat-control table |
| `docs/technical-overview/09-testing.md` | Updated | 4 new test file sections; module count 8 → 11 with full list; 4 new coverage matrix rows |
| `docs/technical-overview/README.md` | Updated | Chapter 10 row added; module count corrected |
| `specs/022-technical-overview-docs/spec.md` | New | Feature specification |
| `specs/022-technical-overview-docs/plan.md` | New | Implementation plan |
| `specs/022-technical-overview-docs/research.md` | New | GCP-sourced research for all four services |
| `specs/022-technical-overview-docs/tasks.md` | New | 31-task breakdown |

## Verification

Run these checks after merge to confirm cross-references resolve correctly:

```bash
# All chapters link to chapter 10
grep -r "10-platform-services" docs/technical-overview/

# Chapter 10 exists and has mermaid diagrams
grep -c "mermaid" docs/technical-overview/10-platform-services.md

# README has chapter 10 row
grep "Platform services" docs/technical-overview/README.md

# Module count is 11 everywhere
grep -r "11 Terraform modules\|11 modules" docs/technical-overview/
```

Expected output:
- `grep -r "10-platform-services"` returns at least 3 files (00-introduction.md, 01-infrastructure.md, README.md)
- `grep -c "mermaid"` returns ≥ 5
- README grep finds the chapter 10 row
- Module count grep finds matches in README.md and 01-infrastructure.md
