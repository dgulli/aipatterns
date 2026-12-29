# Quickstart: Pattern C MCP Server — Agent Registry Registration

**Feature**: `014-pattern-c-mcp-registration`  
**Time**: ~5 minutes (script + infra)

---

## Prerequisites

- GCP project with `agentregistry.googleapis.com` enabled (applied via `terraform apply`)
- ADC configured: `gcloud auth application-default login` or service account credentials
- `ci-pipeline-sa` has `roles/agentregistry.editor` (applied via `terraform apply`)
- A deployed Pattern C Cloud Run MCP server URL

> **Location note**: `--location` defaults to `global`, or can be set to any single region
> supported by Agent Registry (e.g. `australia-southeast1`). Data residency is out of scope for
> this repository; choose the location that matches your architecture and risk assessment.

---

## Scenario 1: Run the registration script manually

```bash
uv run python scripts/register_mcp_server.py \
  --project-id my-gcp-project \
  --location global \
  --mcp-server-url "https://mcp-sharepoint-xxxxx-xx.a.run.app" \
  --display-name "AIPatterns MCP Server" \
  --description "Pattern C external MCP server for AIPatterns"
```

**Expected output**:
```
Registered MCP server: projects/my-gcp-project/locations/global/services/abc123def456
```

---

## Scenario 2: Verify registration

After running the script, verify the server appears in Agent Registry:

```bash
gcloud alpha agent-registry services list \
  --project=my-gcp-project \
  --location=global
```

**Expected output**: A row showing your service's display name and resource ID.

---

## Scenario 3: CI workflow (automated)

In `deploy.yml`, set the `MCP_SERVER_URL` GitHub Actions variable to the Cloud Run URL.
The `register-mcp-server` job runs automatically after `deploy-infra` on every deploy.

To enable in an environment:
1. Go to your GitHub repository → Settings → Environments → (dev or staging)
2. Add variable `MCP_SERVER_URL` with value of the Cloud Run URL
3. Run the deploy workflow

To disable (skip registration), clear or remove the `MCP_SERVER_URL` variable.

---

## Scenario 4: Run the contract test (TDD verification)

```bash
uv run pytest tests/contract/test_mcp_server_registration_api.py -v
```

**Expected output**: All tests pass. No live API calls are made.

---

## Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `403 Forbidden` | `ci-pipeline-sa` missing role | Run `terraform apply` to apply IAM changes |
| `404 Not Found` | API not enabled | Run `terraform apply` to enable `agentregistry.googleapis.com` |
| `400 Bad Request` | `displayName` > 63 chars | Shorten the display name |
| `AUTHENTICATION_ERROR` | ADC not configured | Run `gcloud auth application-default login` |
