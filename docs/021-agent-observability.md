# Agent observability: OpenTelemetry integration

Branch `021-agent-observability` wires OpenTelemetry instrumentation into the platform so that deployed ADK agents and the FastMCP SharePoint connector emit traces to the GCP Telemetry API. This populates the Agent Observability suite — topology view, trace explorer, model metrics, and tool call spans — without requiring changes to agent source code.

## What this branch introduces

- Three GCP APIs enabled via Terraform (`telemetry.googleapis.com`, `cloudtrace.googleapis.com`, `monitoring.googleapis.com`)
- IAM grants for the Agent Identity service account to write traces, logs, and metrics
- `--enable-telemetry` flag on `scripts/deploy_agent.py` that injects three OTel environment variables into the Agent Runtime deploy config
- `deploy.yml` updated to pass `--enable-telemetry` to all agent deployments
- `src/connectors/sharepoint/otel_setup.py` — OTLP/gRPC span exporter configured with ADC credentials for the SharePoint MCP server
- OTel packages added to root and connector `pyproject.toml` files

## Architecture

### Before this branch

Agents emitted structured logs to Cloud Logging via the existing log sink. No trace data reached Cloud Trace or the Telemetry API. The Agent Observability topology and traces views were empty.

```mermaid
flowchart TD
    User([User]) --> GE[Gemini Enterprise]
    GE --> AR[Agent Runtime\nReasoningEngine]
    AR --> MCP[SharePoint MCP Server\nCloud Run]
    AR --> CL[Cloud Logging\nLog sink only]
    style CL fill:#f5f5f5,stroke:#bbb
```

### After this branch

Agent Runtime activates its built-in OTel exporter via environment variables, sending spans to the Telemetry API. The SharePoint MCP server exports its own spans, enabling end-to-end distributed traces. Cloud Trace, Cloud Monitoring, and the Agent Observability UI all receive data.

```mermaid
flowchart TD
    User([User]) --> GE[Gemini Enterprise]
    GE --> AR[Agent Runtime\nReasoningEngine]
    AR -->|OTLP traces| TA[Telemetry API\ntelemetry.googleapis.com]
    AR --> MCP[SharePoint MCP Server\nCloud Run]
    MCP -->|OTLP traces| TA
    TA --> CT[Cloud Trace\nTrace UI]
    TA --> CM[Cloud Monitoring\nMetrics]
    TA --> AO[Agent Observability\nTopology · Traces · Models · Tools]
    AR --> CL[Cloud Logging]
    MCP --> CL
```

### OTel env vars injected at deploy time

When `--enable-telemetry` is passed to `deploy_agent.py`, the Agent Runtime deploy config receives:

| Variable | Value | Purpose |
|----------|-------|---------|
| `GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY` | `true` | Activates the built-in OTel exporter |
| `OTEL_SEMCONV_STABILITY_OPT_IN` | `gen_ai_latest_experimental` | Latest GenAI semantic conventions |
| `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT` | `EVENT_ONLY` | Captures LLM content as OTel events, not attributes |

### IAM grants for the Agent Identity service account

The Agent Identity SA (`service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com`) is the runtime identity for all Agent Runtime code. This branch grants it three roles:

```mermaid
graph LR
    AgentID["Agent Identity SA\nservice-PROJECT_NUMBER@\ngcp-sa-aiplatform-re.iam.gserviceaccount.com"]
    AgentID --> TW["roles/telemetry.tracesWriter\nWrite OTLP spans"]
    AgentID --> LW["roles/logging.logWriter\nWrite structured logs"]
    AgentID --> MW["roles/monitoring.metricWriter\nWrite OTel metrics"]
```

## Files changed

| File | Change |
|------|--------|
| `terraform/modules/observability/main.tf` | Added `google_project_service` for `telemetry.googleapis.com`, `cloudtrace.googleapis.com`, `monitoring.googleapis.com` |
| `terraform/modules/iam/main.tf` | Added `data "google_project"` data source; added three `google_project_iam_member` resources for the Agent Identity SA |
| `scripts/deploy_agent.py` | Added `enable_telemetry: bool = False` parameter to `_build_deploy_config()` and `deploy_agent()`; added `--enable-telemetry` argparse flag |
| `.github/workflows/deploy.yml` | Added `--enable-telemetry` to the `Deploy agent` step |
| `pyproject.toml` | Added `opentelemetry-instrumentation-google-genai>=0.4b0`, `opentelemetry-exporter-otlp-proto-grpc>=1.0`, `opentelemetry-sdk>=1.27` |
| `src/connectors/sharepoint/pyproject.toml` | Added `opentelemetry-exporter-otlp-proto-grpc>=1.0`, `opentelemetry-sdk>=1.27` (Cloud Run runtime deps) |
| `src/connectors/sharepoint/otel_setup.py` | **New file** — `configure_otel(service_name)` function configuring OTLP/gRPC export to the Telemetry API |
| `src/connectors/sharepoint/server.py` | Added import and call to `configure_otel("sharepoint-mcp-server")` at startup |
| `tests/unit/test_deploy.py` | Added `test_enable_telemetry_adds_env_vars` and `test_disable_telemetry_no_env_vars` |
| `tests/contract/test_sharepoint_otel.py` | **New file** — two contract tests for `configure_otel()` |

## Verifying the changes

### Step 1 — Verify Terraform changes

```bash
terraform -chdir=terraform/modules/observability validate
# Expected: Success! The configuration is valid.

terraform -chdir=terraform/modules/iam validate
# Expected: Success! The configuration is valid.

grep "telemetry\|cloudtrace\|monitoring" terraform/modules/observability/main.tf
# Expected: three google_project_service blocks

grep "tracesWriter\|logWriter\|metricWriter" terraform/modules/iam/main.tf
# Expected: three google_project_iam_member blocks
```

### Step 2 — Verify the deploy script flag

```bash
uv run python scripts/deploy_agent.py --help | grep -A 2 enable-telemetry
# Expected: --enable-telemetry   Enable OpenTelemetry instrumentation for Agent Runtime.
```

### Step 3 — Run unit and contract tests

```bash
uv run pytest tests/unit/test_deploy.py tests/contract/test_sharepoint_otel.py -v
# Expected: 7 tests PASSED
```

### Step 4 — Run full test suite

```bash
uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v
# Expected: all tests PASS, no regressions
```

### Step 5 — Live verification (requires deployed agent)

After `terraform apply` and an agent redeploy:

```bash
# Redeploy with telemetry enabled (deploy.yml does this automatically)
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id PROJECT_ID \
  --region us-central1 \
  --display-name "Foundational Agent" \
  --enable-telemetry

# Check for traces within ~5 minutes
gcloud trace list --project=PROJECT_ID \
  --start-time=$(date -u -d '10 minutes ago' +%Y-%m-%dT%H:%M:%SZ)
```

Navigate to **GCP Console → Gemini Enterprise → Agent Observability → Traces** to confirm traces appear.

## Notes

- `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=EVENT_ONLY` is preferred over `ATTRIBUTES` to reduce payload size and avoid storing potentially sensitive LLM message content in span attribute metadata.
- The Telemetry API endpoint (`https://telemetry.googleapis.com:443/v1/traces`) uses OTLP/gRPC over HTTPS port 443. Ensure Cloud Run egress to this endpoint is not blocked by VPC-SC policy.
- The Agent Observability topology view also requires Agent Registry Binding data from branch `020-agent-registry` (now merged to `main`).
- The `configure_otel()` function degrades gracefully — if ADC credentials are unavailable (local dev without credentials), it logs a warning and the MCP server still starts normally.

## Related

- [Agent Registry integration](020-agent-registry.md) — Agent Registry Binding required for topology view
- [Infrastructure foundations](technical-overview/01-infrastructure.md) — Terraform module overview
- [Security architecture](technical-overview/08-security.md) — Agent Identity IAM
