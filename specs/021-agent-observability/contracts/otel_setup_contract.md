# Contract: SharePoint MCP Server OTel Setup

**Module**: `src/connectors/sharepoint/otel_setup.py`  
**Tested by**: `tests/contract/test_sharepoint_otel.py`

## Function: `configure_otel`

```python
def configure_otel(service_name: str) -> None
```

### Behavior

1. Calls `google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])` to get ADC credentials
2. Refreshes credentials via `google.auth.transport.requests.Request()`
3. Creates an `OTLPSpanExporter` with:
   - `endpoint = "https://telemetry.googleapis.com:443/v1/traces"`
   - `headers = {"Authorization": f"Bearer {credentials.token}"}`
4. Creates a `TracerProvider` and adds a `BatchSpanProcessor(exporter)`
5. Calls `trace.set_tracer_provider(provider)`
6. Returns `None`

### Error handling

- If `google.auth.exceptions.DefaultCredentialsError` is raised: logs `WARNING: OTel setup skipped — ADC not available` and returns `None` without raising
- Any other exception propagates

### Contract test expectations

**Test 1: `test_configure_otel_sets_tracer_provider`**
- Mock `google.auth.default` to return `(mock_credentials, "test-project")`
- Mock `credentials.refresh` as no-op
- Call `configure_otel("test-service")`
- Assert `OTLPSpanExporter` was instantiated with endpoint `"https://telemetry.googleapis.com:443/v1/traces"`
- Assert `trace.get_tracer_provider()` is not the default `NoOpTracerProvider`

**Test 2: `test_configure_otel_is_noop_without_adc`**
- Mock `google.auth.default` to raise `DefaultCredentialsError`
- Call `configure_otel("test-service")`
- Assert no exception raised
- Assert `OTLPSpanExporter` was NOT instantiated

## Deploy config contract: OTel env vars

**Tested by**: `tests/unit/test_deploy_agent.py`

### `_build_deploy_config` with `enable_telemetry=True`

The returned dict MUST contain `env_variables` with:

```python
{
    "GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY": "true",
    "OTEL_SEMCONV_STABILITY_OPT_IN": "gen_ai_latest_experimental",
    "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "EVENT_ONLY",
}
```

### `_build_deploy_config` with `enable_telemetry=False` (default)

The returned dict MUST NOT contain any of the OTel env var keys in `env_variables`.
If no other env vars are set (no `agent_engine_id`), `env_variables` key may be absent entirely.
