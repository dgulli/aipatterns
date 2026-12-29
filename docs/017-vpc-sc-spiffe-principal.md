# Branch: 017-vpc-sc-spiffe-principal

This branch adds `agent_identity_principals` — an optional Terraform variable — to the `vpc-sc`
module so that Agent Identity SPIFFE principals can be allowlisted in VPC-SC ingress rules.
Banking environments (`dev`, `staging`) now have a ready-to-activate path for Agent Identity
agents through their VPC-SC perimeters.

---

## What this branch introduces and why

Agent Identity (adopted in branch `013-agent-identity`, GA November 2025) assigns each deployed
agent a unique SPIFFE identity instead of a shared service account. The VPC-SC perimeter in
banking environments had an ingress rule for the Reasoning Engine service agent SA — but no
rule covering the SPIFFE principal emitted by an Agent Identity deployment.

Without this change, an Agent Identity agent in `dev` or `staging` cannot reach
`aiplatform.googleapis.com` APIs through an activated VPC-SC perimeter.

This branch adds:

- A new optional `agent_identity_principals` variable to `terraform/modules/vpc-sc/main.tf`
- A dynamic `ingress_policies` block that generates one ingress rule per principal when the
  list is non-empty (backward compatible — no change when empty)
- The same variable wired into the commented-out `module "vpc_sc"` blocks in `dev` and
  `staging`, ready to activate when operators enable VPC-SC
- Integration tests verifying the module structure without live GCP credentials

> **Note**: VPC-SC support for Agent Identity SPIFFE principals is in Preview.

---

## Architecture: before and after

### Before (branch 013 state)

```mermaid
flowchart TD
    subgraph vpc_sc["VPC-SC Perimeter"]
        I1["Ingress 1: Corporate access\nvia access_level"]
        I2["Ingress 2: Reasoning Engine SA\nstorage + Artifact Registry"]
        E1["Egress: PSC cross-project\n(conditional on host_project_number)"]
    end
    Agent["Agent Identity agent\n(SPIFFE principal)"]
    Agent -. "❌ No ingress rule\nfor SPIFFE principal" .-> I2
```

### After (this branch)

```mermaid
flowchart TD
    subgraph vpc_sc["VPC-SC Perimeter"]
        I1["Ingress 1: Corporate access\nvia access_level"]
        I2["Ingress 2: Reasoning Engine SA\nstorage + Artifact Registry"]
        I3["Ingress 3: Agent Identity SPIFFE principal(s)\naiplatform.googleapis.com\ndynamic — one per principal"]
        E1["Egress: PSC cross-project\n(conditional on host_project_number)"]
    end
    Agent["Agent Identity agent\n(SPIFFE principal)"] -- "✅ Allowlisted\nvia agent_identity_principals" --> I3
```

---

## SPIFFE principal bootstrap flow

```mermaid
sequenceDiagram
    participant Ops as Operator
    participant Deploy as deploy_agent.py
    participant GCP as Agent Platform
    participant TF as Terraform (vpc-sc)

    Note over Ops,TF: First deploy — no SPIFFE principal yet
    Ops->>Deploy: python deploy_agent.py --project-id ... --agent-dir ...
    Deploy->>GCP: reasoningEngines.create (AGENT_IDENTITY)
    GCP-->>Deploy: RESOURCE_NAME=.../reasoningEngines/AGENT_ID
    Deploy-->>Ops: prints RESOURCE_NAME

    Note over Ops: Retrieve SPIFFE principal from GCP
    Ops->>GCP: gcloud ai reasoning-engines describe AGENT_ID
    GCP-->>Ops: principal://agents.global.org-{ORG_ID}.system.id.goog/...

    Note over Ops,TF: Re-apply Terraform with principal
    Ops->>TF: terraform.tfvars: agent_identity_principals = ["principal://..."]
    Ops->>TF: terraform apply (with module "vpc_sc" uncommented)
    TF->>GCP: Update VPC-SC perimeter with dynamic ingress rule
```

---

## Files changed

| File | Change |
|------|--------|
| `terraform/modules/vpc-sc/main.tf` | Added `agent_identity_principals` variable + `dynamic "ingress_policies"` block |
| `terraform/environments/dev/variables.tf` | Added `agent_identity_principals` variable (`list(string)`, default `[]`) |
| `terraform/environments/dev/main.tf` | Updated commented `module "vpc_sc"` block to include the new variable |
| `terraform/environments/staging/variables.tf` | Added `agent_identity_principals` variable |
| `terraform/environments/staging/main.tf` | Updated commented `module "vpc_sc"` block |
| `tests/integration/test_vpc_sc_spiffe.py` | New integration tests — validate + structural checks (no live GCP) |
| `specs/017-vpc-sc-spiffe-principal/` | Spec, plan, research, data-model, quickstart, tasks |
| `docs/017-vpc-sc-spiffe-principal.md` | This document |
| `docs/technical-overview/08-security.md` | Added "Agent Identity SPIFFE principals in VPC-SC" subsection |

---

## Verification steps

### 1. Terraform validate (no GCP credentials needed)

```bash
terraform -chdir=terraform/modules/vpc-sc init -backend=false -input=false
terraform -chdir=terraform/modules/vpc-sc validate
# Expected: Success! The configuration is valid.

terraform -chdir=terraform/environments/dev init -backend=false -input=false
terraform -chdir=terraform/environments/dev validate
# Expected: Success! The configuration is valid.

terraform -chdir=terraform/environments/staging init -backend=false -input=false
terraform -chdir=terraform/environments/staging validate
# Expected: Success! The configuration is valid.
```

### 2. Terraform formatting check

```bash
terraform fmt -check -recursive terraform/
# Expected: no output (all files formatted)
```

### 3. Integration tests

```bash
uv run pytest tests/integration/test_vpc_sc_spiffe.py -v
# Expected: 5 passed (or 4 passed + 1 skipped if terraform CLI absent)
```

### 4. Full test suite (no regressions)

```bash
uv run pytest tests/ -v --ignore=tests/integration/test_sandbox_environment.py
# Expected: all previously passing tests still pass
```

### 5. Ruff

```bash
uv run ruff check . && uv run ruff format --check .
# Expected: no output
```
