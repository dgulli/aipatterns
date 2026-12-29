# Agent Gateway deployment (019)

This document covers the Agent Gateway deployment for the sandbox environment (originally implemented during Private Preview in April 2026; GA with native Terraform resources in `terraform/modules/agent-gateway/` since June 2026). Agent Gateway is the network and governance layer for Gemini Enterprise Agent Platform. It enforces authentication, authorization, and AI content safety at the network layer — between clients, agents, and tools — without requiring changes to agent source code.

Two gateway instances are deployed:

- **Egress gateway** (Agent-to-Anywhere): governs Agent Runtime → Pattern C MCP server traffic with IAP SPIFFE identity enforcement and Model Armor content safety.
- **Ingress gateway** (Client-to-Agent): governs Claude Code or Gemini CLI → Agent Runtime traffic with Model Armor prompt injection protection.

> **Update (2026-12):** Agent Gateway reached **GA** in June 2026 with native Terraform resources (`terraform/modules/agent-gateway/` in `hashicorp/google ~> 7.0`), GA `gcloud network-services agent-gateways`, and **VPC Service Controls support** via VPC connectivity templates (September 2026). The historical branch notes below reflect the original April 2026 Private Preview implementation.

> **Historical Note (April 2026):** At initial implementation, Agent Gateway did not support VPC Service Controls, so only the sandbox environment (`my-gcp-project`) was targeted. With VPC-SC support now available via `network_config`, `dev` and `staging` can also adopt Agent Gateway.

---

## Architecture

### Before (no gateway)

Clients call Agent Runtime directly. Agent Runtime calls the Pattern C MCP server directly. No network-layer content safety or identity enforcement exists between components.

```mermaid
flowchart TD
    CLIENT["Claude Code / Gemini CLI"]
    AGENT["Agent Runtime<br/>(Reasoning Engine)"]
    MCP["Pattern C MCP Server<br/>(Cloud Run)"]

    CLIENT -->|"No ingress governance"| AGENT
    AGENT -->|"No egress governance"| MCP
```

### After (with Agent Gateway)

Agent Gateway intercepts both directions. Model Armor inspects inbound client prompts before they reach the agent. IAP validates the agent's SPIFFE identity before allowing egress calls to the MCP server. Model Armor also inspects agent output for data leakage before it reaches the MCP server.

```mermaid
flowchart TD
    CLIENT["Claude Code / Gemini CLI"]
    INGRESS["Ingress Gateway<br/>sandbox-ingress-gateway<br/><i>Model Armor: prompt injection filter</i>"]
    AGENT["Agent Runtime<br/>(Reasoning Engine)"]
    EGRESS["Egress Gateway<br/>sandbox-egress-gateway<br/><i>IAP: SPIFFE identity check (DRY_RUN)</i><br/><i>Model Armor: content safety filter</i>"]
    MCP["Pattern C MCP Server<br/>(Cloud Run)"]
    REG["Agent Registry<br/>(registered resources only)"]

    CLIENT --> INGRESS --> AGENT
    AGENT --> EGRESS --> MCP
    EGRESS -.->|"checks"| REG
```

IAP starts in `DRY_RUN` mode — it validates SPIFFE identity and logs the result but does not block traffic. See [Upgrading IAP to enforcement](#upgrading-iap-to-enforcement) for the promotion procedure.

---

## What changed

### Files changed

| File | Change | Description |
|------|--------|-------------|
| `terraform/environments/sandbox/main.tf` | Modified | Added `google_project_service` for `networkservices.googleapis.com` and `networksecurity.googleapis.com`; `google_project_iam_custom_role` (`agentGatewayDeployer`) bound to `ci-pipeline-sa`; three `google_project_iam_member` resources for the gateway service SA; `data "google_project"` and `data "google_service_account"` data sources |
| `terraform/modules/observability/main.tf` | Modified | Added `google_logging_project_sink.agent_gateway_logs` filtering on `networkservices.googleapis.com/Gateway` resource type |
| `scripts/agent-gateway/egress-gateway.yaml` | New | Agent-to-Anywhere gateway definition referencing Agent Registry |
| `scripts/agent-gateway/ingress-gateway.yaml` | New | Client-to-Agent gateway definition |
| `scripts/agent-gateway/iap-request-authz-extension.yaml` | New | IAP authz extension in `DRY_RUN` mode |
| `scripts/agent-gateway/iap-request-authz-policy.yaml` | New | REQUEST_AUTHZ policy attaching IAP extension to the egress gateway |
| `scripts/agent-gateway/ma-content-authz-extension.yaml` | New | Model Armor CONTENT_AUTHZ extension |
| `scripts/agent-gateway/ma-content-authz-policy.yaml` | New | CONTENT_AUTHZ policy attaching Model Armor extension to the egress gateway |
| `scripts/agent-gateway/deploy.sh` | New | Idempotent bash deploy script — substitutes `PROJECT_ID`, `REGION`, `MODEL_ARMOR_TEMPLATE_ID` via `envsubst` and imports all six resources using `gcloud alpha/beta` |
| `.github/workflows/deploy.yml` | Modified | Added `deploy-gateway` job after `deploy-agent`, gated on `vars.SANDBOX_PROJECT_ID != ''` |
| `tests/integration/test_sandbox_gateway.py` | New | Integration tests: YAML file presence + required fields; `shellcheck` pass on `deploy.sh` |
| `specs/019-agent-gateway/` | New | spec.md, plan.md, research.md, quickstart.md, tasks.md |

### IAM changes

Two sets of IAM changes were made in `terraform/environments/sandbox/main.tf`:

**CI pipeline SA** (`ci-pipeline-sa@PROJECT_ID.iam.gserviceaccount.com`):

A new custom role `roles/agentGatewayDeployer` is created with 21 fine-grained permissions for managing Agent Gateway, authz extensions, and authz policies. It is bound to the existing `ci-pipeline-sa` service account.

**Gateway service SA** (`service-PROJECT_NUMBER@gcp-sa-dep.iam.gserviceaccount.com`):

This Google-managed service account handles Model Armor callouts on behalf of the gateway. It receives three roles:

| Role | Purpose |
|------|---------|
| `roles/modelarmor.calloutUser` | Invoke Model Armor on gateway traffic |
| `roles/serviceusage.serviceUsageConsumer` | Call service APIs on the project |
| `roles/modelarmor.user` | Read Model Armor templates |

### Historical Note: Original CLI Approach (Superseded by GA Terraform)

When this branch was originally created in April 2026 under `hashicorp/google ~> 6.0`, `google_network_services_agent_gateway` did not yet exist, so `scripts/agent-gateway/deploy.sh` was added as a `gcloud` YAML import workflow. Since June 2026, Agent Gateway is GA and managed declaratively via `terraform/modules/agent-gateway/` (`hashicorp/google ~> 7.0`).

---

## Deploying the gateway

### Prerequisites

- Agent Gateway APIs enabled (`networkservices.googleapis.com`, `networksecurity.googleapis.com`, `iap.googleapis.com`) — Agent Gateway reached GA in June 2026 (no Private Preview allowlist required).
- `gcloud beta` component installed if using the CLI fallback (`scripts/agent-gateway/deploy.sh`); prefer `terraform/modules/agent-gateway/` for declarative deployments.
- Agent Registry populated with the Reasoning Engine and MCP server (issue #49, merged in branch `020-agent-registry`).
- Model Armor template deployed in sandbox (deployed by `terraform/modules/model-armor/`).

### Deploying via CI

The `deploy-gateway` job in `.github/workflows/deploy.yml` runs automatically after `deploy-agent` when `vars.SANDBOX_PROJECT_ID` is set in the GitHub Actions environment.

Set these GitHub Actions variables in the `sandbox` environment:

| Variable | Value | Example |
|----------|-------|---------|
| `SANDBOX_PROJECT_ID` | GCP project ID for the sandbox | `my-gcp-project` |
| `MODEL_ARMOR_TEMPLATE_ID` | Short name of the Model Armor template | `agent-guardrails` |

### Deploying manually

```bash
export PROJECT_ID=my-gcp-project
export REGION=us-central1
export MODEL_ARMOR_TEMPLATE_ID=agent-guardrails

bash scripts/agent-gateway/deploy.sh
```

The script is idempotent — re-running updates resources in place.

### Verifying the deployment

1. List deployed gateways:

   ```bash
   gcloud alpha network-services agent-gateways list \
     --project=$PROJECT_ID \
     --location=$REGION
   ```

   Expected output: two entries — `sandbox-egress-gateway` and `sandbox-ingress-gateway`.

2. Check gateway audit logs:

   ```bash
   gcloud logging read \
     'resource.type="networkservices.googleapis.com/Gateway"' \
     --project=$PROJECT_ID \
     --limit=10
   ```

---

## Upgrading IAP to enforcement

The IAP authz extension starts in `DRY_RUN` mode. In this mode, IAP validates each agent's SPIFFE identity and logs the result but does not block any traffic.

**Upgrade procedure:**

1. Trigger several agent invocations that call MCP server tools.

2. Review the IAP audit logs to confirm SPIFFE identities resolve correctly:

   ```bash
   gcloud logging read \
     'resource.type="networkservices.googleapis.com/Gateway" AND
      jsonPayload.agentGatewayInfo.iapInfo:*' \
     --project=$PROJECT_ID \
     --limit=20
   ```

3. Confirm the expected agent identities appear in the logs and no legitimate traffic shows as denied.

4. Remove the `DRY_RUN` line from `scripts/agent-gateway/iap-request-authz-extension.yaml`:

   ```yaml
   # Remove this line:
   metadata: >
     iamEnforcementMode: DRY_RUN
   ```

5. Re-run the deploy script:

   ```bash
   bash scripts/agent-gateway/deploy.sh
   ```

6. Verify traffic still flows by checking Cloud Run logs for successful MCP tool calls after the change.

---

## Verification steps

Run these checks locally to confirm the branch is correct before deploying to live infrastructure:

1. **Terraform validates cleanly:**

   ```bash
   cd terraform/environments/sandbox
   terraform init -backend=false
   terraform validate
   ```

2. **Integration tests pass:**

   ```bash
   uv run pytest tests/integration/test_sandbox_gateway.py -v
   ```

   Expected: 2 PASSED.

3. **shellcheck passes on the deploy script:**

   ```bash
   shellcheck scripts/agent-gateway/deploy.sh
   ```

   Expected: no output (exit 0).

4. **Full test suite has no regressions:**

   ```bash
   uv run pytest tests/ --ignore=tests/integration/test_sandbox_environment.py -v
   ```

---

## Related documentation

- [Agent Gateway overview](https://docs.cloud.google.com/gemini-enterprise-agent-platform/govern/gateways/agent-gateway-overview)
- [Agent Registry](020-agent-registry.md) — prerequisite for egress gateway resource enforcement
- [Agent Observability](021-agent-observability.md) — gateway generates network-layer telemetry that feeds into observability views
- [Security architecture](technical-overview/08-security.md) — defence-in-depth model updated with Agent Gateway
