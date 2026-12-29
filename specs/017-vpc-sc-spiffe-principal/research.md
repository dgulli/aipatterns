# Research: VPC-SC Agent Identity SPIFFE Principal

**Branch**: `017-vpc-sc-spiffe-principal`
**Date**: 2026-04-25

---

## R1 — VPC-SC ingress_from.identities format for SPIFFE principals

**Decision**: Use `principal://...` format directly in the `identities` list of
`ingress_from`. The `google_access_context_manager_service_perimeter` resource in
`hashicorp/google ~> 6.0` accepts this format.

**Rationale**: The VPC-SC API supports SPIFFE-format principals for Agent Identity as of
the Preview announcement (late 2025). The Terraform provider exposes this via the `identities`
field — the same field that previously accepted `serviceAccount:...` values. SPIFFE principals
use the `principal://` URI scheme.

**SPIFFE principal format**:
```
principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/projects/{PROJECT_NUM}/locations/{REGION}/reasoningEngines/{AGENT_ID}
```

**Alternatives considered**:
- Using a new `principal_set://` format — not needed for individual agent principals.
- Using `identity_type = "ANY_SERVICE_ACCOUNT"` — does not cover SPIFFE identities.

**Preview caveat**: VPC-SC support for Agent Identity SPIFFE principals is in Preview.
Mark in code with comment: `# Agent Identity SPIFFE principal (Preview — GA ETA unknown)`.

---

## R2 — Dynamic vs. static ingress_policies in HCL

**Decision**: Use `dynamic "ingress_policies"` with `for_each = var.agent_identity_principals`
to generate one ingress rule per SPIFFE principal.

**Rationale**: VPC-SC ingress rules are per-identity (not multi-identity per rule). Using
`dynamic` keeps the HCL DRY and correctly handles the empty-list case (no block rendered).

**Alternative**: Single ingress rule with a list of identities — not supported; the API
requires one ingress rule per identity for explicit allowlisting.

---

## R3 — Backward compatibility

**Decision**: New variable `agent_identity_principals` defaults to `[]`. When empty, the
dynamic block generates zero ingress policies, leaving the plan identical to the current state.

**Rationale**: Operators who haven't yet deployed an Agent Identity agent don't need to set
the variable. The `terraform plan` produces no diff until the variable is populated.

---

## R4 — Where the SPIFFE principal comes from

**Decision**: Populate `agent_identity_principals` in `terraform.tfvars` after the first
`deploy_agent.py` run. The principal is returned in the deploy output (or retrievable via
`gcloud ai reasoning-engines describe`).

**Rationale**: The SPIFFE identity is assigned by the platform at deploy time. It cannot be
known before deployment. The same "first deploy uses empty list, update tfvars, re-apply" pattern
used for `AGENT_ENGINE_ID` (session service bootstrap) applies here.

**Principal retrieval**:
```bash
gcloud ai reasoning-engines describe REASONING_ENGINE_ID \
  --region=australia-southeast1 \
  --format="value(name)"
# principal: principal://agents.global.org-{ORG_ID}.system.id.goog/resources/aiplatform/...
```

---

## R5 — Scope: dev + staging only, sandbox unaffected

**Decision**: Update `dev/variables.tf`, `staging/variables.tf`, and their respective
`module "vpc_sc"` commented-out blocks. Do not touch sandbox (VPC-SC-free by design).

**Rationale**: Sandbox intentionally excludes VPC-SC; adding a dead variable there would
be confusing.

---

## R6 — No Terraform integration test for live plan (consistent with existing VPC-SC tests)

**Decision**: Use a Python contract/integration test that runs `terraform validate` on the
module (no GCP credentials) and verifies the HCL structure via parsing rather than a live plan.

**Rationale**: The existing vpc-sc module has no live plan tests — the module's
`google_access_context_manager_service_perimeter` resource requires org-level Access Context
Manager setup that isn't available in `my-gcp-project` without special permissions. Consistent
with the existing test pattern: `test_shared_vpc_placement.py` runs `terraform validate` and
structural checks, not a live plan. The Python contract test confirms the Terraform structure
is correct without needing GCP credentials.

**Existing pattern reference**: `tests/integration/test_sandbox_environment.py` uses
`subprocess.run(["terraform", "validate", ...])` — same approach here.
