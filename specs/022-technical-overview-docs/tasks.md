# Tasks: Technical Overview Documentation Update (022)

**Input**: Design documents from `/specs/022-technical-overview-docs/`
**Branch**: `022-technical-overview-docs`

No tests are generated — this is a documentation-only feature. No Python, Bash, or Terraform is written.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on each other)
- **[Story]**: Which user story this task belongs to
- Each task targets a specific file — all edits are to `docs/technical-overview/` except the branch doc

---

## Phase 1: Setup

**Purpose**: Verify the working tree is clean and all reference material is at hand.

- [X] T001 Confirm branch is `022-technical-overview-docs` and working tree is clean (`git status`)
- [X] T002 [P] Re-read `specs/022-technical-overview-docs/research.md` to have all four service descriptions in context
- [X] T003 [P] Re-read current `docs/technical-overview/00-introduction.md` to confirm baseline before editing
- [X] T004 [P] Count modules in `terraform/modules/` to confirm the correct number for `09-testing.md` update

**Checkpoint**: Working context confirmed — proceed to foundational task

---

## Phase 2: Foundational

**Purpose**: Create the new chapter file that US1 (`00-introduction.md`) and US3 (`08-security.md`) both cross-reference.

- [X] T005 Create `docs/technical-overview/10-platform-services.md` with the correct file header, `## What you'll learn` preamble, and seven section stubs (Overview, Agent Identity, Agent Registry, Agent Gateway, Agent Observability, How the four compose, Google Cloud references) — file must exist for cross-references added in later tasks to resolve

**Checkpoint**: Chapter 10 file exists — US1 and US3 edits can now reference it

---

## Phase 3: User Story 1 — Introduction understands all platform services (Priority: P1) 🎯 MVP

**Goal**: A developer reading `00-introduction.md` can answer "what is Agent Gateway?", "what is Agent Registry?", "what changed about agent identity?", "how do we get observability?" without leaving the introduction.

**Independent Test**: Open `docs/technical-overview/00-introduction.md` in GitHub Markdown preview. Confirm (1) the architecture diagram renders and shows Agent Gateway, Agent Registry, and the Observability pipeline; (2) the "Key platform services" section has a named sub-heading for each of the four services; (3) each sub-heading answers what/why/gap in ~100–150 words.

### Implementation for User Story 1

- [X] T006 [US1] Update the `graph TB` architecture diagram in `docs/technical-overview/00-introduction.md` to add Agent Gateway (ingress + egress), Agent Registry, and Agent Observability (Telemetry API + Cloud Trace) nodes and edges — keep all existing nodes; add edges from User Layer through Agent Gateway to Agent Layer, from Agent Layer to OBS, and from AR_Reg to Agent Gateway; use `flowchart TB` syntax

- [X] T007 [US1] Rename the "A few things to notice" section heading in `docs/technical-overview/00-introduction.md` to "Key platform services" and restructure it so each existing bullet becomes a named sub-heading (`###`):
  - "Gemini Enterprise is the front door"
  - "The Conversational archetype is an orchestrator"
  - "The SharePoint MCP server is the bridge to the outside world"
  - "Everything goes through PSC"
  - "Model Armor sits in front of every agent" (update to note Agent Gateway integration)

- [X] T008 [US1] Add `### Agent Identity gives every agent its own cryptographic identity` sub-section to the "Key platform services" section of `docs/technical-overview/00-introduction.md` — content: what it is (per-agent SPIFFE identity, X.509 certs rotated every 24h, GA Nov 2025), what it does (authenticates the agent at every hop without a shared SA), gap it filled (all agents previously shared one `agent-engine-sa` SA — one compromise exposed all)

- [X] T009 [US1] Add `### Agent Registry is the platform's source of truth for what exists` sub-section to `docs/technical-overview/00-introduction.md` — content: what it is (unified catalog; auto-ingests Reasoning Engines when API enabled; Binding resources link agent→MCP server), what it does (makes agent–tool relationships explicit and platform-discoverable), gap it filled (relationships were implicit, no governance or topology visibility)

- [ ] T010 [US1] Add `### Agent Gateway enforces security policy at the network layer` sub-section to `docs/technical-overview/00-introduction.md` — content: what it is (two modes: ingress client→agent with Model Armor, egress agent→MCP with IAP + mTLS + DPoP + Model Armor), what it does (moves content safety and identity enforcement from agent code to platform infrastructure), gap it filled (Model Armor was a per-developer concern; a misconfigured agent could bypass it; gateway is uniform and cannot be skipped)

- [ ] T011 [US1] Add `### Agent Observability gives you distributed traces, not just logs` sub-section to `docs/technical-overview/00-introduction.md` — content: what it is (OTLP pipeline to Telemetry API; topology map, trace explorer, token metrics, eval data), what it does (shows end-to-end traces from user prompt through agent reasoning to MCP tool call), gap it filled (Cloud Logging gives raw events per-service; Observability synthesises cross-boundary traces and AI-specific metrics)

- [ ] T012 [US1] Update the "How to read this guide" section in `docs/technical-overview/00-introduction.md` to add a line for infrastructure engineers pointing to `10-platform-services.md`: "For the four governance services (Agent Identity, Agent Registry, Agent Gateway, Agent Observability), read [Platform services](10-platform-services.md)."

**Checkpoint**: `00-introduction.md` is independently complete and validates SC-001 and SC-002 from spec.md

---

## Phase 4: User Story 2 — Full depth chapter on platform services (Priority: P2)

**Goal**: An infrastructure engineer finds `10-platform-services.md` and gets full architectural depth on each service, with Mermaid diagrams, integration points, and GCP doc links.

**Independent Test**: Open `docs/technical-overview/10-platform-services.md`. Confirm it has four service sections, each with a Mermaid diagram, and cross-links to the relevant branch docs and spec files.

### Implementation for User Story 2

- [ ] T013 [US2] Fill the Overview section of `docs/technical-overview/10-platform-services.md` with the governance stack composition: Agent Identity (who) → Agent Registry (what) → Agent Gateway (allow?) → Agent Observability (did what?). Include a `flowchart LR` Mermaid diagram showing the four services as a left-to-right chain with labels.

- [ ] T014 [P] [US2] Fill the Agent Identity section of `docs/technical-overview/10-platform-services.md` — what/why/gap narrative sourced from research.md R1; include a code block showing the SPIFFE principal format; include a `graph LR` Mermaid showing the deploy-time flow: deploy_agent.py → Agent Runtime → SPIFFE identity provisioned; link to `docs/013-agent-identity.md`, `08-security.md`, and the GCP Agent Identity reference

- [ ] T015 [P] [US2] Fill the Agent Registry section of `docs/technical-overview/10-platform-services.md` — what/why/gap narrative sourced from research.md R2; include a `graph TD` Mermaid showing resource types (Agent node auto-ingested, McpServer node explicitly registered, Binding edge connecting them, Endpoint node); include a code block showing the Binding creation API call; link to `docs/020-agent-registry.md` and GCP Agent Registry reference

- [ ] T016 [P] [US2] Fill the Agent Gateway section of `docs/technical-overview/10-platform-services.md` — what/why/gap narrative sourced from research.md R3; include a `flowchart TD` Mermaid showing both modes (Client-to-Agent ingress path and Agent-to-Anywhere egress path) with the security controls on each path (Model Armor ingress; IAP + mTLS + DPoP + Model Armor egress); note DRY_RUN → enforcement upgrade path; link to `docs/019-agent-gateway.md` and GCP Agent Gateway reference

- [ ] T017 [P] [US2] Fill the Agent Observability section of `docs/technical-overview/10-platform-services.md` — what/why/gap narrative sourced from research.md R4; include a `flowchart TD` Mermaid showing the OTLP pipeline (Agent Runtime → Telemetry API → Cloud Trace / Cloud Monitoring / Agent Observability UI, and MCP server → Telemetry API); include the three OTel env var table; link to `docs/021-agent-observability.md` and GCP Agent Observability reference

- [ ] T018 [US2] Fill the "How the four compose" section of `docs/technical-overview/10-platform-services.md` — prose explaining that none of the four services is optional in production and why (Identity authenticates → Registry declares → Gateway enforces → Observability records); include a `sequenceDiagram` showing a governed request: client → Agent Gateway ingress → Agent Runtime → Agent Gateway egress → MCP server, with annotations for which service controls each hop

- [ ] T019 [US2] Fill the Google Cloud references section of `docs/technical-overview/10-platform-services.md` with links to: Agent Identity docs, Agent Registry docs, Agent Gateway docs, Agent Observability / Telemetry API docs, OpenTelemetry GenAI semantic conventions

**Checkpoint**: `10-platform-services.md` is independently complete and validates SC-003 from spec.md

---

## Phase 5: User Story 3 — Agent Gateway in the security model (Priority: P3)

**Goal**: A security reviewer sees Agent Gateway as an explicit named component in the defence-in-depth diagram, and the enforcement model narrative is in the main body — not buried as an aside.

**Independent Test**: Open `docs/technical-overview/08-security.md`. Confirm (1) the defence-in-depth Mermaid diagram has an Agent Gateway node; (2) there is a `## Layer 1b: Network governance — Agent Gateway` section in the main narrative; (3) the threat-control table has rows for agent impersonation and unauthorized tool access.

### Implementation for User Story 3

- [ ] T020 [US3] Update the defence-in-depth `graph TD` diagram in `docs/technical-overview/08-security.md` to add Agent Gateway as an explicit component — add a `subgraph "Layer 1b: Network governance"` containing `GW[Agent Gateway<br/>ingress + egress]` and `IAP[Context-Aware Access<br/>mTLS + DPoP]`; update the edge chain to `PSC --> GW --> WIF`

- [ ] T021 [US3] Add a `## Layer 1b: Network governance — Agent Gateway` section to `docs/technical-overview/08-security.md`, positioned between the Layer 1 (PSC/internal routing) section and the Layer 2 (Identity) section — content: two modes (ingress: client→agent with Model Armor; egress: agent→MCP with IAP + mTLS + DPoP + Model Armor); DRY_RUN initial state and upgrade procedure (remove `iamEnforcementMode: DRY_RUN`, re-run `deploy.sh`); reference `docs/019-agent-gateway.md`

- [ ] T022 [US3] Remove the "Agent Gateway enforcement model" block from the Layer 2 Identity section of `docs/technical-overview/08-security.md` (it was previously an aside within the IAM section) — it is now superseded by the new Layer 1b section added in T021 (run after T021)

- [ ] T023 [P] [US3] Add two rows to the threat-to-control table in `docs/technical-overview/08-security.md`:
  - `| Agent impersonation / SPIFFE credential forgery | Network | Agent Identity mTLS + DPoP via Agent Gateway | Cryptographic proof of identity at every hop; no shared secret that can be stolen |`
  - `| Unauthorized tool access (agent calling unapproved MCP server) | Network | Agent Gateway egress + Agent Registry Binding | Binding is the allowlist; gateway blocks any call not declared in a Binding |`

**Checkpoint**: `08-security.md` is independently complete and validates SC-004 from spec.md (all Mermaid diagrams render)

---

## Phase 6: Polish — Full chapter sweep for remaining staleness

**Purpose**: Fix all staleness found in the audit across chapters 02, 03, 07, 09 and update navigation files.

- [ ] T024 [P] Update `docs/technical-overview/02-pattern-b-agent-engine.md` — add a brief note after Phase 2 (deploy) explaining that enabling `agentregistry.googleapis.com` causes Agent Runtime to auto-ingest the Reasoning Engine into Agent Registry; update the "Full deploy pipeline" prose to mention the `create-binding` job (after deploy-agent + register-mcp-server, gated on `MCP_SERVER_URL && MCP_SERVER_URN`) and the `deploy-gateway` job (after deploy-agent, sandbox-only)

- [ ] T025 [P] Update `docs/technical-overview/03-pattern-c-mcp.md` — add a brief paragraph after the three SharePoint tools are described noting that `server.py` calls `configure_otel("sharepoint-mcp-server")` at startup (from `src/connectors/sharepoint/otel_setup.py`, added in branch 021), enabling MCP tool-call spans to appear in the distributed trace alongside agent-side spans; cross-reference `docs/021-agent-observability.md`

- [ ] T026 [P] Update the deploy pipeline Mermaid diagram in `docs/technical-overview/07-cicd-guardrails.md` to add the two missing jobs: `CB[create-binding]` (depends on deploy-agent and register-mcp-server, gated on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`) and `GW[deploy-gateway]` (depends on deploy-agent, sandbox-only); update the deploy pipeline prose to describe these two jobs; add a note to the deploy-agent step description that `--enable-telemetry` is passed unconditionally

- [ ] T027 [P] Update `docs/technical-overview/09-testing.md` with all four additions from the audit:
  - Contract tests section: add `tests/contract/test_register_binding.py` (validates Binding API call shape and 409 handling, no GCP needed) and `tests/contract/test_sharepoint_otel.py` (validates `configure_otel()` creates OTLP exporter with correct endpoint, no GCP needed)
  - Unit tests section: add `tests/unit/test_deploy_agent.py` entry for the OTel telemetry flag (validates that `--enable-telemetry` injects the correct three env vars)
  - Integration tests section: add `tests/integration/test_sandbox_gateway.py` (validates Agent Gateway YAML structure, no GCP needed)
  - Coverage matrix: add the four new rows (`scripts/register_binding`, `src/connectors/sharepoint/otel_setup`, `scripts/deploy_agent OTel`, `scripts/agent-gateway`)
  - Fix Terraform modules count to match actual `terraform/modules/` directory count (use count confirmed in T004)

- [ ] T028 [P] Update `docs/technical-overview/README.md` — add table row: `| 10 | [Platform services](10-platform-services.md) | The four governance services: Agent Identity, Agent Registry, Agent Gateway, Agent Observability |`

- [ ] T029 Create `docs/022-technical-overview-docs.md` — branch documentation required by the constitution; cover: (1) what this branch introduces and why; (2) architecture before (gaps) and after (updated docs) using Mermaid diagrams; (3) table of files changed; (4) verification steps from `specs/022-technical-overview-docs/quickstart.md`

- [ ] T030 Run verification steps from `specs/022-technical-overview-docs/quickstart.md`: check all Mermaid diagrams with `grep -r "mermaid" docs/technical-overview/` and confirm no ASCII art diagrams were introduced; confirm `10-platform-services.md` is reachable from `00-introduction.md` and `README.md` via `grep -r "10-platform-services" docs/technical-overview/`

- [ ] T031 [P] Update `docs/technical-overview/01-infrastructure.md` — add a cross-reference sentence to `10-platform-services.md` in two places: (1) at the end of the IAM section after the Agent Identity paragraph ("For a full explanation of Agent Identity, Agent Registry, Agent Gateway, and Agent Observability, see [Platform services](10-platform-services.md)."); (2) at the end of the Observability section after the OTel APIs paragraph (same link) — covers spec.md G4

**Checkpoint**: All chapters updated, branch doc created, cross-references verified

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — creates the file that US1 and US3 cross-reference
- **User Stories (Phases 3, 4, 5)**: All depend on Phase 2 (chapter 10 file must exist)
  - Phase 3 (US1) and Phase 4 (US2) can proceed in parallel once Phase 2 is done
  - Phase 5 (US3) can proceed in parallel with Phases 3 and 4
- **Polish (Phase 6)**: All tasks are independent of each other and of Phases 3–5, but run after US phases are complete

### Within Each Phase

- All `[P]`-marked tasks target different files — they can run simultaneously
- Tasks without `[P]` within a phase run sequentially (T006–T012 in Phase 3; T013–T019 in Phase 4; T020–T023 in Phase 5)

---

## Parallel Opportunities

```bash
# Phase 3: US1 tasks run in sequence (all target 00-introduction.md)
Task: T006 — update architecture diagram
Task: T007 — restructure "Key platform services" section
Task: T008 — add Agent Identity sub-section
Task: T009 — add Agent Registry sub-section
Task: T010 — add Agent Gateway sub-section
Task: T011 — add Agent Observability sub-section
Task: T012 — update "How to read this guide"

# Phase 4: US2 tasks marked [P] can run in parallel (different sections of same file)
Task: T014 — Agent Identity section
Task: T015 — Agent Registry section
Task: T016 — Agent Gateway section
Task: T017 — Agent Observability section
# Then T018, T019 sequentially

# Phase 5: US3 — T020, T021, T022 run sequentially; T023 is [P]

# Phase 6: All [P] tasks target different files — fully parallel
Task: T024 — 02-pattern-b-agent-engine.md
Task: T025 — 03-pattern-c-mcp.md
Task: T026 — 07-cicd-guardrails.md
Task: T027 — 09-testing.md
Task: T028 — README.md
Task: T029 — docs/022-technical-overview-docs.md
```

---

## Implementation Strategy

### MVP First (US1 only)

1. Phase 1: Setup
2. Phase 2: Create chapter 10 stub (T005)
3. Phase 3: Update `00-introduction.md` (T006–T012)
4. **STOP and VALIDATE**: Introduction renders correctly, all four services have sub-headings
5. Proceed to Phase 4 (depth chapter) and Phase 5 (security chapter) in any order

### Full Delivery

1. Setup → Foundational → US1 → US2 + US3 in parallel → Polish in parallel
2. Each story can be reviewed independently before moving to the next

---

## Notes

- No test tasks — this is documentation only
- Every Mermaid diagram MUST use a supported syntax keyword (`flowchart TD`, `graph LR`, `sequenceDiagram`) — `graph TB` is also valid
- All file paths in task descriptions are absolute relative to repo root
- Use content from `specs/022-technical-overview-docs/research.md` as the authoritative source for service descriptions — do not paraphrase from memory. `research.md` was produced from `mcp__google-dev-knowledge__answer_query` and constitutes the "GCP-sourced content" required by US2; no additional live queries are needed at implementation time.
- After T030 validation, the branch is ready for `docs/022-technical-overview-docs.md` to be reviewed and a PR opened
