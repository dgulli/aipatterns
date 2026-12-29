# Implementation Plan: Agent Identity SPIFFE Principal in VPC-SC Rules

**Branch**: `017-vpc-sc-spiffe-principal` | **Date**: 2026-04-25 | **Spec**: `specs/017-vpc-sc-spiffe-principal/spec.md`
**Input**: Feature specification from `/specs/017-vpc-sc-spiffe-principal/spec.md`

## Summary

Add an optional `agent_identity_principals` input to `terraform/modules/vpc-sc/main.tf` that,
when non-empty, generates dynamic `ingress_policies` blocks allowlisting Agent Identity SPIFFE
principals for `aiplatform.googleapis.com`. Wire the new variable into the commented-out
`module "vpc_sc"` blocks in `dev/main.tf` and `staging/main.tf`, with matching `variables.tf`
entries. Add an integration test (`test_vpc_sc_spiffe.py`) that runs `terraform validate` and
verifies structural correctness without live GCP credentials.

## Technical Context

**Language/Version**: HCL (Terraform >= 1.5)
**Primary Dependencies**: `hashicorp/google ~> 6.0`, `hashicorp/google-beta ~> 6.0`
**Storage**: N/A — Terraform state in GCS backend (per environment, unchanged)
**Testing**: pytest + subprocess for `terraform validate`; no live GCP credentials required
**Target Platform**: GCP VPC Service Controls (Agent Identity SPIFFE — Preview)
**Project Type**: Terraform module + environment wiring
**Performance Goals**: N/A
**Constraints**: No live GCP credentials in CI; `terraform validate` only (no live plan)
**Scale/Scope**: One module change, two environment variable additions, one test file

## Constitution Check

| Principle | Status | Notes |
|-----------|--------|-------|
| I. GCP-First Infrastructure | ✅ | Pure GCP (VPC-SC) |
| II. Terraform Best Practices | ✅ | Module pattern, `dynamic` block, `fmt` + `validate` |
| III. Simplicity Over Abstraction | ✅ | `dynamic` block on existing module; no new module |
| IV. TDD (Python) | ✅ | Integration test written before Terraform change |
| V. Deployability First | ✅ | `terraform validate` in CI; commented blocks ready to activate |
| VI. Python and Bash | N/A | No Python application code |
| VII. CI & Testing Strategy | ✅ | `test_vpc_sc_spiffe.py` added; CI includes `terraform validate` on all modules |

No constitution violations.

## Project Structure

### Documentation (this feature)

```text
specs/017-vpc-sc-spiffe-principal/
├── plan.md           # This file
├── spec.md           # Feature spec
├── research.md       # Research findings
├── data-model.md     # Module contract + lifecycle diagrams
├── quickstart.md     # Verification steps
└── tasks.md          # Task breakdown (/speckit.tasks output)
```

### Source Code (files changed)

```text
terraform/modules/vpc-sc/main.tf                   # Add agent_identity_principals variable + dynamic block
terraform/environments/dev/variables.tf            # Add agent_identity_principals variable
terraform/environments/dev/main.tf                 # Update commented vpc_sc block
terraform/environments/staging/variables.tf        # Add agent_identity_principals variable
terraform/environments/staging/main.tf             # Update commented vpc_sc block
tests/integration/test_vpc_sc_spiffe.py            # NEW: validate + structural tests
docs/017-vpc-sc-spiffe-principal.md                # Branch documentation (constitution req)
docs/technical-overview/08-security.md             # Update security chapter (VPC-SC section)
```

## Implementation Notes

### vpc-sc module change

Add after the existing `variable "host_project_number"` block:

```hcl
variable "agent_identity_principals" {
  description = "Agent Identity SPIFFE principals to allowlist through the VPC-SC perimeter. Format: principal://agents.global.org-{ORG_ID}.system.id.goog/resources/... Only needed when Agent Identity agents are deployed into banking environments. Populate after first agent deploy — see docs/017-vpc-sc-spiffe-principal.md."
  type        = list(string)
  default     = []
}
```

Add dynamic block inside `status {}` after the Ingress Policy 2 block:

```hcl
    # Ingress Policy 3 (dynamic): Agent Identity SPIFFE principals
    # Each deployed agent using Agent Identity gets its own ingress rule.
    # Principal format: principal://agents.global.org-{ORG_ID}.system.id.goog/resources/...
    # VPC-SC Agent Identity support is Preview — revisit when GA.
    dynamic "ingress_policies" {
      for_each = var.agent_identity_principals
      content {
        ingress_from {
          sources {
            access_level = "*"
          }
          identities = [ingress_policies.value]
        }
        ingress_to {
          resources = ["*"]
          operations {
            service_name = "aiplatform.googleapis.com"
            method_selectors {
              method = "*"
            }
          }
        }
      }
    }
```

### dev/staging variables.tf addition

Add to each:

```hcl
variable "agent_identity_principals" {
  description = "Agent Identity SPIFFE principals for VPC-SC ingress allowlisting. Populate after agent deploy. See docs/017-vpc-sc-spiffe-principal.md."
  type        = list(string)
  default     = []
}
```

### dev/staging module vpc_sc block update

Update the commented-out block in each to include:

```hcl
#   agent_identity_principals = var.agent_identity_principals
```

## Complexity Tracking

No violations — no complexity justification required.
