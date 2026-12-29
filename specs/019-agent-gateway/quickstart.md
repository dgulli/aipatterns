# Quickstart: Verify Agent Gateway (019)

## Prerequisites

- Sandbox project access: `my-gcp-project`
- Agent Gateway APIs enabled (`networkservices.googleapis.com`, `networksecurity.googleapis.com`, `iap.googleapis.com`)
- `gcloud beta` component installed (if using the CLI fallback script)

## Step 1 — Verify Terraform validates cleanly

```bash
cd terraform/environments/sandbox
terraform init
terraform validate
terraform fmt -check
```

Expected: `Success! The configuration is valid.`

## Step 2 — Verify shellcheck passes

```bash
shellcheck scripts/agent-gateway/deploy.sh
```

Expected: No output (exit 0).

## Step 3 — Verify integration tests pass

```bash
uv run pytest tests/integration/test_sandbox_gateway.py -v
```

Expected: 2 PASSED.

## Step 4 — Deploy (requires Private Preview access)

Set environment variables:
```bash
export PROJECT_ID=my-gcp-project
export REGION=australia-southeast1
export MODEL_ARMOR_TEMPLATE_ID=$(gcloud beta model-armor templates list \
  --project=$PROJECT_ID --location=$REGION --format="value(name)" | head -1)
```

Run deploy:
```bash
bash scripts/agent-gateway/deploy.sh
```

## Step 5 — Verify gateway resources exist

```bash
gcloud alpha network-services agent-gateways list \
  --project=$PROJECT_ID \
  --location=$REGION
```

Expected: Two gateways listed (`sandbox-egress-gateway`, `sandbox-ingress-gateway`).

## Step 6 — Verify audit logs appear

In GCP Console → Logs Explorer, run:
```
resource.type="networkservices.googleapis.com/Gateway"
resource.labels.gateway_name="sandbox-egress-gateway"
```

Or via gcloud:
```bash
gcloud logging read \
  'resource.type="networkservices.googleapis.com/Gateway"' \
  --project=$PROJECT_ID \
  --limit=10
```

## Upgrade: DRY_RUN → enforcement

1. Review IAP audit logs — confirm SPIFFE identities resolve correctly
2. Edit `scripts/agent-gateway/iap-request-authz-extension.yaml` — remove the `iamEnforcementMode: DRY_RUN` line
3. Re-run: `bash scripts/agent-gateway/deploy.sh`
4. Verify traffic still flows (check Cloud Run logs for successful MCP tool calls)
