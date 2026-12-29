---
path: scripts/agent-gateway
purpose: CLI YAML fallback for importing Agent Gateway resources, IAP request authz, and Model Armor content authz via gcloud.
languages: [bash]
entry_points:
  - kind: cli_script
    name: scripts/agent-gateway/deploy.sh
    example: "PROJECT_ID=my-gcp-project REGION=us-central1 MODEL_ARMOR_TEMPLATE_ID=agent-guardrails bash scripts/agent-gateway/deploy.sh"
depends_on:
  - gcloud
related:
  - scripts
  - terraform/modules/agent-gateway
  - tests/integration
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Agent Gateway CLI Fallback Scripts

## Purpose

Contains declarative YAML manifests and an idempotent `deploy.sh` script for importing Agent Gateway, Service Extensions authz extensions, and Network Security authz policies via `gcloud`. Prefer `terraform/modules/agent-gateway/` for declarative Terraform management; use this directory only when a CLI-only deployment is required (do not run both against the same gateway names).

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `deploy.sh` | bash | Substitutes `PROJECT_ID`, `REGION`, and `MODEL_ARMOR_TEMPLATE_ID` via `envsubst` and imports all six resources idempotently. |
| `egress-gateway.yaml` | yaml | Agent-to-Anywhere egress gateway manifest. |
| `ingress-gateway.yaml` | yaml | Client-to-Agent ingress gateway manifest. |
| `iap-request-authz-extension.yaml` | yaml | IAP SPIFFE identity authz extension (`iapPolicyVersion: V2`, `failOpen: false`). |
| `iap-request-authz-policy.yaml` | yaml | Attaches the IAP authz extension to the egress gateway. |
| `ma-content-authz-extension.yaml` | yaml | Model Armor content inspection authz extension (`model_armor_settings`). |
| `ma-content-authz-policy.yaml` | yaml | Attaches the Model Armor extension to ingress and egress gateways. |

## Usage

```bash
export PROJECT_ID="my-gcp-project"
export REGION="us-central1"
export MODEL_ARMOR_TEMPLATE_ID="agent-guardrails"
bash scripts/agent-gateway/deploy.sh
```

## Dependencies & Environment

- **Tools**: `gcloud` (with `beta` component for service-extensions/authz-policies), `envsubst`, `shellcheck`.
- **Env vars**: `PROJECT_ID`, `REGION` (must match the Model Armor template region), `MODEL_ARMOR_TEMPLATE_ID`.

## Related Folders

- Parent: [`scripts`](../) — operational and deployment scripts.
- Primary IaC: [`terraform/modules/agent-gateway`](../../terraform/modules/agent-gateway/) — GA Terraform module.
- Tests: [`tests/integration`](../../tests/integration/) — `test_sandbox_gateway.py` validates all YAML manifests and `shellcheck`.
