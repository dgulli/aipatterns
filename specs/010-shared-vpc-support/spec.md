# Feature Specification: Full Shared VPC Support for AI Platform Modules

**Feature Branch**: `010-shared-vpc-support`
**Created**: 2026-04-22
**Status**: Draft
**Input**: GitHub issue #28 — "Full Shared VPC support for AI Platform modules (follow-up to #27)"

## Context

The `terraform/environments/staging/` environment is the reference for deploying the AI Platform into an **existing VPC**. It currently supports Shared VPC *topology* (a `network_self_link` pointing at a host project's VPC applies successfully), but the underlying modules are not yet Shared-VPC-aware:

- The PSC subnet is created in the service project; it should be created in the host project.
- The private DNS zone is created in the service project; it should be created in the host project so all service projects can peer to it.
- Cross-project IAM bindings (`compute.networkUser`, `dns.peer`) for the Vertex AI Service Agent on the host project are missing.

The staging environment already declares `var.host_project_id` and a `local.effective_host_project_id` helper as a forward-compatibility hook (`terraform/environments/staging/variables.tf:17-22,61-63`). This feature delivers the module-level refactors that make that hook load-bearing.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Deploy AI Platform into a Shared VPC with host-project resources (Priority: P1)

A platform engineer at a Shared VPC–native customer deploys the AI Platform into a service project whose networking is provided by a host project. They expect the PSC subnet, DNS zone, and required IAM grants to land in the host project where they belong, with only the Agent Engine runtime resources (and the network attachment) remaining in the service project.

**Why this priority**: This is the explicit outcome the issue requires. Without it, Shared VPC deployments misplace host-project resources into the service project and require manual remediation.

**Independent Test**: In a developer-controlled sandbox GCP org (org and project IDs **supplied out-of-band via env vars or an uncommitted `terraform.tfvars` — never hard-coded in the repo**), provision a host project with a VPC and a separate service project. Apply staging against both with `host_project_id` set to the host project. Verify via `terraform state` and `gcloud` that:
- `google_compute_subnetwork.psc_agent_engine` is in the host project.
- `google_dns_managed_zone.agent_internal` is in the host project.
- `compute.networkUser` and `dns.peer` are granted to the Vertex AI Service Agent on the host project.
- The network attachment is still in the service project.

**Acceptance Scenarios**:

1. **Given** a host project and a service project in the same org, **When** staging is applied with `host_project_id` set to the host project ID, **Then** the PSC subnet is created in the host project and the network attachment (which references it) is created in the service project.
2. **Given** the same setup, **When** staging applies, **Then** the private DNS zone is created in the host project and is visible to the VPC in the host project.
3. **Given** the same setup, **When** staging applies, **Then** the Vertex AI Service Agent (of the service project) receives `roles/compute.networkUser` and `roles/dns.peer` on the host project.
4. **Given** the applying principal lacks IAM permissions on the host project, **When** staging applies, **Then** the apply fails with a clear GCP permission error naming the host project, not a generic module error.

---

### User Story 2 — Preserve single-project deployments unchanged (Priority: P1)

A developer running `terraform/environments/dev/` (single-project, self-contained) or a staging deployment without `host_project_id` set expects behaviour identical to today: subnet, DNS zone, and IAM bindings all land in `var.project_id`.

**Why this priority**: Backwards compatibility is mandatory — `dev` is actively used for quick iteration, and staging's single-project mode must continue to work for customers who consolidate VPC and workloads in one project.

**Independent Test**: Run `terraform plan` and `terraform apply` against dev and against staging without setting `host_project_id`. Verify state and resource placement match main's behaviour.

**Acceptance Scenarios**:

1. **Given** `host_project_id` is unset (empty string) on the networking module, **When** `terraform plan` runs, **Then** the plan shows no changes in resource placement vs. current main for a single-project deployment.
2. **Given** the same setup on cloud-dns and pattern-b-agent-engine, **When** `terraform plan` runs, **Then** all resources continue to target `var.project_id`.
3. **Given** a re-apply on an already-deployed single-project environment after upgrading to the new module version, **When** `terraform plan` runs, **Then** the plan reports no resource moves, replaces, or destroys.

---

### User Story 3 — Documentation reflects the implemented pattern (Priority: P2)

A platform engineer reading the staging README or the 009 networking briefing wants to know the *current* supported pattern for Shared VPC, not a list of caveats describing missing support.

**Why this priority**: Documentation drift is a known pain point; the briefing and README both explicitly call out this limitation today. Updating them is part of the "done" definition.

**Independent Test**: Read `terraform/environments/staging/README.md` and `specs/009-vertex-ai-networking-briefing/briefing.md` after the change. Confirm the Shared VPC considerations section no longer lists the 5 caveats and that the diagram/prose matches the implemented resource placement.

**Acceptance Scenarios**:

1. **Given** the module refactor has merged, **When** a reader opens the staging README, **Then** the "Shared VPC Considerations" section describes the implemented pattern and lists only genuinely remaining limitations (if any).
2. **Given** the same merge, **When** a reader opens `briefing.md` §2.3, **Then** the topology diagram matches where resources actually land.

---

### Edge Cases

- **`host_project_id == project_id`**: Treated as single-project mode. The subnet, DNS zone, and IAM bindings all live in `project_id`; no cross-project bindings are created (they would be redundant).
- **`host_project_id` empty string vs. unset**: Both must be treated as "single-project mode" to preserve the existing `terraform.tfvars` defaults.
- **Host project has Compute API disabled**: Apply must fail fast with a clear error. The networking module should not silently succeed with partial resources.
- **Host project APIs toggle**: The `google_project_service` resource for `compute.googleapis.com` is currently enabled against the service project; in Shared VPC, the host project's Compute API must be enabled too. This feature must enable it on the subnet project (`local.subnet_project`) to keep the module self-sufficient.
- **Applying principal has service-project IAM but not host-project IAM**: Apply fails. The modules do NOT try to auto-grant themselves host-project IAM; that is a prerequisite step.
- **Pre-existing resources in service project (migration)**: Out of scope — customers on an already-misconfigured deployment need a documented migration (state move or destroy+recreate). The modules will not attempt auto-migration.
- **Multiple service projects peering to the same host-project DNS zone**: Supported — the zone's `private_visibility_config` already accepts the host project's network URL; service-project-specific peering zones (if needed) are set up separately by consuming teams.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The `networking` module MUST accept a new `host_project_id` input (string, default `""`).
- **FR-002**: When `host_project_id` is non-empty and different from `project_id`, the `networking` module MUST create `google_compute_subnetwork.psc_agent_engine` in the host project.
- **FR-003**: When `host_project_id` is empty or equal to `project_id`, the `networking` module MUST create the PSC subnet in `project_id` (current behaviour).
- **FR-004**: The `networking` module MUST keep `google_compute_network_attachment.agent_engine` in `project_id` (service project) regardless of `host_project_id`.
- **FR-005**: The `networking` module MUST enable `compute.googleapis.com` on whichever project hosts the subnet (service project in single-project mode; host project in Shared VPC mode).
- **FR-006**: The PSC firewall rule MUST be created on whichever project owns the VPC (the host project, or the service project in single-project mode). In Shared VPC, firewall rules live with the network in the host project.
- **FR-007**: The `cloud-dns` module MUST accept a new `host_project_id` input (string, default `""`).
- **FR-008**: When `host_project_id` is non-empty and different from `project_id`, the `cloud-dns` module MUST create `google_dns_managed_zone.agent_internal` in the host project.
- **FR-009**: When `host_project_id` is empty or equal to `project_id`, the `cloud-dns` module MUST create the DNS zone in `project_id` (current behaviour).
- **FR-010**: The `cloud-dns` module MUST enable `dns.googleapis.com` on the project hosting the zone.
- **FR-011**: The `pattern-b-agent-engine` module MUST accept a new `host_project_id` input (string, default `""`).
- **FR-012**: When `host_project_id` is non-empty and different from `project_id`, the `pattern-b-agent-engine` module MUST also grant `roles/compute.networkUser` to the Vertex AI Service Agent on the host project (via an additional cross-project binding).
- **FR-013**: When `host_project_id` is non-empty and different from `project_id`, the `pattern-b-agent-engine` module MUST also grant `roles/dns.peer` to the Vertex AI Service Agent on the host project.
- **FR-014**: All existing IAM bindings on `project_id` in `pattern-b-agent-engine` MUST remain, regardless of `host_project_id`. Cross-project bindings are additive, not replacements.
- **FR-015**: The `terraform/environments/staging/main.tf` root module MUST wire `local.effective_host_project_id` through to the networking, cloud-dns, and pattern-b-agent-engine modules.
- **FR-016**: When staging is applied with `host_project_id` unset, the resulting plan MUST be a no-op against a previously-applied single-project staging deployment.
- **FR-017**: The `terraform/environments/staging/README.md` "Shared VPC Considerations" section MUST be updated to reflect the implemented pattern and remove resolved caveats.
- **FR-018**: `specs/009-vertex-ai-networking-briefing/briefing.md` §2.3 MUST be updated to reflect the implemented Shared VPC resource placement.
- **FR-019**: All three modified modules MUST pass `terraform validate` and `terraform fmt -check` after the change.
- **FR-020**: The `tests/integration/` suite MUST include assertions that, given a non-empty `host_project_id`, the planned `project` attribute on the PSC subnet, DNS zone, and cross-project IAM bindings targets the host project.

### Key Entities

- **Subnet project**: Either the service project (`project_id`) or the host project (`host_project_id`). Derived via `local.subnet_project = var.host_project_id != "" ? var.host_project_id : var.project_id` (or equivalent) inside each module that now has a dual-project concern.
- **Network attachment project**: Always the service project. This is intentional per Google's recommended Shared VPC pattern — the network attachment is a service-project-side construct that references a host-project subnet.
- **Vertex AI Service Agent**: The Google-managed service account (`service-<project_number>@gcp-sa-aiplatform.iam.gserviceaccount.com`) belonging to the service project. In Shared VPC, it needs network and DNS IAM on the host project in addition to the service project.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A `terraform apply` of staging in a real two-project Shared VPC setup (target sandbox org/project IDs supplied via env vars or an uncommitted tfvars file) creates the subnet and DNS zone in the host project, and the Vertex AI SA IAM grants on both projects, in one run with no manual remediation.
- **SC-002**: `terraform plan` on an existing single-project deployment after upgrading reports zero resource changes (no moves, no replaces, no destroys).
- **SC-003**: `terraform validate` and `terraform fmt -check -recursive` pass on all three modified modules and the staging environment.
- **SC-004**: The briefing and staging README are updated in the same PR such that no open reference to "currently the service project" placement remains for these resources.
- **SC-005**: CI (`ci.yml`) passes on the feature branch before merge.

## Assumptions

- The `terraform/environments/dev/` environment stays in single-project mode and does NOT set `host_project_id`. It should continue to work unchanged.
- The provider block for `google` and `google-beta` in staging does not need dual-project configuration — the providers are initialized with `project = var.project_id`, and cross-project resources set `project = local.subnet_project` (or equivalent) explicitly on each resource. No additional provider aliases are required.
- The customer's Shared VPC host project already has the Compute and DNS APIs enabled or the applying principal has permission to enable them. If neither is true, failure is expected and surfaced.
- Migration from an already-applied single-project deployment to a Shared VPC deployment (moving the existing subnet/DNS zone to the host project) is explicitly out of scope. Customers in that position either `terraform state mv` manually or destroy+recreate; this is documented, not automated.
- The `vpc-sc` module already accepts `host_project_number` and is out of scope here — only networking, cloud-dns, and pattern-b-agent-engine are touched.
- The existing `local.effective_host_project_id` helper in `terraform/environments/staging/variables.tf` is the canonical way to pass the host project down into the modules; no new helper is introduced.
