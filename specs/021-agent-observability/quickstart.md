# Quickstart: Agent Observability Verification

**Branch**: `021-agent-observability`  
**Prerequisites**: Issue #49 (Agent Registry) merged ✅; Terraform applied to target project

## Step 1 — Verify Terraform changes

```bash
terraform -chdir=terraform/modules/observability validate
# Expected: Success! The configuration is valid.

terraform -chdir=terraform/environments/dev validate
# Expected: Success! The configuration is valid.

# Confirm the three API enablement resources are present:
grep -A3 "google_project_service" terraform/modules/observability/main.tf
# Expected: telemetry.googleapis.com, cloudtrace.googleapis.com, monitoring.googleapis.com
```

## Step 2 — Verify IAM grants

```bash
grep "tracesWriter\|logWriter\|metricWriter" terraform/modules/iam/main.tf
# Expected: all three roles present with agent_identity_re member
```

## Step 3 — Verify deploy_agent.py --enable-telemetry flag

```bash
uv run python scripts/deploy_agent.py --help | grep -A 2 "enable-telemetry"
# Expected: --enable-telemetry  Enable OpenTelemetry instrumentation for Agent Runtime
```

## Step 4 — Run contract and unit tests (no GCP credentials needed)

```bash
uv run pytest tests/unit/test_deploy_agent.py tests/contract/test_sharepoint_otel.py -v
# Expected: 4 tests PASSED (2 unit, 2 contract)
```

## Step 5 — Verify OTel packages installed

```bash
uv run python -c "import opentelemetry; from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter; print('OTel packages OK')"
# Expected: OTel packages OK
```

## Step 6 — Live verification (requires deployed agent)

After `terraform apply` and agent redeploy with `--enable-telemetry`:

```bash
# Redeploy with telemetry enabled
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id $PROJECT_ID \
  --region australia-southeast1 \
  --display-name "Foundational Agent" \
  --enable-telemetry

# Invoke the agent to generate a trace
# (use the Gemini Enterprise UI or REST API)

# Check for traces in Cloud Trace (within ~5 minutes)
gcloud trace list --project=$PROJECT_ID --start-time=$(date -u -d '10 minutes ago' +%Y-%m-%dT%H:%M:%SZ)
# Expected: traces from the agent visible
```

## Step 7 — Check Agent Observability topology view (manual)

Navigate to: GCP Console → Gemini Enterprise → Agent Observability → Topology  
Expected: Agent node connected to MCP server node (requires both issue #49 Binding and trace data)
