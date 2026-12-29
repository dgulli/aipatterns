# Implementation Plan: Agent Gateway Deployment (019)

**Branch**: `019-agent-gateway` | **Date**: 2026-04-25 | **Spec**: spec.md  
**Input**: Feature specification from `/specs/019-agent-gateway/spec.md`

## Summary

Deploy Agent Gateway (Private Preview) for the sandbox environment. Terraform manages prerequisite APIs, IAM grants, and a Cloud Logging sink. A new bash deploy script (`scripts/agent-gateway/deploy.sh`) and six YAML resource files handle gateway creation via `gcloud alpha/beta` commands. A new `deploy-gateway` CI job in `deploy.yml` runs the script after each sandbox agent deploy, gated on `vars.SANDBOX_PROJECT_ID`.

## Technical Context

**Language/Version**: Bash (deploy.sh), HCL (Terraform ≥ 1.5)  
**Primary Dependencies**: `hashicorp/google ~> 6.0`, `gcloud alpha/beta` CLI  
**Storage**: N/A — gateway state managed by GCP, Terraform state in GCS  
**Testing**: pytest (YAML schema + shellcheck integration tests)  
**Target Platform**: GCP sandbox (`my-gcp-project`, `australia-southeast1`)  
**Project Type**: Infrastructure / deployment script  
**Constraints**: Private Preview — gcloud alpha/beta only; no Terraform resource available; max 4 authz policies per gateway; VPC-SC excluded permanently

## Constitution Check

| Gate | Status | Notes |
|------|--------|-------|
| GCP-First (§I) | ✅ PASS | All resources on GCP |
| Terraform Best Practices (§II) | ✅ PASS | Terraform for APIs/IAM/sink; gcloud for Private Preview YAML only |
| Simplicity (§III) | ✅ PASS | Bash deploy script; 6 YAML files; no new Python services |
| TDD (§IV) | ✅ PASS | Integration tests for YAML schema + shellcheck before implementation |
| Deployability (§V) | ✅ PASS | CI job; idempotent via gcloud import |
| Python/Bash (§VI) | ✅ PASS | Bash with `set -euo pipefail`; shellcheck enforced |
| CI/Testing (§VII) | ✅ PASS | Jobs gated on vars; conditional jobs pass CI |

**Exception**: Terraform does not manage the gateway resource (no TF resource in provider). Justified — Private Preview limitation, documented inline.

## Project Structure

```text
scripts/agent-gateway/
├── deploy.sh                          # Main deploy script (bash, set -euo pipefail)
├── egress-gateway.yaml                # Agent-to-Anywhere gateway
├── ingress-gateway.yaml               # Client-to-Agent gateway
├── iap-request-authz-extension.yaml   # IAP extension (DRY_RUN initially)
├── iap-request-authz-policy.yaml      # REQUEST_AUTHZ policy → IAP extension
├── ma-content-authz-extension.yaml    # Model Armor content extension
└── ma-content-authz-policy.yaml       # CONTENT_AUTHZ policy → both gateways

terraform/environments/sandbox/
└── main.tf                            # Add API enablement + deployer IAM + gateway SA IAM

terraform/modules/observability/
└── main.tf                            # Add Cloud Logging sink for gateway logs

tests/integration/
└── test_sandbox_gateway.py            # YAML schema validation + shellcheck test

docs/
└── 019-agent-gateway.md               # Branch docs (architecture, files changed, upgrade path)

docs/technical-overview/
├── 01-infrastructure.md               # Add observability module logging sink
└── 08-security.md                     # Add gateway SA IAM grants + DRY_RUN enforcement model

specs/019-agent-gateway/
├── spec.md                            # Feature spec
├── research.md                        # Technical decisions
├── plan.md                            # This file
├── quickstart.md                      # Verification steps
└── tasks.md                           # Task list (speckit.tasks output)
```

## Implementation Phases

### Phase 1: Foundational (Terraform)

1. Enable `networkservices.googleapis.com` + `networksecurity.googleapis.com` in sandbox
2. Grant deployer SA custom role with gateway management permissions
3. Grant gateway SA the three Model Armor roles
4. Add Cloud Logging sink in observability module

### Phase 2: Gateway YAML files + deploy script

5. Create 6 YAML files in `scripts/agent-gateway/`
6. Create `deploy.sh` that substitutes PROJECT_ID/REGION/TEMPLATE_ID and imports all 6 resources

### Phase 3: CI integration

7. Add `deploy-gateway` job to `deploy.yml` gated on `vars.SANDBOX_PROJECT_ID`

### Phase 4: Tests + docs

8. Write integration tests (YAML schema + shellcheck)
9. Write branch docs + update technical overview
