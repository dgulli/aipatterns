---
description: "Wire OpenTelemetry instrumentation for ADK agents on Agent Runtime + MCP server distributed tracing"
---

# Feature Specification: Agent Observability — OpenTelemetry Integration

**Branch**: `021-agent-observability`  
**Issue**: #50  
**Priority**: P1 — Foundational observability; unblocks topology view (depends on #49 ✅)

## Overview

Gemini Enterprise Agent Platform's observability suite (Preview) provides traces, metrics, topology maps, and evaluation dashboards for deployed agents. It ingests telemetry via the Telemetry API (OTLP format).

ADK agents on Vertex AI Agent Runtime can emit OTel telemetry automatically via three environment variables — no agent source code changes required. This feature enables that instrumentation across the Terraform stack, the deploy script, and the FastMCP MCP server for end-to-end distributed tracing.

## User Stories

### US1 — Agent traces visible in Agent Observability (Priority: P1) 🎯 MVP

**As a** platform engineer,  
**I want** ADK agents on Agent Runtime to automatically emit OpenTelemetry traces,  
**So that** the Agent Observability Overview, Models, Tools, and Traces views are populated with real data.

**Acceptance criteria:**
- `telemetry.googleapis.com`, `cloudtrace.googleapis.com`, and `monitoring.googleapis.com` APIs are enabled in the Terraform observability module
- `scripts/deploy_agent.py` accepts `--enable-telemetry` flag that adds the three OTel env vars to the deploy config
- Agent Identity SA (`service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) is granted `roles/telemetry.tracesWriter`, `roles/logging.logWriter`, and `roles/monitoring.metricWriter`
- Redeploying the agent with `--enable-telemetry` results in traces visible in Cloud Trace
- `uv run pytest tests/unit/test_deploy_agent.py -v` passes (env var wiring tested)

**Independent test**: `uv run python scripts/deploy_agent.py --help` shows `--enable-telemetry` flag; `uv run pytest tests/unit/test_deploy_agent.py -v` → 2 PASSED

### US2 — MCP server tool spans in distributed traces (Priority: P2)

**As a** platform engineer,  
**I want** the FastMCP SharePoint connector to emit OTel spans for each tool call,  
**So that** distributed traces show end-to-end flow from user request → agent → MCP tool.

**Acceptance criteria:**
- `src/connectors/sharepoint/otel_setup.py` created with `configure_otel(service_name)` that configures OTLP export to `telemetry.googleapis.com:443`
- `server.py` calls `configure_otel` on startup; W3C trace context propagation is automatic once the OTel provider is configured (no explicit header extraction code required)
- OTel packages added to root `pyproject.toml` and `src/connectors/sharepoint/pyproject.toml` (Cloud Run runtime deps)
- `uv run pytest tests/contract/test_sharepoint_otel.py -v` → 2 PASSED (no live GCP required)

**Independent test**: `uv run pytest tests/contract/test_sharepoint_otel.py -v` → 2 PASSED

## Functional Requirements

### Terraform API Enablement

**FR-001**: `terraform/modules/observability/main.tf` MUST include `google_project_service` resources for:
- `telemetry.googleapis.com` (OTLP trace ingest — primary requirement)
- `cloudtrace.googleapis.com` (Cloud Trace UI and read API)
- `monitoring.googleapis.com` (OTel metrics ingest)

All with `disable_on_destroy = false` and `disable_dependent_services = false`.

### IAM for Telemetry Writing

**FR-002**: `terraform/modules/iam/main.tf` MUST grant these roles on the project to the Agent Identity service account (`serviceAccount:service-${data.google_project.project.number}@gcp-sa-aiplatform-re.iam.gserviceaccount.com`):
- `roles/telemetry.tracesWriter`
- `roles/logging.logWriter`
- `roles/monitoring.metricWriter`

Note: Agent Identity SA is a Google-managed SA (not defined in the IAM module) — grant via `google_project_iam_member` with the SA email pattern.

### Deploy Script OTel Flag

**FR-003**: `scripts/deploy_agent.py` MUST accept a `--enable-telemetry` boolean flag (default: `False`). When `True`, the following env vars are added to the deploy config's `env_variables`:
- `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true`
- `OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental`
- `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=EVENT_ONLY`

**FR-004**: `deploy.yml` MUST pass `--enable-telemetry` to the deploy step unconditionally (all agents should emit telemetry by default).

### OTel Packages

**FR-005**: `pyproject.toml` MUST add to the top-level `[project.dependencies]`:
- `opentelemetry-instrumentation-google-genai>=0.4b0`
- `opentelemetry-exporter-otlp-proto-grpc>=1.0`
- `opentelemetry-sdk>=1.27`

### MCP Server OTel Setup

**FR-006**: `src/connectors/sharepoint/otel_setup.py` MUST be created with `configure_otel(service_name: str) -> None` that:
- Creates an OTLP span exporter targeting `https://telemetry.googleapis.com:443/v1/traces`
- Authenticates using Application Default Credentials (`google.auth.default`)
- Refreshes credentials and passes the bearer token as an Authorization header
- Sets up a `TracerProvider` with `BatchSpanProcessor`
- Is a no-op (logs a warning, returns without raising) when ADC credentials are unavailable

**FR-007**: `src/connectors/sharepoint/server.py` MUST call `configure_otel("sharepoint-mcp-server")` on startup (module level, after imports). The W3C `traceparent` header propagation from incoming HTTP requests to outgoing MCP tool spans is handled by the OTel SDK automatically once the provider is configured.

## Success Criteria

**SC-001**: `terraform validate` passes on all modules and environments with the new API enablement resources.

**SC-002**: `uv run pytest tests/unit/test_deploy_agent.py tests/contract/test_sharepoint_otel.py -v` → all tests PASS.

**SC-003**: `uv run ruff check . && uv run ruff format --check .` → no violations.

**SC-004** (live verification — manual): After `terraform apply` and agent redeploy with `--enable-telemetry`, Cloud Trace shows agent traces within 5 minutes.

**SC-005** (live verification — manual): Agent Observability → Topology view shows the agent→MCP server connection (requires Agent Registry Binding from issue #49 ✅).

## Out of Scope

- Cloud Monitoring alerting policies and dashboards (can be a follow-up)
- Modifying ADK agent source code (OTel is enabled via env vars only)
- OTLP metric export from ADK agents (trace coverage is MVP; metrics follow automatically once `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` is set)
- Online evaluation monitors (separate feature from issue #37)
