# Data Model: VPC-SC SPIFFE Principal

**Branch**: `017-vpc-sc-spiffe-principal`
**Date**: 2026-04-25

This feature has no application data model (no database, no Python entities). The "model" is
the Terraform module input/output contract.

---

## Module Variable Contract

### `terraform/modules/vpc-sc` — new variable

| Variable | Type | Default | Required | Description |
|----------|------|---------|----------|-------------|
| `agent_identity_principals` | `list(string)` | `[]` | No | Agent Identity SPIFFE principals to allowlist in VPC-SC ingress. Format: `principal://agents.global.org-{ORG_ID}.system.id.goog/resources/...` |

### Existing variables (unchanged)

| Variable | Type | Default | Required |
|----------|------|---------|----------|
| `project_id` | `string` | — | Yes |
| `project_number` | `string` | — | Yes |
| `access_policy_id` | `string` | — | Yes |
| `perimeter_name` | `string` | `"ai_platform_perimeter"` | No |
| `restricted_services` | `list(string)` | (5 services) | No |
| `access_level_name` | `string` | — | Yes |
| `reasoning_engine_sa_email` | `string` | — | Yes |
| `host_project_number` | `string` | `""` | No |

---

## Ingress Policy Structure After Change

```mermaid
flowchart TD
    P[VPC-SC Perimeter] --> I1[Ingress Policy 1: Corporate access via access level]
    P --> I2[Ingress Policy 2: Reasoning Engine SA — storage + AR]
    P --> I3[Ingress Policy 3: Agent SPIFFE principal — aiplatform.googleapis.com\ndynamic — one per principal, empty list = no block]
    P --> E1[Egress Policy: PSC cross-project — conditional on host_project_number]
```

---

## SPIFFE Principal Lifecycle

```mermaid
sequenceDiagram
    participant Ops as Operator
    participant Deploy as deploy_agent.py
    participant GCP as Agent Platform
    participant TF as Terraform

    Ops->>Deploy: python deploy_agent.py (first run)
    Deploy->>GCP: reasoningEngines.create with AGENT_IDENTITY
    GCP-->>Deploy: resource_name (reasoningEngines/AGENT_ID)
    Deploy-->>Ops: RESOURCE_NAME=...
    Note over Ops: Retrieve SPIFFE principal via gcloud
    Ops->>TF: terraform.tfvars: agent_identity_principals = ["principal://..."]
    Ops->>TF: terraform apply
    TF->>GCP: Update VPC-SC perimeter with SPIFFE ingress rule
```
