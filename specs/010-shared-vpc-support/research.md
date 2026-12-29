# Phase 0 Research: Full Shared VPC Support

**Feature**: 010-shared-vpc-support
**Date**: 2026-04-22

The spec and plan contain no `NEEDS CLARIFICATION` markers; this research resolves the one open design question (where exactly the PSC firewall should live) and locks in the provider-configuration approach. Each decision cites the concrete constraint or reference that motivated it so later reviewers can trace why the choice was made.

---

## R1. How to target a second project without provider aliases

**Decision**: Use an explicit `project = local.subnet_project` (or `local.zone_project`, or `var.host_project_id`) argument on each cross-project resource. Do NOT introduce `alias = "host"` provider blocks.

**Rationale**:
- The `hashicorp/google` provider lets any project-scoped resource override the provider's default project with a resource-level `project = "..."` argument. This is the Google-documented idiomatic way to target a different project within the same module.
- Provider aliases would require every caller of these modules to also configure a matching aliased provider, turning a backwards-compatible additive change into a breaking interface change.
- The repo already uses this pattern: `terraform/modules/vpc-sc/main.tf` scopes to `host_project_number` inside a single dynamic block without aliases (`terraform/modules/vpc-sc/main.tf:114-120`). Following precedent keeps mental overhead low.
- Constitution Principle III (Simplicity Over Abstraction) favours the minimal change that works.

**Alternatives considered**:
- **`configuration_aliases` with `provider = google.host` blocks**: Rejected. Forces every consuming environment to declare an aliased provider, breaks the single-project default, and adds indirection for a boundary that only a handful of resources cross.
- **Introduce a `shared-vpc-host` wrapper module**: Rejected. A wrapper sits between the root module and the existing modules, which (a) is a new layer of abstraction that Principle III disallows without a concrete current need, (b) duplicates the interface surface, and (c) makes single-project deployments pay the complexity tax.

---

## R2. Where the PSC firewall rule should live under Shared VPC

**Decision**: The PSC firewall (`google_compute_firewall.allow_psc_agent_engine`) lives on the project that owns the VPC — the host project in Shared VPC mode, the service project in single-project mode. It uses the same `local.subnet_project` as the subnet.

**Rationale**:
- `google_compute_firewall` requires the `project` argument to match the project that owns the `network`. The VPC lives in the host project under Shared VPC, so the firewall must also live there. Creating it in the service project would fail with `The resource 'projects/<service>/global/networks/<vpc>' was not found`.
- Grouping subnet + firewall under the same `local.subnet_project` is the simplest, least-surprising mapping and matches how Google Cloud Console represents Shared VPC firewall ownership (firewalls are listed under the host project).
- In single-project mode (`host_project_id == "" || host_project_id == project_id`), this resolves back to the service project — no behaviour change.

**Alternatives considered**:
- **Keep firewall in `project_id` always**: Rejected. Plan-time failure in Shared VPC: the network reference is cross-project.
- **Split into two firewall rules, one per project**: Rejected. Redundant — only one firewall is needed and it must live with the VPC.

---

## R3. How to avoid redundant cross-project IAM bindings when `host_project_id == project_id`

**Decision**: Guard cross-project IAM resources with `count = var.host_project_id != "" && var.host_project_id != var.project_id ? 1 : 0`. Keep the existing service-project `google_project_iam_member` resources unconditional.

**Rationale**:
- The service-project bindings (current behaviour) are always required: the Vertex AI Service Agent needs `compute.networkAdmin` on the service project (for the network attachment) and `modelarmor.user` on the service project regardless of VPC topology.
- When `host_project_id == project_id`, a second binding on the same project with the same role + member would be a functional no-op (GCP de-duplicates) but clutters `terraform plan` and creates resource drift noise. Skipping the resource entirely is cleaner.
- When `host_project_id == ""`, single-project mode is implied — no cross-project grant needed.

**Alternatives considered**:
- **Always create the cross-project binding, relying on GCP idempotency**: Rejected. Creates two resources in the plan output that claim the same state; confuses operators and breaks `terraform plan` no-op expectations for the single-project upgrade path.
- **Move the existing bindings to `local.subnet_project`**: Rejected. That would MOVE `compute.networkUser` off the service project, which is not what Google recommends (network-attachment access needs it on the service project too). Additive cross-project bindings preserve both grants.

---

## R4. API enablement strategy across projects

**Decision**: Each module enables the APIs it depends on against `local.subnet_project` / `local.zone_project` (i.e., wherever the module's primary cross-project resource is). `pattern-b-agent-engine` continues to enable service-project APIs as-is and does NOT try to enable APIs on the host project.

**Rationale**:
- `networking` needs `compute.googleapis.com` on the subnet project — in Shared VPC that's the host project.
- `cloud-dns` needs `dns.googleapis.com` on the zone project — in Shared VPC that's the host project.
- `pattern-b-agent-engine` enables service-project APIs (`aiplatform.googleapis.com`, `discoveryengine.googleapis.com`, `storage.googleapis.com`, `networksecurity.googleapis.com`, `certificatemanager.googleapis.com`) which are independent of VPC topology. It does not need to touch host-project APIs because the host project's Compute API is already enabled by the `networking` module, and DNS API by `cloud-dns`.
- If the applying principal lacks `serviceusage.services.enable` on the host project, the `google_project_service` resource will fail with a clear error. That is the correct behaviour per the spec edge cases ("fail fast with a clear error").

**Alternatives considered**:
- **Require operators to enable host-project APIs out-of-band**: Rejected. That's a hidden prerequisite. The `dev` environment already treats in-module API enablement as part of its contract (see PR #27, commit `50463bf`), and staging should match for consistency.

---

## R5. Integration-test shape for resource placement assertions

**Decision**: Add `tests/integration/test_shared_vpc_placement.py` that (a) runs `terraform init -backend=false` + `terraform plan -out=tfplan -var host_project_id=HOST` inside a disposable temp harness root module that consumes each of the three modules with synthetic inputs, (b) runs `terraform show -json tfplan`, (c) parses the JSON and asserts specific `planned_values.root_module.child_modules[*].resources[*].values.project` values match expectations for both the single-project and Shared VPC modes.

**Rationale**:
- `terraform plan -json` is the official machine-readable interface for inspecting planned resource state. Parsing it is robust to HCL refactors as long as the resource addresses and the `project` attribute stay the same.
- The existing `tests/integration/test_terraform_validate.py` already uses `subprocess` + `terraform init -backend=false` — this re-uses that pattern and requires no new dependencies.
- A harness root module (created under `tests/integration/fixtures/shared_vpc_harness/`) isolates the test from the real staging/dev root modules, so flipping `host_project_id` in a test does not risk applying against a live environment.
- The test runs credential-free because `terraform plan` with synthetic project IDs resolves only up to "what Terraform would create" — the offline plan with `-refresh=false` does not call GCP.

**Alternatives considered**:
- **Parse HCL directly with `python-hcl2`**: Rejected. Parsing raw HCL would miss the computed `project` attribute when it's derived from a `local`. Only `plan -json` reflects Terraform's resolved view.
- **Use `terraform-compliance` / `terratest`**: Rejected. New dependencies for a narrow assertion; `subprocess` + the stdlib `json` module is sufficient.

---

## R6. Migration path for existing single-project deployments

**Decision**: No automatic migration. The spec marks migration from single-project to Shared VPC as out of scope (see spec Assumptions). Document a manual `terraform state mv` + firewall recreation path in the staging README, and surface the "no-op on re-apply" guarantee only for deployments that do NOT change `host_project_id`.

**Rationale**:
- Auto-migration would require moving `google_compute_subnetwork.psc_agent_engine` from one project to another — Terraform treats a `project` change as a destroy-and-recreate, and subnet destruction deletes in-use network attachments. This is data-losing and must be an informed human decision.
- The spec (FR-016, SC-002) only requires no-op for an unchanged-topology upgrade. Upgrading AND flipping topology in the same run is an explicitly unsupported transition.

**Alternatives considered**:
- **`moved` blocks in HCL**: Rejected. `moved` blocks rename state addresses within a module; they do not support changing the `project` of a resource. Google provider's `project` is part of the resource ID, so Terraform will always plan a replace.
- **State surgery helper script**: Rejected. Out of scope per spec. If it becomes a real customer need, it warrants its own feature with its own test plan.

---

## Summary

| Area | Decision | Impact |
|------|----------|--------|
| Cross-project targeting | Explicit `project = ...` per resource; no provider aliases | Backwards-compatible, minimal new surface |
| Firewall placement | Follows the VPC (host in Shared VPC, service in single-project) | Matches GCP constraints; no new var needed |
| IAM bindings | Additive, `count`-gated on real cross-project | Clean plan output; no redundant grants |
| API enablement | In each module, against the module's target project | Self-contained; fails fast on missing host IAM |
| Placement tests | `terraform plan -json` parsed in pytest | No new deps; robust to HCL refactors |
| Migration | Manual, documented | Avoids destructive auto-migration; matches spec scope |

All Phase-0 unknowns are resolved. Proceed to Phase 1.
