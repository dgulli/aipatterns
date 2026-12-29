# Research: Agent Observability — OpenTelemetry Integration

**Branch**: `021-agent-observability`  
**Date**: 2026-04-25

## Decision 1: Telemetry API vs Cloud Trace API

**Decision**: Enable `telemetry.googleapis.com` as the primary ingest API, plus `cloudtrace.googleapis.com` (UI/read) and `monitoring.googleapis.com` (metrics).

**Rationale**: The Agent Runtime OTel exporter sends traces via OTLP/gRPC to `https://telemetry.googleapis.com:443/v1/traces`. The Cloud Trace API (`cloudtrace.googleapis.com`) provides the Trace UI and read path but is NOT the OTLP ingest endpoint. Both must be enabled, but the critical missing one is `telemetry.googleapis.com`. Without it, OTLP trace data is rejected even if Cloud Trace is enabled.

**Alternatives considered**:
- Cloud Trace API only: Insufficient — doesn't accept OTLP format from the Agent Runtime exporter
- Telemetry API only: Works for trace ingest but Cloud Trace UI won't render the topology correctly

---

## Decision 2: OTel enablement via env vars (not SDK code changes)

**Decision**: Enable OTel instrumentation via three Agent Runtime environment variables set in `deploy_agent.py` — no changes to agent source code (`src/archetypes/`) required.

**Rationale**: The Agent Runtime's built-in OTel exporter activates when `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` is set. This exporter auto-instruments the ADK framework (tool calls, model invocations, session events) using the agent's Agent Identity credentials. This is the GCP-recommended approach — documented as the primary instrumentation path for ADK agents on Agent Runtime.

**The three required env vars**:
- `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY=true` — activates the built-in exporter
- `OTEL_SEMCONV_STABILITY_OPT_IN=gen_ai_latest_experimental` — enables latest GenAI semantic conventions (model name, token counts, tool names as span attributes)
- `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=EVENT_ONLY` — captures LLM message content as OTel events (not attributes), reducing payload size and PII risk

**Alternatives considered**:
- Manual OTel SDK setup in agent code: Works but requires modifying every archetype; env-var approach is zero-touch for existing agents
- `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=ATTRIBUTES`: Captures content in span attributes — rejected because it puts potentially large PII-containing messages in trace metadata

---

## Decision 3: Agent Identity SA IAM grant pattern

**Decision**: Grant telemetry roles to the Agent Identity SA (`service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) via `google_project_iam_member` using a `data.google_project` data source for the project number.

**Rationale**: Agent Identity is a Google-managed SA (not created by our IAM module). The SA email pattern is deterministic based on the project number. We cannot use `google_service_account` resource since we don't own it. The correct approach is `google_project_iam_member` with the known email pattern. The data source `data.google_project.project.number` is already available in the IAM module scope.

**IAM roles required**:
- `roles/telemetry.tracesWriter` — write OTLP trace data to the Telemetry API
- `roles/logging.logWriter` — write structured logs (ADK structured logging for session events)
- `roles/monitoring.metricWriter` — write OTel metrics (model token counts, latency histograms)

**Alternatives considered**:
- Grant to `aiplatform.googleapis.com` service agent: The service agent handles infrastructure operations, not agent-level telemetry. The Agent Identity SA is the runtime identity for agent code.
- Using a binding at the resource level: IAM roles for telemetry writing must be project-level.

---

## Decision 4: `--enable-telemetry` flag (not always-on)

**Decision**: Add `--enable-telemetry` flag to `deploy_agent.py` (default `False`) and pass it unconditionally in `deploy.yml`.

**Rationale**: A flag gives developers control when deploying locally (avoids unexpected telemetry from dev deployments without credentials). In CI/CD (`deploy.yml`) it's always enabled. This follows the pattern of existing optional features like `--network-attachment`.

**Alternatives considered**:
- Always-on via env var in config: Simpler, but less flexible for local development where ADC may not have `telemetry.tracesWriter`
- Environment variable at CI level: Would require a separate CI secret; the flag approach is explicit in the deploy config

---

## Decision 5: FastMCP OTel setup approach

**Decision**: Create `src/connectors/sharepoint/otel_setup.py` with `configure_otel(service_name)` using OTLP/gRPC exporter with ADC bearer token auth. Call it at module level in `server.py`.

**Rationale**: Remote Google MCP servers auto-generate spans when W3C `traceparent` headers are forwarded. Self-hosted FastMCP servers (like our SharePoint connector) need explicit OTel setup. The OTLP/gRPC exporter is the canonical way to send to `telemetry.googleapis.com`. ADC (`google.auth.default`) is already used in other parts of this codebase.

**W3C traceparent propagation**: The OTel SDK's `B3Propagator` / `TraceContextTextMapPropagator` handles header extraction automatically once the provider is configured. FastMCP passes HTTP headers through to the tool execution context.

**Graceful degradation**: `configure_otel` catches `google.auth.exceptions.DefaultCredentialsError` and logs a warning + returns without raising, so the MCP server still starts in environments without ADC (local dev without credentials).

**Alternatives considered**:
- HTTP exporter (REST): Works but gRPC is preferred for `telemetry.googleapis.com` — better performance, native streaming
- Inline setup in `server.py`: Rejected — separating into `otel_setup.py` keeps `server.py` focused on MCP tools and makes OTel testable in isolation

---

## Decision 6: OTel package selection

**Decision**: Add three packages to `pyproject.toml`:
- `opentelemetry-instrumentation-google-genai>=0.4b0` — auto-instruments `google-generativeai` calls (model name, token counts)
- `opentelemetry-exporter-otlp-proto-grpc>=1.0` — OTLP/gRPC exporter for `otel_setup.py`
- `opentelemetry-sdk>=1.27` — base SDK (TracerProvider, BatchSpanProcessor)

**Rationale**: The `opentelemetry-instrumentation-google-genai` package auto-instruments Gemini API calls, which complements the Agent Runtime built-in telemetry. The gRPC exporter is more efficient than the HTTP exporter for high-volume span export. The SDK version `>=1.27` aligns with the `gen_ai_latest_experimental` semantic convention stability.

**Note**: These packages are for:
1. Local dev testing of MCP server spans
2. The `otel_setup.py` module in the SharePoint connector
The Agent Runtime's built-in exporter does NOT require these packages in the agent source — it's part of the runtime environment.

**Alternatives considered**:
- `opentelemetry-exporter-gcp-trace`: Wrapper package for Cloud Trace — rejected because it uses the Cloud Trace gRPC API, not the Telemetry API OTLP endpoint. The Telemetry API endpoint is preferred.

---

## Decision 7: TDD approach for deploy_agent.py

**Decision**: Write unit tests in `tests/unit/test_deploy_agent.py` for the `_build_deploy_config` function — verify that `--enable-telemetry` adds the correct env vars to the returned config dict.

**Rationale**: `_build_deploy_config` is a pure function that returns a dict. It's easily testable without any GCP credentials or network calls. The constitution (§IV) requires TDD; this is the meaningful boundary to test.

**Tests to write (RED before implementation)**:
1. `test_enable_telemetry_adds_env_vars` — call `_build_deploy_config` with `enable_telemetry=True`, assert all three OTel env vars present
2. `test_disable_telemetry_no_env_vars` — call with `enable_telemetry=False`, assert OTel env vars absent from `env_variables`

**Alternatives considered**:
- Testing the full `deploy_agent()` function: Requires mocking the Vertex AI client — too much mock complexity for what is just env var wiring
