# Quickstart: Agent Registry Auto-Registration and Binding

## Prerequisites

- `gcloud alpha` component installed (`gcloud components install alpha`)
- Authenticated with project `my-gcp-project`
- Agent Runtime deployed to `australia-southeast1`
- Pattern C MCP server registered (issue #35 complete)

## Step 1 — Enable API (Terraform)

```bash
cd terraform/environments/dev
terraform apply -var-file=terraform.tfvars -auto-approve
# Adds google_project_service for agentregistry.googleapis.com
```

## Step 2 — Verify auto-registration

```bash
gcloud alpha agent-registry agents list \
  --project=my-gcp-project \
  --location=australia-southeast1
# Should show the deployed Reasoning Engine as an Agent resource
```

If the agent doesn't appear within ~2 minutes of API enablement, trigger a re-deploy to force sync:

```bash
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id my-gcp-project \
  --region australia-southeast1 \
  --display-name "Foundational Agent"
```

## Step 3 — Run contract tests (no live GCP needed)

```bash
uv run pytest tests/contract/test_register_binding.py -v
# Expected: 3 PASSED
```

## Step 4 — Create binding (local test)

```bash
# Get the agent URN from Agent Registry
gcloud alpha agent-registry agents list \
  --project=my-gcp-project \
  --location=australia-southeast1 \
  --format="value(agentId)"

# Get the MCP server URN
gcloud alpha agent-registry mcp-servers list \
  --project=my-gcp-project \
  --location=australia-southeast1 \
  --format="value(mcpServerId)"

# Create binding
uv run python scripts/register_binding.py \
  --project-id my-gcp-project \
  --location australia-southeast1 \
  --agent-urn "urn:agent:projects-PROJECT_NUMBER:..." \
  --mcp-server-urn "urn:mcp:..." \
  --display-name "Foundational Agent → Pattern C MCP Server"
```

## Step 5 — Verify binding

```bash
gcloud alpha agent-registry bindings list \
  --project=my-gcp-project \
  --location=australia-southeast1
# Should show binding connecting agent → MCP server
```

## Regression check

```bash
uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v
uv run ruff check . && uv run ruff format --check .
```
