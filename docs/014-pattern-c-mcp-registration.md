# Branch: 014-pattern-c-mcp-registration

## What this branch introduces and why

This branch registers the Pattern C Cloud Run MCP server in **Agent Registry** (Public Preview),
GCP's centralised catalog for MCP servers, tools, and agents within a project.

Agents deployed to Agent Runtime are auto-registered in Agent Registry. Our Pattern C MCP server
running on Cloud Run is **not** auto-registered and needs an explicit registration step. Without
it, the MCP server is invisible to Agent Registry tooling — orchestrator agents cannot discover it
dynamically, and it cannot appear in Agent Observability topology maps.

The work was scoped from [`specs/012-agent-platform-assessment/research.md §R4`](../specs/012-agent-platform-assessment/research.md)
and tracked as tracked design item #35.

---

## Architecture before and after

### Before: MCP server not visible in Agent Registry

```mermaid
flowchart TD
    subgraph "Deploy pipeline"
        TF[terraform apply] --> CR[Cloud Run MCP server]
        SDK[deploy_agent.py] --> AE[Agent Runtime]
        DE[register_agent.py] --> GE[Gemini Enterprise]
    end

    subgraph "Agent Registry"
        AR_AE[Agent Runtime agents\nauto-registered ✓]
        AR_CR[Cloud Run MCP server\nnot registered ✗]
    end

    AE --> AR_AE
    CR -.->|not visible| AR_CR
```

### After: MCP server registered on every deploy

```mermaid
flowchart TD
    subgraph "Deploy pipeline"
        TF[terraform apply] --> CR[Cloud Run MCP server]
        SDK[deploy_agent.py] --> AE[Agent Runtime]
        DE[register_agent.py] --> GE[Gemini Enterprise]
        REG[register_mcp_server.py] --> AR_CR
    end

    subgraph "Agent Registry"
        AR_AE[Agent Runtime agents\nauto-registered ✓]
        AR_CR[Cloud Run MCP server\nregistered ✓]
    end

    AE --> AR_AE
    CR --> REG
```

The `register-mcp-server` job in `deploy.yml` runs after `deploy-infra` and calls
`scripts/register_mcp_server.py` with the Cloud Run URL. It is conditional on
`vars.MCP_SERVER_URL != ''` so it skips gracefully in environments where the Pattern C
module is not yet activated.

---

## Files changed

| File | Change | Why |
|------|--------|-----|
| `scripts/register_mcp_server.py` | **New** | Registration script for Agent Registry |
| `tests/contract/test_mcp_server_registration_api.py` | **New** | TDD contract test (16 tests) |
| `terraform/environments/dev/main.tf` | Added `google_project_service "agent_registry"` | Enable API in dev |
| `terraform/environments/staging/main.tf` | Added `google_project_service "agent_registry"` | Enable API in staging |
| `terraform/modules/iam/main.tf` | Added `google_project_iam_member "ci_agent_registry_editor"` | Grant CI pipeline `roles/agentregistry.editor` |
| `.github/workflows/deploy.yml` | Added `register-mcp-server` job | Wire registration into deploy pipeline |
| `specs/014-pattern-c-mcp-registration/` | New spec directory (plan, spec, research, etc.) | Planning artefacts |
| `docs/technical-overview/03-pattern-c-mcp.md` | Added Agent Registry section | Updated to reflect registration |
| `docs/technical-overview/07-cicd-guardrails.md` | Updated deploy pipeline diagram | Added register-mcp-server to pipeline |

---

## Key design decisions

### Agent Registry API: `v1alpha` REST directly via `httpx`

No client library is available for Agent Registry yet (Public Preview). The script calls the
REST API directly, following the same pattern as `register_agent.py` (Discovery Engine API).
The `v1alpha` version string is pinned with an inline comment; when the API graduates to `v1` a
one-line update is all that is needed.

### `mcpServerSpec: {type: "NO_SPEC"}`

Phase 1 ships without tool-spec introspection. The server is registered with its endpoint URL
only. A follow-on feature can add `TOOL_SPEC` content (the `tools/list` JSON) for richer
discovery.

### Conditional `register-mcp-server` job

The Pattern C Terraform module is currently commented out in dev/staging (it requires a
container image to exist first). The deploy job uses `if: vars.MCP_SERVER_URL != ''` so it
silently skips in environments where the MCP server is not yet deployed — the same pattern as
the existing `register-agent` job's `if: vars.GEMINI_APP_ID != ''`.

### Configurable location parameter

`scripts/register_mcp_server.py` defaults `--location` to `global`, while `.github/workflows/deploy.yml` defaults `vars.AGENT_REGISTRY_LOCATION` to `australia-southeast1` (matching the repo's primary deployment region). Override `vars.AGENT_REGISTRY_LOCATION` to target any supported single region or `global` as required by your architecture and risk assessment.

---

## Verification steps

### 1. Run the contract tests

```bash
uv run pytest tests/contract/test_mcp_server_registration_api.py -v
```

Expected: 16 tests pass.

### 2. Check the script help text

```bash
uv run python scripts/register_mcp_server.py --help
```

Expected: exits 0 and shows `--project-id`, `--location`, `--mcp-server-url`,
`--display-name`, `--description`.

### 3. Run ruff

```bash
uv run ruff check scripts/register_mcp_server.py && uv run ruff format --check scripts/register_mcp_server.py
```

Expected: clean output.

### 4. Validate Terraform

```bash
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/staging validate
terraform -chdir=terraform/modules/iam validate
```

Expected: `Success! The configuration is valid.` for all three.

### 5. Verify deploy.yml YAML

```bash
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/deploy.yml'))" && echo "valid"
```

Expected: `valid`.

### 6. Confirm register-mcp-server job is conditional

```bash
grep -A2 "register-mcp-server:" .github/workflows/deploy.yml
```

Expected output includes `if: vars.MCP_SERVER_URL != ''`.
