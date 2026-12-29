# Implementation Plan: Agent Observability — OpenTelemetry Integration

**Branch**: `021-agent-observability` | **Date**: 2026-04-25 | **Spec**: spec.md  
**Input**: Feature specification from `/specs/021-agent-observability/spec.md`

## Summary

Enable OpenTelemetry instrumentation for ADK agents on Vertex AI Agent Runtime by: (1) enabling three GCP APIs in the Terraform observability module, (2) granting telemetry IAM roles to the Agent Identity SA, (3) adding a `--enable-telemetry` flag to `scripts/deploy_agent.py`, and (4) wiring OTel span export into the FastMCP SharePoint connector for end-to-end distributed tracing.

## Technical Context

**Language/Version**: Python 3.11, HCL (Terraform ≥ 1.5)  
**Primary Dependencies**: `opentelemetry-instrumentation-google-genai>=0.4b0`, `opentelemetry-exporter-otlp-proto-grpc>=1.0`, `opentelemetry-sdk>=1.27`, `google-auth` (already installed), `hashicorp/google ~> 6.0`  
**Storage**: N/A — Agent Registry state and telemetry managed by GCP  
**Testing**: pytest; contract tests (no GCP needed), unit tests for pure-function config building  
**Target Platform**: Vertex AI Agent Runtime (Google-managed), Cloud Run (FastMCP server)  
**Project Type**: Infrastructure + Python instrumentation wiring  
**Performance Goals**: N/A (instrumentation overhead is in the noise for agent workloads)  
**Constraints**: OTel env vars require agent redeploy to take effect; OTLP/gRPC requires outbound HTTPS:443 from Cloud Run to `telemetry.googleapis.com`  
**Scale/Scope**: One Terraform module update, one IAM module update, one deploy script change, one MCP server OTel file, two new test files

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First | ✅ PASS | All telemetry goes to GCP (Telemetry API). OTel is the GCP-recommended standard. |
| II. Terraform Best Practices | ✅ PASS | API enablement and IAM via Terraform. No click-ops. `disable_on_destroy = false`. |
| III. Simplicity | ✅ PASS | Env-var approach — zero agent source code changes. OTel setup in one dedicated file. |
| IV. TDD (NON-NEGOTIABLE) | ✅ PASS | Tests written first: 2 unit tests for `_build_deploy_config`, 2 contract tests for `otel_setup.py`. RED before implementation. |
| V. Deployability | ✅ PASS | `--enable-telemetry` flag in deploy.yml. Terraform changes in CI validate. |
| VI. Python + Bash | ✅ PASS | Python for `otel_setup.py`; no new Bash scripts. uv for package management. |
| VII. CI & Testing | ✅ PASS | All tests run without GCP credentials. Terraform validate in CI. |

## Project Structure

### Documentation (this feature)

```text
specs/021-agent-observability/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── otel_setup_contract.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code Changes

```text
terraform/modules/observability/main.tf    # + 3 google_project_service resources
terraform/modules/iam/main.tf              # + 3 google_project_iam_member for Agent Identity SA

scripts/deploy_agent.py                    # + --enable-telemetry flag + _build_deploy_config param
.github/workflows/deploy.yml              # + --enable-telemetry to deploy step

pyproject.toml                             # + 3 OTel packages

src/connectors/sharepoint/otel_setup.py   # NEW: configure_otel() function
src/connectors/sharepoint/server.py       # + configure_otel() call on startup

tests/unit/test_deploy_agent.py           # NEW: 2 unit tests for _build_deploy_config
tests/contract/test_sharepoint_otel.py    # NEW: 2 contract tests for otel_setup.py

docs/021-agent-observability.md           # NEW: branch documentation (constitution §VI)
```

## Implementation Phases

### Phase 1 — Foundational: Terraform + IAM (blocking)

Enable APIs and grant IAM before any Python work. Validates independently via `terraform validate`.

**Files**: `terraform/modules/observability/main.tf`, `terraform/modules/iam/main.tf`

### Phase 2 — User Story 1: Deploy script + deploy.yml (TDD)

TDD RED→GREEN for `_build_deploy_config` env var wiring.  
**Files**: `tests/unit/test_deploy_agent.py`, `scripts/deploy_agent.py`, `.github/workflows/deploy.yml`

### Phase 3 — User Story 2: MCP server OTel (TDD)

TDD RED→GREEN for `configure_otel` in the SharePoint connector.  
**Files**: `tests/contract/test_sharepoint_otel.py`, `src/connectors/sharepoint/otel_setup.py`, `src/connectors/sharepoint/server.py`

### Phase 4 — Polish

pyproject.toml packages, docs, lint, CI push.  
**Files**: `pyproject.toml`, `docs/021-agent-observability.md`, `docs/technical-overview/`
