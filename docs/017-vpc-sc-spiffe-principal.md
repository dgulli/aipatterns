# Branch: 017-vpc-sc-spiffe-principal

This branch adds `agent_identity_principals` — an optional Terraform variable — to the `vpc-sc`
module so that Agent Identity SPIFFE principals can be allowlisted in VPC-SC ingress rules.
Regulated FSI environments (`dev`, `staging`) now have a ready-to-activate path for Agent Identity
agents through their VPC-SC perimeters.

---

## What this branch introduces and why

Agent Identity (adopted in branch `013-agent-identity`, GA November 2025) assigns each deployed
agent a unique SPIFFE identity instead of a shared service account. The VPC-SC perimeter in
regulated environments had an ingress rule for the Reasoning Engine service agent SA — but no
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

> **GA (June 2026):** VPC-SC support for Agent Identity SPIFFE principals reached General Availability on June 29, 2026.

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

## Safe perimeter-first SPIFFE bootstrap flow

> **CRITICAL:** The project **MUST** be placed inside the VPC-SC perimeter **before** creating or deploying any Agent Runtime instance. Google Cloud warns that an agent deployed before the project joins the perimeter **will not be secured by VPC Service Controls and will retain access to the public internet**. Never deploy agent code first and enable `module "vpc_sc"` afterward.

Use the four-step perimeter-first workflow below:

1. **Apply the VPC-SC perimeter first** with `agent_identity_principals = []` so the project is protected before any Reasoning Engine exists.
2. **Create an identity-only Agent Runtime** (no agent code deployed yet) via `scripts/deploy_agent.py --identity-only` (which calls `client.runtimes.create(config={"display_name": ..., "identity_type": AGENT_IDENTITY})`). This mints the read-only SPIFFE principal without executing application code.
   - *Coarser-access alternative:* if your security policy allows all agents in a project/location to share one perimeter rule rather than per-agent entries, you can allowlist a `principalSet://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}` entry instead of individual `principal://.../reasoningEngines/{AGENT_ID}` principals.
3. **Allowlist the minted SPIFFE principal** in `terraform.tfvars` (`agent_identity_principals = ["principal://..."]`) and re-apply Terraform to update the perimeter ingress rules.
4. **Push agent code into that existing runtime** using `scripts/deploy_agent.py --update-resource-name <RESOURCE_NAME> --agent-dir ...` (which calls `client.runtimes.update()`). Updating in place preserves the allowlisted SPIFFE identity.

> **Lifecycle warning:** Deleting and recreating a Reasoning Engine mints a brand-new `AGENT_ID` and therefore a new SPIFFE principal. The old VPC-SC allowlist entry will no longer match until you update `agent_identity_principals` and re-apply Terraform. Always deploy code updates with `--update-resource-name` (`client.runtimes.update()`).

```mermaid
sequenceDiagram
    participant Ops as Operator
    participant TF as Terraform (vpc-sc)
    participant Deploy as deploy_agent.py
    participant GCP as Agent Platform

    Note over Ops,TF: 1. Apply VPC-SC perimeter FIRST (project protected before any agent exists)
    Ops->>TF: terraform apply (module "vpc_sc" enabled, agent_identity_principals = [])
    TF->>GCP: Create VPC-SC perimeter covering project

    Note over Ops,GCP: 2. Mint SPIFFE identity with an identity-only runtime (no code yet)
    Ops->>Deploy: python scripts/deploy_agent.py --identity-only --project-id ... --display-name ...
    Deploy->>GCP: client.runtimes.create(identity_type=AGENT_IDENTITY, no source)
    GCP-->>Deploy: RESOURCE_NAME + EFFECTIVE_IDENTITY (principal://...)
    Deploy-->>Ops: prints RESOURCE_NAME and EFFECTIVE_IDENTITY

    Note over Ops,TF: 3. Allowlist the SPIFFE principal in VPC-SC
    Ops->>TF: terraform.tfvars: agent_identity_principals = ["principal://..."]
    Ops->>TF: terraform apply
    TF->>GCP: Update VPC-SC perimeter with dynamic ingress rule

    Note over Ops,GCP: 4. Push agent code into the existing runtime (preserves SPIFFE identity)
    Ops->>Deploy: python scripts/deploy_agent.py --update-resource-name RESOURCE_NAME --agent-dir ...
    Deploy->>GCP: client.runtimes.update(name=RESOURCE_NAME, config=...)
    GCP-->>Deploy: Agent running inside VPC-SC with allowlisted SPIFFE identity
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
