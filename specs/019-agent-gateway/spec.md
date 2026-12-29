---
description: "Deploy Agent Gateway (Private Preview) for sandbox — egress IAP + Model Armor + ingress Model Armor"
---

# Feature Spec: Agent Gateway Deployment (019)

**Branch**: `019-agent-gateway` | **Issue**: #48

## Overview

Agent Gateway is the networking and governance layer for Gemini Enterprise Agent Platform. It sits between all agentic actors — clients, agents, and tools — and enforces authentication, authorization, and AI content safety policies at the network layer.

This feature deploys two gateway instances for the `sandbox` environment (`my-gcp-project`):

1. **Agent-to-Anywhere egress gateway** — governs Agent Runtime → Pattern C MCP server traffic with IAP SPIFFE identity enforcement (DRY_RUN initially) and Model Armor content safety.
2. **Client-to-Agent ingress gateway** — governs client (Claude Code, Gemini CLI) → Agent Runtime traffic with Model Armor prompt injection protection.

**VPC-SC exclusion**: Agent Gateway explicitly does not support VPC Service Controls. `dev` and `staging` environments are permanently excluded. `sandbox` (no VPC-SC perimeter) is the only valid target.

**Private Preview**: No `google_network_services_agent_gateway` Terraform resource exists in `hashicorp/google ~> 6.0`. All gateway resources are deployed via YAML files imported with `gcloud alpha/beta` commands. Terraform manages only the prerequisite infrastructure (API enablement, IAM grants, logging sink).

---

## User Stories

### US1 — Terraform prerequisite infrastructure (Priority: P1)

**As a** platform engineer,
**I want** the sandbox environment's Terraform to enable the Network Services and Network Security APIs and grant the correct IAM permissions to the gateway SA and CI deployer SA,
**So that** `gcloud alpha network-services agent-gateways import` commands succeed without permission errors.

**Acceptance criteria:**
- `networkservices.googleapis.com` and `networksecurity.googleapis.com` are enabled in sandbox via `google_project_service` resources
- CI deployer SA (`ci-pipeline-sa`) has `roles/networkservices.serviceAgent` and `roles/networksecurity.admin` (or equivalent set of fine-grained permissions documented in issue) on the sandbox project
- Gateway service account (`service-PROJECT_NUMBER@gcp-sa-dep.iam.gserviceaccount.com`) has `roles/modelarmor.calloutUser`, `roles/serviceusage.serviceUsageConsumer`, `roles/modelarmor.user`
- `terraform validate` passes on the sandbox environment

### US2 — Agent gateway YAML files and deploy script (Priority: P1)

**As a** platform engineer,
**I want** a bash deploy script (`scripts/agent-gateway/deploy.sh`) and six YAML resource files that create the two gateways and their authorization extensions/policies,
**So that** the gateway topology can be deployed idempotently from CI with a single `bash scripts/agent-gateway/deploy.sh` call.

**Acceptance criteria:**
- `deploy.sh` uses `set -euo pipefail`, accepts `PROJECT_ID`, `REGION`, `MODEL_ARMOR_TEMPLATE_ID` from environment, and passes shellcheck
- Six YAML files exist: `egress-gateway.yaml`, `ingress-gateway.yaml`, `iap-request-authz-extension.yaml`, `iap-request-authz-policy.yaml`, `ma-content-authz-extension.yaml`, `ma-content-authz-policy.yaml`
- IAP extension starts in `DRY_RUN` mode
- Deploy script is idempotent (re-running does not error if resources exist; gcloud `import` is declarative)

### US3 — Cloud Logging sink for gateway audit trail (Priority: P2)

**As a** platform engineer,
**I want** a Cloud Logging sink that captures gateway traffic logs to a dedicated log bucket,
**So that** I can audit which tools the agent called and verify Model Armor content decisions.

**Acceptance criteria:**
- `terraform/modules/observability/main.tf` contains a `google_logging_project_sink` resource filtered on `resource.type="networkservices.googleapis.com/Gateway"`
- Sink exists in sandbox after `terraform apply`

### US4 — CI deploy-gateway job (Priority: P1)

**As a** CI/CD pipeline,
**I want** a `deploy-gateway` job in `deploy.yml` that runs after `deploy-agent` and is gated on `vars.SANDBOX_PROJECT_ID != ''`,
**So that** the gateway is redeployed automatically after every sandbox agent deploy, and non-sandbox environments are unaffected.

**Acceptance criteria:**
- `deploy-gateway` job exists in `.github/workflows/deploy.yml`
- Job runs `bash scripts/agent-gateway/deploy.sh`
- Job is skipped if `vars.SANDBOX_PROJECT_ID` is empty (no non-sandbox deployments affected)
- Job authenticates via WIF using the sandbox CI service account

---

## Functional Requirements

- **FR-001**: Enable `networkservices.googleapis.com` in sandbox Terraform environment
- **FR-002**: Enable `networksecurity.googleapis.com` in sandbox Terraform environment
- **FR-003**: Grant CI deployer SA the permissions required to manage agent gateways, authz extensions, and authz policies
- **FR-004**: Grant gateway service SA `roles/modelarmor.calloutUser`, `roles/serviceusage.serviceUsageConsumer`, `roles/modelarmor.user` via Terraform
- **FR-005**: Create `scripts/agent-gateway/egress-gateway.yaml` with `AGENT_TO_ANYWHERE` governed access path referencing Agent Registry
- **FR-006**: Create `scripts/agent-gateway/ingress-gateway.yaml` with `CLIENT_TO_AGENT` governed access path
- **FR-007**: Create `scripts/agent-gateway/iap-request-authz-extension.yaml` with `iamEnforcementMode: DRY_RUN`
- **FR-008**: Create `scripts/agent-gateway/iap-request-authz-policy.yaml` targeting the egress gateway
- **FR-009**: Create `scripts/agent-gateway/ma-content-authz-extension.yaml` targeting Model Armor template
- **FR-010**: Create `scripts/agent-gateway/ma-content-authz-policy.yaml` targeting both gateways
- **FR-011**: Create `scripts/agent-gateway/deploy.sh` that imports all six resources via gcloud alpha/beta
- **FR-012**: Add `deploy-gateway` CI job to `deploy.yml` gated on `vars.SANDBOX_PROJECT_ID`
- **FR-013**: Add Cloud Logging sink in observability module for gateway audit logs

---

## Non-Functional Requirements

- Deploy script MUST be idempotent (gcloud import is declarative)
- IAP starts in DRY_RUN mode; enforcement upgrade is a documented manual step
- Max 4 custom authorization policies per gateway (design stays within this limit)
- No live gateway verification in CI until Private Preview allowlist confirmed

---

## Success Criteria

- `shellcheck scripts/agent-gateway/deploy.sh` passes with no warnings
- `terraform validate` passes on `terraform/environments/sandbox/`
- `uv run pytest tests/integration/test_sandbox_gateway.py -v` → 2 PASSED (YAML field validation)
- `.github/workflows/deploy.yml` lints correctly; deploy-gateway job is present and conditional
- Upgrade path from DRY_RUN to enforcement is documented in `docs/019-agent-gateway.md`

---

## Out of Scope

- Live gateway deployment (requires Private Preview allowlist confirmation)
- MCP tool-level allowlist policy (step 9 in issue — post-baseline)
- A2A or REST protocol conditions
- `dev` and `staging` environment changes (VPC-SC blocker)
