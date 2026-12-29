# Testing strategy

## What you'll learn

- The four-layer test pyramid and why each layer exists
- What every test file covers, what failures it catches, and whether it needs GCP credentials
- How contract tests differ from integration tests in this project
- The test-to-module coverage matrix

---

## The four-layer pyramid

Most projects have three test layers. AIPatterns has four, because agentic AI systems have a failure mode that traditional software does not: the LLM might produce garbage that passes every structural check. The evaluation layer exists to catch that.

```mermaid
graph TB
    subgraph "Pyramid — fast at bottom, slow at top"
        EVAL["Evaluation (live agent, real LLM)"]
        INT["Integration (multi-module, no GCP)"]
        UNIT["Unit (single function, mocked deps)"]
        CONTRACT["Contract (API shape validation)"]
    end

    CONTRACT --> UNIT --> INT --> EVAL
```

The bottom layers run fast, run everywhere, and catch structural bugs. The top layer runs slow, needs GCP credentials, and catches behavioral bugs. Here is the breakdown:

| Layer | Speed | GCP needed? | What it catches |
|-------|-------|-------------|----------------|
| Contract | Fast (<1s) | No | Malformed API requests, broken URL construction, wrong payload shape |
| Unit | Fast (<1s) | No | Logic errors in criteria evaluation, runner orchestration, auth URL building, deploy helpers |
| Integration | Medium (1-10s) | Terraform CLI only | Wrong agent types, missing tools, broken module imports, invalid HCL |
| Evaluation | Slow (30s+) | Yes (Agent Engine) | Agent produces wrong answers, hallucinations, missing capabilities |

## Contract tests

Contract tests validate that the code produces correctly shaped requests and responses for external APIs -- without calling those APIs. They are the cheapest tests to run and the first line of defence against integration breakage.

### tests/contract/test_registration_api.py

This file validates the Discovery Engine agent registration API contract. It tests a local `build_registration_payload()` function and a `build_registration_url()` function:

**What it covers:**
- Minimal payload has `displayName`, `description`, and `adk_agent_definition` with the correct `reasoning_engine` path format
- Optional `icon` field appears only when `icon_uri` is provided
- Optional `authorization_config` appears only when both `auth_id` and `project_number` are provided
- The full payload round-trips through `json.dumps` / `json.loads` without data loss
- The `reasoning_engine` path follows the exact format `projects/{project}/locations/{location}/reasoningEngines/{id}`
- Registration URL includes the right Discovery Engine path segments (`/collections/default_collection/engines/{app}/assistants/default_assistant/agents`)
- Regional endpoints (global, us) produce the correct URL prefix

**What failures it catches:** If someone changes the registration payload structure or URL format, these tests break immediately -- before anyone tries to call the live API and gets a cryptic 400 error.

**GCP credentials needed:** No.

### tests/contract/test_register_binding.py

This file validates the Agent Registry Binding creation API contract (added in branch `020-agent-registry`):

**What it covers:**
- `POST /v1/{parent}/bindings` payload has the correct `sourceIdentifier` (agent URN) and `targetIdentifier` (MCP server URN) fields
- A 409 Conflict response is handled gracefully — the script exits 0 without re-raising
- Missing required arguments cause argparse to exit non-zero with a descriptive error

**What failures it catches:** Changes to the Agent Registry Binding API payload shape, or regressions in the 409 idempotency handling, before anyone tries a live API call.

**GCP credentials needed:** No.

### tests/contract/test_sharepoint_otel.py

This file validates the OpenTelemetry setup for the SharePoint MCP server (added in branch `021-agent-observability`):

**What it covers:**
- `configure_otel(service_name)` creates an OTLP/gRPC exporter pointed at `telemetry.googleapis.com:443`
- The exporter is configured with Application Default Credentials (not a bare insecure channel)
- Calling `configure_otel` twice does not raise (idempotent setup)

**What failures it catches:** OTLP endpoint misconfiguration, credential wiring errors, or import-time failures in the OTel setup module.

**GCP credentials needed:** No.

### tests/contract/test_model_armor_api.py

This file validates the Model Armor sanitization API contract. It tests local builder functions for prompt and response sanitization requests, plus a parser for sanitization results:

**What it covers:**
- `SanitizeUserPromptRequest` has the correct template path and prompt text
- `SanitizeModelResponse` request has the correct response text field
- Parsing a `MATCH_FOUND` response correctly sets `matched: True` and extracts filter names
- Parsing a `NO_MATCH_FOUND` response correctly sets `matched: False`
- Empty responses are handled gracefully

**What failures it catches:** Changes to the Model Armor API response format, or bugs in how we parse filter results.

**GCP credentials needed:** No.

### tests/contract/test_deploy_config.py

Validates the Agent Engine deployment configuration structure built by `scripts/deploy_agent.py`:

**What it covers:**
- Deploy config contains required keys (`display_name`, `spec`, `description`)
- `spec.structValue` contains `agentFramework` and `agentRuntimeConfig`
- OTel env vars appear in `env_variables` when `--enable-telemetry` is set

**What failures it catches:** Breaking changes to the Agent Engine deploy config shape that would cause `reasoningEngines.create` to reject the payload.

**GCP credentials needed:** No.

### tests/contract/test_mcp_server_registration_api.py

Validates the MCP server registration API contract used by `scripts/register_mcp_server.py`:

**What it covers:**
- Registration payload has the correct structure for the Agent Registry API
- Tool names and endpoint URLs are serialised in the expected fields
- Deregistration request targets the correct resource path

**What failures it catches:** Changes to the Agent Registry MCP server registration API shape that would silently produce malformed registration calls.

**GCP credentials needed:** No.

### tests/contract/test_platform_eval.py

Validates the platform evaluation API contract used by `src/evaluation/platform_eval`:

**What it covers:**
- Evaluation request payload has the correct structure
- Response parsing correctly extracts metrics from the platform eval response shape

**What failures it catches:** Breaking changes to the Vertex AI platform evaluation API that would cause evaluation runs to fail or produce silently wrong results.

**GCP credentials needed:** No.

## Unit tests

Unit tests exercise individual functions with mocked dependencies. They are the workhorse layer -- fast, deterministic, and easy to debug when they fail.

### tests/unit/test_criteria.py

Tests the `evaluate_response()` function from `src/evaluation/criteria.py`:

**What it covers:**
- `contains` criteria: case-insensitive matching, missing keywords detected
- `not_contains` criteria: unexpected keywords flagged
- `regex` criteria: pattern matching and non-matching
- `min_length` criteria: short responses caught
- Empty criteria returns pass with "No criteria specified"
- Multiple criteria compose correctly -- partial failures report all failed criteria

**What failures it catches:** If someone adds a new criteria type but does not handle it, or if the case-insensitive matching breaks, or if multiple failures stop composing properly.

**GCP credentials needed:** No.

### tests/unit/test_runner.py

Tests the `run_evaluation()` and `print_results()` functions from `src/evaluation/runner.py`:

**What it covers:**
- `load_test_cases()` reads real YAML from `src/evaluation/test_cases/foundational.yaml` and returns correctly shaped dicts
- `run_evaluation()` with a passing mock query function returns results for every test case
- `run_evaluation()` handles exceptions from the query function gracefully (marks the test as failed with the error message)
- `run_evaluation()` with no criteria on a test case passes by default
- `print_results()` returns `True` when all pass, `False` when any fail, and prints the correct summary counts

**What failures it catches:** Broken YAML parsing, swallowed exceptions from the agent query function, incorrect pass/fail counting.

**GCP credentials needed:** No.

### tests/unit/test_auth.py

Tests the `build_registration_url()` function from `src/agent_registration/auth.py`:

**What it covers:**
- Global endpoint URL starts with `https://global-discoveryengine.googleapis.com`
- Regional endpoints (us, eu) produce the correct prefix
- URL contains all required path segments: `/projects/`, `/locations/global/`, `/collections/default_collection/`, `/engines/`, `/assistants/default_assistant/agents`

**What failures it catches:** Broken URL construction that would cause 404s when registering agents.

**GCP credentials needed:** No.

### tests/unit/test_integrations_auth.py

Tests all key paths in `src/integrations/auth` — the shared OIDC verification module used by both Generic UI and Headless integrations (added in PR #57):

**What it covers:**
- `AUTH_DISABLED=1` returns the dev sentinel without calling `verify_oauth2_token`
- Missing `Bearer` prefix raises 401 with "Missing Bearer token" detail
- Token shorter than 20 characters raises 401 with "Invalid token" detail
- Valid token with `AUTH_AUDIENCE` set calls `verify_oauth2_token` with the correct `audience` kwarg
- When `AUTH_AUDIENCE` and `CLOUD_RUN_SERVICE_URL` are both unset, `verify_oauth2_token` is called without an `audience` kwarg
- `verify_oauth2_token` raising `ValueError` → 401 with "Token verification failed" detail
- `verify_service_token` is a stable alias for `verify_google_id_token`
- `validate_token` returns `True` when `AUTH_DISABLED=1`
- `validate_token` returns `True` when verification succeeds (happy path)
- `validate_token` returns `False` when verification fails — never raises

**What failures it catches:** Regressions in the shared auth module that would silently break token verification across both integration patterns.

**GCP credentials needed:** No (google-auth is mocked throughout).

### tests/unit/test_deploy.py — OTel flag tests

Tests the `--enable-telemetry` flag added to `scripts/deploy_agent.py` in branch `021-agent-observability`:

**What it covers:**
- When `enable_telemetry=True`, the deploy config's `env_variables` contains all three OTel keys (`GOOGLE_CLOUD_AGENT_ENGINE_ENABLE_TELEMETRY`, `OTEL_SEMCONV_STABILITY_OPT_IN`, `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT`) with the correct values
- When `enable_telemetry=False` (default), no OTel keys appear in `env_variables`

**What failures it catches:** If someone changes the OTel env var names or values, or if the flag wiring breaks, agents silently lose observability on the next deploy.

**GCP credentials needed:** No.

### tests/unit/test_deploy.py — requirements export tests

Tests the `export_requirements()` function from `scripts/deploy_agent.py`:

**What it covers:**
- On success (`returncode=0`), creates a requirements file containing the `uv export` output
- On failure (`returncode=1`), creates an empty requirements file (so downstream code does not crash on a missing file)

Both tests use `unittest.mock.patch` to mock `subprocess.run`, so no actual `uv` invocation happens.

**What failures it catches:** Broken requirements export that would cause agent deployment to fail because of missing dependencies.

**GCP credentials needed:** No.

## Integration tests

Integration tests exercise multiple modules working together. They import real code, instantiate real ADK objects, and validate structural properties -- but they do not call live GCP services.

### tests/integration/test_pattern_verifier.py

Tests the AST-scanning logic from the pattern verifier guardrail:

**What it covers:**
- Approved models (`gemini-3.8-flash`) produce no errors
- Unapproved models (`gemini-1.5-pro`) are caught with model name and line number
- Mixed approved/unapproved code catches only the unapproved ones
- Non-gemini strings are ignored
- Empty source produces no errors

**What failures it catches:** Regressions in the approved model list, or bugs in the AST walking logic.

**GCP credentials needed:** No.

### tests/integration/test_workflows.py

This is the big one. It tests all five workflow templates by importing them and inspecting the agent graph:

**Sequential workflow** (`src/workflows/sequential/agent.py`):
- Root agent is a `SequentialAgent`
- Sub-agents are in the expected order (`["summarizer", "action_planner"]`)
- Every sub-agent has an `output_key`
- Later sub-agents reference earlier agents' output keys in their instructions (via `{key}` placeholders)

**Parallel workflow** (`src/workflows/parallel/agent.py`):
- Contains at least one `ParallelAgent` stage
- Parallel sub-agents have unique `output_key` values (at least 3)
- The aggregator agent references every parallel output key

**Loop workflow** (`src/workflows/loop/agent.py`):
- Root agent is a `LoopAgent` with `max_iterations == 5`
- At least one sub-agent has the `exit_loop` tool

**Multi-agent A2A workflow** (`src/workflows/multi_agent/agent.py`):
- Root agent is an `LlmAgent` with a description (required for A2A agent cards)
- A2A app object is created (if extras are installed)
- Expert agent has the expected name

**MCP workflow** (`src/workflows/mcp/agent.py`):
- Root agent is an `LlmAgent`
- Tools include an `McpToolset`
- The toolset uses `SseConnectionParams`

**What failures it catches:** Wrong agent types, missing sub-agents, broken output_key chains, missing tools, incorrect wiring between stages.

**GCP credentials needed:** No (imports ADK classes but does not call any APIs).

### tests/integration/test_terraform_validate.py

Tests that Terraform modules are syntactically valid:

**What it covers:**
- Each of the 11 modules (`networking`, `iam`, `artifact-registry`, `cloud-dns`, `observability`, `pattern-b-agent-engine`, `pattern-c-external`, `model-armor`, `kms`, `vpc-sc`, `secure-web-proxy`) passes `terraform validate`
- The dev environment root module validates
- Every module that references `var.something` has variable definitions
- The default region in `tfvars.example` is `us-central1`

**What failures it catches:** Broken HCL syntax, missing variable definitions, invalid provider configuration.

**GCP credentials needed:** No, but requires the `terraform` CLI to be installed. Tests are skipped if it is not present.

### tests/integration/test_sandbox_gateway.py

Tests the Agent Gateway YAML file structure (added in branch `019-agent-gateway`):

**What it covers:**
- `scripts/agent-gateway/egress-gateway.yaml` and `ingress-gateway.yaml` contain valid YAML with the required `kind` and `metadata.name` fields
- Authorization extension YAMLs reference the correct Model Armor template path format
- Authorization policy YAMLs reference their corresponding extension names
- No required field is missing from any of the six YAML files

**What failures it catches:** A YAML typo or missing field that would cause `gcloud network-services agent-gateways import` to fail — caught without needing a live GCP project.

**GCP credentials needed:** No.

### tests/integration/test_mcp_connector.py

Tests that the SharePoint MCP server module can be imported and has the expected structure:

**What it covers:**
- `src.connectors.sharepoint.server` imports without errors
- The module exposes an `mcp` object with a `name` attribute
- The module exposes `list_sites` and `get_site_content` callable tools

**What failures it catches:** Broken imports, missing tool definitions, import-time exceptions.

**GCP credentials needed:** No.

## Evaluation tests

Evaluation tests validate agent structure and behavior. The structural ones run without GCP; the behavioral ones need a live agent.

### tests/evaluation/test_foundational.py

Tests the foundational archetype agent structure:

**What it covers:**
- `root_agent` exists and is a `SequentialAgent` named `"foundational_agent"`
- Has exactly 1 sub-agent, which is an `LlmAgent`
- Sub-agent uses `gemini-3.8-flash` model
- Sub-agent has an `api_get` tool
- Sub-agent has a non-empty instruction

**What failures it catches:** Wrong agent type, missing tools, incorrect model assignment.

**GCP credentials needed:** No (structural only).

The `tests/evaluation/` directory also contains `test_conversational.py`, `test_drafting.py`, `test_research.py`, and `test_verification.py` -- one for each archetype. They follow the same structural validation pattern.

## Test-to-module coverage matrix

| Module | Contract | Unit | Integration | Evaluation |
|--------|----------|------|-------------|------------|
| `src/agent_registration/auth` | `test_registration_api.py` | `test_auth.py` | -- | -- |
| `src/integrations/auth` | -- | `test_integrations_auth.py` | -- | -- |
| `src/evaluation/criteria` | -- | `test_criteria.py` | -- | -- |
| `src/evaluation/platform_eval` | `test_platform_eval.py` | -- | -- | -- |
| `src/evaluation/runner` | -- | `test_runner.py` | -- | -- |
| `src/archetypes/foundational` | -- | -- | -- | `test_foundational.py` |
| `src/archetypes/*` (other 4) | -- | -- | -- | `test_*.py` (5 files) |
| `src/workflows/sequential` | -- | -- | `test_workflows.py` | -- |
| `src/workflows/parallel` | -- | -- | `test_workflows.py` | -- |
| `src/workflows/loop` | -- | -- | `test_workflows.py` | -- |
| `src/workflows/multi_agent` | -- | -- | `test_workflows.py` | -- |
| `src/workflows/mcp` | -- | -- | `test_workflows.py` | -- |
| `src/connectors/sharepoint` | -- | -- | `test_mcp_connector.py` | -- |
| `scripts/deploy_agent` | `test_deploy_config.py` | `test_deploy.py` | -- | -- |
| `scripts/register_binding` | `test_register_binding.py` | -- | -- | -- |
| `scripts/agent-gateway` | -- | -- | `test_sandbox_gateway.py` | -- |
| `src/integrations/generic_ui` | -- | -- | `test_generic_ui.py` | -- |
| `src/integrations/headless` | -- | -- | `test_headless.py` | -- |
| `src/archetypes/conversational` (sessions) | -- | -- | `test_conversational_session_service.py` | -- |
| `terraform/environments/sandbox` | -- | -- | `test_sandbox_environment.py` | -- |
| `terraform/modules/networking` (Shared VPC) | -- | -- | `test_shared_vpc_placement.py` | -- |
| `terraform/modules/vpc-sc` (SPIFFE) | -- | -- | `test_vpc_sc_spiffe.py` | -- |
| `src/connectors/sharepoint/otel_setup` | `test_sharepoint_otel.py` | -- | -- | -- |
| `.github/actions/guardrails` | -- | -- | `test_pattern_verifier.py` | -- |
| `terraform/modules/*` (11 modules) | -- | -- | `test_terraform_validate.py` | -- |
| Model Armor API | `test_model_armor_api.py` | -- | -- | -- |

## Running the tests

Everything runs through pytest. The CI pipeline runs them all in one shot:

```bash
uv run pytest tests/ -v --tb=short -x
```

The `-x` flag stops on first failure -- useful in CI where you want fast feedback. Locally, you might drop it to see all failures at once.

To run a single layer:

```bash
uv run pytest tests/contract/ -v    # Contract tests only
uv run pytest tests/unit/ -v        # Unit tests only
uv run pytest tests/integration/ -v # Integration tests only
uv run pytest tests/evaluation/ -v  # Evaluation tests only
```

Integration tests that need `terraform` will skip gracefully if it is not installed. Evaluation tests that need live GCP access will fail -- run those only after deploying an agent.

---

## Where to go next

- [CI/CD and guardrails](07-cicd-guardrails.md) explains how these tests fit into the GitHub Actions pipeline
- [Workflow templates](04-workflow-templates.md) covers the five workflow patterns that `test_workflows.py` validates
- [AI archetypes](05-archetypes.md) describes the agents that the evaluation tests check
