---
description: "Task list for Agent Observability — OpenTelemetry Integration"
---

# Tasks: Agent Observability — OpenTelemetry Integration

**Input**: `specs/021-agent-observability/`  
**Branch**: `021-agent-observability`  
**Spec**: spec.md | **Plan**: plan.md | **Contracts**: contracts/otel_setup_contract.md

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story (US1 = agent traces via env vars, US2 = MCP server OTel)

---

## Phase 1: Setup

**Purpose**: No new project structure needed — adds to existing Terraform modules, scripts, and src/connectors

*(No setup tasks — existing project structure used as-is)*

---

## Phase 2: Foundational — Terraform API enablement and IAM

**Purpose**: Must be complete before either user story can be verified against live GCP

**⚠️ CRITICAL**: US1 live verification and US2 OTLP export both depend on this phase

- [X] T001 Add three `google_project_service` resources (`telemetry.googleapis.com`, `cloudtrace.googleapis.com`, `monitoring.googleapis.com`) to `terraform/modules/observability/main.tf` — all with `disable_on_destroy = false` and `disable_dependent_services = false`
- [X] T002 Add `data "google_project"` data source and three `google_project_iam_member` resources for the Agent Identity SA (`service-${data.google_project.project.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) with roles `roles/telemetry.tracesWriter`, `roles/logging.logWriter`, and `roles/monitoring.metricWriter` to `terraform/modules/iam/main.tf`
- [X] T003 Run `terraform fmt -recursive terraform/ && terraform validate` in `terraform/modules/observability/`, `terraform/modules/iam/`, `terraform/environments/dev/`, and `terraform/environments/sandbox/` and confirm zero errors

**Checkpoint**: Terraform validates cleanly; APIs + IAM committed

---

## Phase 3: User Story 1 — Agent Traces Visible in Agent Observability (Priority: P1) 🎯 MVP

**Goal**: Adding three OTel env vars to the Agent Runtime deploy config activates the built-in OTel exporter, populating Cloud Trace + Agent Observability views without any agent source code changes.

**Independent Test**: `uv run pytest tests/unit/test_deploy_agent.py -v` → 2 PASSED

### TDD — Write tests FIRST (RED before implementation)

> **NOTE: Write these tests FIRST, confirm they FAIL before writing implementation**

- [X] T004 [US1] Write 2 unit tests in `tests/unit/test_deploy_agent.py`: `test_enable_telemetry_adds_env_vars` (call `_build_deploy_config` with `enable_telemetry=True`, assert `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY`, `OTEL_SEMCONV_STABILITY_OPT_IN`, and `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` all present in `env_variables`) and `test_disable_telemetry_no_env_vars` (call with `enable_telemetry=False`, assert none of the three keys present) — per `contracts/otel_setup_contract.md`
- [X] T005 [US1] Confirm RED: run `uv run pytest tests/unit/test_deploy_agent.py -v` and verify both tests fail (`TypeError` or `ImportError` expected — parameter not yet added)

### Implementation for User Story 1

- [X] T006 [US1] Add `enable_telemetry: bool = False` parameter to `_build_deploy_config()` in `scripts/deploy_agent.py`; when `True`, add the three OTel env vars to `config.setdefault("env_variables", {})`; add `--enable-telemetry` boolean argparse flag to `main()` and pass it through `deploy_agent()` to `_build_deploy_config()` (update all call sites)
- [X] T007 [US1] Confirm GREEN: run `uv run pytest tests/unit/test_deploy_agent.py -v` and verify both tests pass
- [X] T008 [US1] Add `--enable-telemetry` to the `Deploy agent` step in `.github/workflows/deploy.yml` (the step that calls `scripts/deploy_agent.py`); pass it unconditionally so all CI deployments emit telemetry

**Checkpoint**: `uv run pytest tests/unit/test_deploy_agent.py -v` → 2 PASSED; `uv run python scripts/deploy_agent.py --help` shows `--enable-telemetry`

---

## Phase 4: User Story 2 — MCP Server Tool Spans in Distributed Traces (Priority: P2)

**Goal**: The FastMCP SharePoint connector emits OTel spans for each tool call, enabling end-to-end distributed traces from agent request through MCP tool invocation.

**Independent Test**: `uv run pytest tests/contract/test_sharepoint_otel.py -v` → 2 PASSED

### TDD — Write tests FIRST (RED before implementation)

> **NOTE: Write these tests FIRST, confirm they FAIL before writing implementation**

- [X] T009 [US2] Write 2 contract tests in `tests/contract/test_sharepoint_otel.py`: `test_configure_otel_sets_tracer_provider` (mock `google.auth.default` to return fake credentials, mock `credentials.refresh` as no-op, call `configure_otel("test-service")`, assert `OTLPSpanExporter` instantiated with `endpoint="https://telemetry.googleapis.com:443/v1/traces"` and trace provider is set) and `test_configure_otel_is_noop_without_adc` (mock `google.auth.default` to raise `DefaultCredentialsError`, call `configure_otel("test-service")`, assert no exception raised and `OTLPSpanExporter` NOT instantiated) — per `contracts/otel_setup_contract.md`
- [X] T010 [US2] Confirm RED: run `uv run pytest tests/contract/test_sharepoint_otel.py -v` and verify both tests fail (`ImportError` expected — module not yet created)

### Implementation for User Story 2

- [X] T011 [US2] Create `src/connectors/sharepoint/otel_setup.py` with `configure_otel(service_name: str) -> None` that: (1) calls `google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])`, (2) refreshes credentials, (3) creates `OTLPSpanExporter(endpoint="https://telemetry.googleapis.com:443/v1/traces", headers={"Authorization": f"Bearer {credentials.token}"})`, (4) sets up `TracerProvider` with `BatchSpanProcessor`, (5) calls `trace.set_tracer_provider(provider)`; catches `google.auth.exceptions.DefaultCredentialsError` — logs warning and returns without raising
- [X] T012 [US2] Update `src/connectors/sharepoint/server.py` to import and call `configure_otel("sharepoint-mcp-server")` at module level after the existing imports; add the import `from .otel_setup import configure_otel`
- [X] T013 [US2] Confirm GREEN: run `uv run pytest tests/contract/test_sharepoint_otel.py -v` and verify both tests pass

**Checkpoint**: `uv run pytest tests/contract/test_sharepoint_otel.py -v` → 2 PASSED

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Packages, docs, lint, CI validation

- [X] T014 Add OTel packages to two places: (1) root `pyproject.toml` under `[project.dependencies]`: `opentelemetry-instrumentation-google-genai>=0.4b0`, `opentelemetry-exporter-otlp-proto-grpc>=1.0`, `opentelemetry-sdk>=1.27`; (2) `src/connectors/sharepoint/pyproject.toml` under `[project.dependencies]`: `opentelemetry-exporter-otlp-proto-grpc>=1.0`, `opentelemetry-sdk>=1.27` (runtime deps needed on Cloud Run); run `uv sync` to update lockfile
- [X] T015 [P] Write `docs/021-agent-observability.md` using the `technical-writer:technical-writer` skill: cover what was added (API enablement, IAM grants, deploy script flag, MCP server OTel), architecture before/after with Mermaid diagrams, files changed table, and quickstart verification steps
- [X] T016 [P] Check `docs/technical-overview/` for stale references — update `01-infrastructure.md` (new observability APIs, new IAM grants for Agent Identity SA), `02-pattern-b-agent-engine.md` (--enable-telemetry flag and env vars), `08-security.md` (new IAM roles for Agent Identity), and `appendix-glossary.md` (OpenTelemetry, Telemetry API, OTLP) as needed
- [X] T017 Run `uv run ruff check . && uv run ruff format --check .` and fix any violations; run `uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v` and confirm zero regressions
- [X] T018 Push branch and confirm `ci.yml` passes in GitHub Actions

---

## Dependencies

```
T001 → T002 → T003             (Terraform: APIs → IAM → validate; sequential)
T003 → T004 → T005 → T006 → T007 → T008   (US1: TDD + impl; sequential)
T003 → T009 → T010 → T011 → T012 → T013   (US2: TDD + impl; sequential)
T008 → T015                    (docs after deploy.yml wired)
T013 → T015                    (docs after MCP server instrumented)
T007 → T017                    (lint after all code written)
T013 → T017
T017 → T018                    (push after lint passes)
T014 → T013                    (OTel packages must be installed before GREEN test run — otel_setup.py imports at module level)
T003 → T014                    (run after Terraform validates; packages needed before US2 GREEN test)
```

## Parallel Opportunities

After T003 (Terraform validates):
- T004 [US1 TDD] and T009 [US2 TDD] can run in parallel (different files)
- T014 [packages] must run before T013 (US2 GREEN test); can run in parallel with US1 work
- T015 [branch docs] and T016 [tech overview] can run in parallel (different files)

## Implementation Strategy

**MVP = Phase 2 + Phase 3**: APIs enabled, IAM granted, `--enable-telemetry` flag working, agent traces visible in Cloud Trace.

**Incremental delivery**:
1. T001–T003: Terraform foundation
2. T004–T008: US1 TDD + implementation (agent traces via env vars)
3. T009–T013: US2 TDD + implementation (MCP server OTel)
4. T014–T018: packages + docs + lint + CI

**Total tasks**: 18  
**US1 tasks**: 5 (T004–T008)  
**US2 tasks**: 5 (T009–T013)  
**Foundational tasks**: 3 (T001–T003)  
**Polish tasks**: 5 (T014–T018)  
**Parallel opportunities**: T004||T009 after T003; T015||T016 after T013
