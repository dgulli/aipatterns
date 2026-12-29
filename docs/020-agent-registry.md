# Branch: 020-agent-registry

## What this branch introduces and why

This branch wires Agent Registry auto-registration for Vertex AI Reasoning Engine deployments
and introduces an explicit **Binding** resource that formally connects the foundational agent
(source) to the Pattern C MCP server (target).

Two things become possible once both are in place:

- **Agent Gateway governance** (issue #48) — Agent Gateway can enforce egress policy only when
  a Binding declares which MCP servers an agent is allowed to call.
- **Agent Observability topology view** (issue #50) — the topology graph requires both parties
  to be registered and linked by a Binding.

**Auto-registration** of Reasoning Engines is triggered simply by enabling the
`agentregistry.googleapis.com` API in the project. No additional SDK calls are required.

**Binding creation** requires a writable resource (`roles/agentregistry.admin`). The CI
pipeline SA was previously granted only `roles/agentregistry.editor`, which does not cover
Binding CRUD. This branch upgrades that role and adds `scripts/register_binding.py` and a
matching `create-binding` job in `deploy.yml`.

Design reference #49.

> **Update (2026-12):** Agent Registry reached **`v1` GA** in June 2026 (`agentregistry.googleapis.com/v1`), with GA `gcloud agent-registry` commands, Terraform support, Cloud Run `--functional-type=mcp-server` auto-registration, and confirmed support for `australia-southeast1`/`australia-southeast2`. `scripts/register_mcp_server.py` and `scripts/register_binding.py` have been updated to `/v1/`. The historical notes below record the original April 2026 `v1alpha` rollout.

---

## Architecture before and after

### Before: agent and MCP server unlinked in Agent Registry

```mermaid
flowchart TD
    subgraph "Deploy pipeline"
        TF[terraform apply] --> AE[Reasoning Engine]
        TF --> CR[Cloud Run MCP server]
        DE[register_agent.py] --> GE[Gemini Enterprise]
        REG[register_mcp_server.py] --> AR_MCP
    end

    subgraph "Agent Registry"
        AR_AE[Agent Runtime agent\nauto-registered — API not yet enabled]
        AR_MCP[McpServer resource\nalready registered]
    end

    AE -.->|API not enabled| AR_AE
```

### After: agent auto-registered; Binding declares relationship

```mermaid
flowchart TD
    subgraph "Deploy pipeline"
        TF[terraform apply\n+ agentregistry API] --> AE[Reasoning Engine]
        TF --> CR[Cloud Run MCP server]
        DE[register_agent.py] --> GE[Gemini Enterprise]
        REG[register_mcp_server.py] --> AR_MCP
        BIND[register_binding.py] --> AR_BIND
    end

    subgraph "Agent Registry"
        AR_AE[Agent — auto-registered\nwith SPIFFE principal]
        AR_MCP[McpServer resource\nalready registered]
        AR_BIND[Binding\nagent → MCP server]
    end

    AE -->|API enabled| AR_AE
    AR_AE --> AR_BIND
    AR_MCP --> AR_BIND
```

The `create-binding` job runs after both `deploy-agent` and `register-mcp-server` and is gated
on `vars.MCP_SERVER_URL != '' && vars.MCP_SERVER_URN != ''`. Environments that have not yet
activated Pattern C skip it silently.

---

## Files changed

| File | Change | Why |
|------|--------|-----|
| `terraform/modules/iam/main.tf` | Added `google_project_service` for `agentregistry.googleapis.com`; upgraded `ci_agent_registry_editor` → `ci_agent_registry_admin` (`roles/agentregistry.admin`) | Enable auto-registration; grant Binding CRUD to CI SA |
| `scripts/register_binding.py` | **New** — creates Agent Registry Binding via REST API v1alpha | Declare agent → MCP server relationship |
| `tests/contract/test_register_binding.py` | **New** — 3 contract tests for binding API call shape | TDD validation without live GCP |
| `.github/workflows/deploy.yml` | Added `create-binding` job | Wire binding creation into deploy pipeline |
| `specs/020-agent-registry/` | New spec directory: `spec.md`, `plan.md`, `research.md`, `quickstart.md`, `tasks.md`, `contracts/binding_contract.md` | Planning and contract artefacts |

---

## Key design decisions

### Auto-registration via API enablement

Enabling `agentregistry.googleapis.com` is sufficient to have Vertex AI Agent Runtime
(Reasoning Engine) deployments automatically ingested by Agent Registry. The resource appears
with a URN of the form:

```
urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER:locations:REGION:reasoningEngines:AGENT_ID
```

No additional SDK calls or Terraform resources are needed beyond the `google_project_service`
block. The `disable_on_destroy = false` flag ensures that disabling the API is a deliberate
manual action and is not triggered by a `terraform destroy` in a single environment.

### IAM role upgrade: editor → admin

`roles/agentregistry.editor` grants read/write access to McpServer and Agent resources but
does **not** grant `agentregistry.bindings.create`. The Binding resource requires
`roles/agentregistry.admin`. The CI pipeline SA is upgraded to `admin` in this branch. This
is the minimum role that covers the full Agent Registry surface required by the pipeline.

### Binding script: REST v1alpha via `httpx`

No client library is available for Agent Registry (Public Preview). `register_binding.py`
calls the REST endpoint directly using `httpx`, following the same pattern as
`register_mcp_server.py`. The v1alpha version string is pinned as a module-level constant:

```python
_BINDING_API = "https://agentregistry.googleapis.com/v1alpha/projects/{project}/locations/{location}/bindings"
```

When the API graduates to `v1`, a one-line change is all that is required.

### Idempotent 409 handling

If the binding already exists (409 Conflict), the script logs the condition and returns `{}`
without raising an error. This makes re-runs of `deploy.yml` safe — subsequent pipeline runs
do not fail because a binding from a previous run is already present.

### `create-binding` job gate conditions

The job requires two GitHub Actions variables to be set:

- `vars.MCP_SERVER_URL` — confirms the MCP server is deployed (gate carried over from
  `register-mcp-server`)
- `vars.MCP_SERVER_URN` — the Agent Registry URN (`urn:mcp:...`) assigned when the MCP server
  was first registered

The URN is not available until after the first successful `register-mcp-server` run. Retrieve
it with:

```bash
gcloud alpha agent-registry mcp-servers list \
  --project=PROJECT_ID \
  --location=REGION
```

Then set `vars.MCP_SERVER_URN` in the GitHub Actions environment before the next deploy.

### Agent URN construction in CI

The `create-binding` job constructs the agent URN at runtime from the Reasoning Engine
resource name emitted by `deploy-agent`:

```bash
PROJECT_NUMBER=$(gcloud projects describe ${{ env.PROJECT_ID }} --format="value(projectNumber)")
AGENT_ID=$(echo "$RESOURCE_NAME" | grep -oP 'reasoningEngines/\K.*')
AGENT_URN="urn:agent:projects-${PROJECT_NUMBER}:projects:${PROJECT_NUMBER}:locations:${{ env.REGION }}:reasoningEngines:${AGENT_ID}"
```

This avoids storing the URN as a separate variable and keeps the binding creation fully
dynamic across environments.

---

## Binding API contract

The script calls `POST /v1alpha/{parent}/bindings` with the following payload:

```json
{
  "displayName": "Foundational Agent → Pattern C MCP Server",
  "description": "Agent → MCP server binding: Foundational Agent → Pattern C MCP Server",
  "sourceIdentifier": "urn:agent:projects-PROJECT_NUMBER:projects:PROJECT_NUMBER:locations:REGION:reasoningEngines:AGENT_ID",
  "targetIdentifier": "urn:mcp:googleapis.com:PROJECT_ID:aipatterns-mcp-server"
}
```

Required headers:

| Header | Value |
|--------|-------|
| `Authorization` | `Bearer {token}` |
| `Content-Type` | `application/json` |
| `X-Goog-User-Project` | `{project_id}` |

A 201 response confirms creation. A 409 is handled as idempotent. All other non-2xx responses
cause the script to exit non-zero, which fails the CI job and surfaces the error in the
pipeline.

Full contract: [`specs/020-agent-registry/contracts/binding_contract.md`](../specs/020-agent-registry/contracts/binding_contract.md)

---

## Verification steps

### 1. Validate Terraform

```bash
terraform -chdir=terraform/modules/iam validate
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/staging validate
```

Expected: `Success! The configuration is valid.` for each command.

### 2. Run the contract tests

```bash
uv run pytest tests/contract/test_register_binding.py -v
```

Expected: 3 tests pass. No live GCP credentials required.

### 3. Check the script help text

```bash
uv run python scripts/register_binding.py --help
```

Expected: exits 0 and shows `--project-id`, `--location`, `--agent-urn`, `--mcp-server-urn`,
`--display-name`, `--description`.

### 4. Verify agent auto-registration (after `terraform apply`)

```bash
gcloud alpha agent-registry agents list \
  --project=my-gcp-project \
  --location=us-central1
```

Expected: the deployed Reasoning Engine appears within 5 minutes of API enablement.

### 5. Verify binding creation (after `deploy.yml` runs with `MCP_SERVER_URN` set)

```bash
gcloud alpha agent-registry bindings list \
  --project=my-gcp-project \
  --location=us-central1
```

Expected: a binding appears connecting the foundational agent to the Pattern C MCP server.
