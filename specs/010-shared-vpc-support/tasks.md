---
description: "Task list for 010-shared-vpc-support — derived from spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md"
---

# Tasks: Full Shared VPC Support for AI Platform Modules

**Input**: Design documents from `/specs/010-shared-vpc-support/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/ ✅, quickstart.md ✅

**Tests**: REQUIRED. Spec FR-020 mandates integration tests for resource placement; constitution §IV mandates TDD for Python. The `test_shared_vpc_placement.py` tests are written in Phase 2 (foundational) so they FAIL first, then pass after US1 implementation.

**Organization**: Tasks are grouped by user story. US1 (Shared VPC mode) is the MVP. US2 (backwards compatibility) primarily delivers validation on top of US1's implementation. US3 is docs.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Parallelizable — different files, no dependencies on incomplete tasks
- **[Story]**: Maps task to a user story (US1, US2, US3). Omitted for Setup, Foundational, and Polish.
- File paths are absolute from the repo root.

## Real-GCP Test Target (developer-supplied, NOT committed)

Several tasks below run against a real sandbox GCP org to validate end-to-end behaviour. The sandbox's org/project IDs MUST remain uncommitted. Supply them to the developer's local shell via one of:

**Option A — env vars** (preferred for ad-hoc plan/apply):

```bash
export TF_VAR_project_id="<your-service-project>"
export TF_VAR_host_project_id="<your-host-project>"
export TF_VAR_network_self_link="projects/<your-host-project>/global/networks/<vpc>"
```

**Option B — local-only tfvars file** (preferred for the full quickstart walkthrough):

```bash
# terraform/environments/staging/terraform.tfvars
# ↑ already matched by .gitignore rule `*.tfvars` (except `*.tfvars.example`)
project_id        = "<your-service-project>"
host_project_id   = "<your-host-project>"
network_self_link = "projects/<your-host-project>/global/networks/<vpc>"
```

When running the real-GCP tasks (T024, T029, T030, T036), never commit the tfvars file and never write the IDs into this spec, the plan, or any PR description that is part of the repo.

## Path Conventions

- Terraform modules: `terraform/modules/<name>/main.tf`
- Staging environment: `terraform/environments/staging/`
- Integration tests: `tests/integration/`
- Specs/docs: `specs/<feature>/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Scaffold the test harness and test file used by both US1 and US2.

- [X] T001 Create directory `tests/integration/fixtures/shared_vpc_harness/` for the disposable Terraform root module used by placement tests
- [X] T002 [P] Create `tests/integration/fixtures/shared_vpc_harness/main.tf` that consumes `networking`, `cloud-dns`, and `pattern-b-agent-engine` modules with synthetic inputs and surfaces `host_project_id` as a variable (per research.md R5)
- [X] T003 [P] Create `tests/integration/fixtures/shared_vpc_harness/versions.tf` pinning `hashicorp/google ~> 6.0` and `hashicorp/google-beta ~> 6.0`, `terraform >= 1.5`
- [X] T004 [P] Create empty test module file `tests/integration/test_shared_vpc_placement.py` with pytest imports, `HAS_TERRAFORM` skip marker, and a helper `_run_plan(host_project_id: str | None) -> dict` that runs `terraform init -backend=false && terraform plan -out=tfplan -var=...` and returns parsed `terraform show -json tfplan` output (matches research.md R5)

**Checkpoint**: Test fixtures exist; harness root module validates (before any module refactor — initially the harness targets existing module interfaces and should pass `terraform init`/`validate`).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Add the new `host_project_id` input variable and `is_shared_vpc` local to each of the three modules **as additive, behaviour-preserving scaffolding**. Plus: write the failing integration tests that will drive US1 implementation (TDD).

⚠️ CRITICAL: No US1 or US2 work can begin until this phase is complete. After this phase, all three modules still behave identically to main — only the input surface is extended.

- [X] T005 Add the following `variable` to `terraform/modules/networking/main.tf`:
    ```hcl
    variable "host_project_id" {
      description = "VPC host project ID. Leave empty (default) for single-project deployments. Set to the host project ID for Shared VPC."
      type        = string
      default     = ""
      validation {
        # Empty string is REQUIRED — it is the default and the single-project signal.
        condition     = var.host_project_id == "" || can(regex("^[a-z][a-z0-9-]{4,28}[a-z0-9]$", var.host_project_id))
        error_message = "host_project_id must be empty or a valid GCP project ID (6-30 chars, lowercase letters/digits/hyphens)."
      }
    }
    ```
- [X] T006 Add the following `locals` block to `terraform/modules/networking/main.tf`:
    ```hcl
    locals {
      is_shared_vpc  = var.host_project_id != "" && var.host_project_id != var.project_id
      subnet_project = local.is_shared_vpc ? var.host_project_id : var.project_id
    }
    ```
- [X] T007 [P] Apply the same `variable` block from T005 to `terraform/modules/cloud-dns/main.tf`, and add `locals { is_shared_vpc = ..., zone_project = local.is_shared_vpc ? var.host_project_id : var.project_id }` (parallel to T005/T006; different file).
- [X] T008 [P] Apply the same `variable` block from T005 to `terraform/modules/pattern-b-agent-engine/main.tf`, and add `locals { is_shared_vpc = var.host_project_id != "" && var.host_project_id != var.project_id }` (no derived project local needed here — the cross-project IAM resources use `var.host_project_id` directly with `count = local.is_shared_vpc ? 1 : 0`).
- [X] T009 Extend the fixture harness `tests/integration/fixtures/shared_vpc_harness/main.tf` to pass `host_project_id = var.host_project_id` into all three modules
- [X] T010 Write failing tests in `tests/integration/test_shared_vpc_placement.py`:
  - `test_shared_vpc_subnet_in_host_project` — asserts `module.networking.google_compute_subnetwork.psc_agent_engine.project == "<host>"` when `host_project_id` is set
  - `test_shared_vpc_firewall_in_host_project` — same for firewall
  - `test_shared_vpc_network_attachment_in_service_project` — asserts attachment `project == "<service>"` regardless of mode
  - `test_shared_vpc_dns_zone_in_host_project` — same for DNS zone
  - `test_shared_vpc_cross_project_network_iam_exists` — asserts the `vertex_ai_service_agent_network_host[0]` IAM member exists and targets host project
  - `test_shared_vpc_cross_project_dns_peer_iam_exists` — same for `dns_peer_host`
  - `test_service_project_iam_preserved` (covers FR-014) — asserts all four pre-existing addresses (`vertex_ai_service_agent_network`, `_network_attachment`, `_dns_peer`, `_modelarmor`) target `project_id` under BOTH `host_project_id=""` and `host_project_id="<host>"` plan runs. This test should PASS in Phase 2 (current main already behaves this way) and continue to pass after US1 implementation.
- [X] T011 Run `pytest tests/integration/test_shared_vpc_placement.py -v` and confirm the six Shared-VPC-mode tests FAIL and the preservation test PASSES. Document in PR description.
- [X] T012 Run `terraform validate` on all three modules via existing `tests/integration/test_terraform_validate.py` — confirm variable additions do not break validation

**Checkpoint**: All three modules accept `host_project_id` but do not yet act on it. Failing placement tests exist and prove the gap US1 will close. Single-project behaviour is still byte-identical to main.

---

## Phase 3: User Story 1 — Shared VPC mode with host-project resources (Priority: P1) 🎯 MVP

**Goal**: When `host_project_id` is set and distinct from `project_id`, the PSC subnet, PSC firewall, and private DNS zone are created in the host project, and cross-project `compute.networkUser` + `dns.peer` bindings are added for the service project's Vertex AI Service Agent on the host project. The network attachment and service-project IAM bindings remain unchanged.

**Independent Test**: With the fixture harness, run `terraform plan -var=host_project_id=acme-host -var=project_id=acme-service ...`, then `terraform show -json` and verify the six placement assertions from T010 pass. Then end-to-end: `terraform apply` in a developer sandbox org (IDs supplied via env vars / local tfvars per the "Real-GCP Test Target" section above) against a real two-project Shared VPC and verify via `gcloud` that resources landed where expected (quickstart.md §5).

### Implementation for User Story 1

- [X] T013 [US1] Update `google_project_service.compute` in `terraform/modules/networking/main.tf` to set `project = local.subnet_project`
- [X] T014 [US1] Update `google_compute_subnetwork.psc_agent_engine` in `terraform/modules/networking/main.tf` to set `project = local.subnet_project`
- [X] T015 [US1] Update `google_compute_firewall.allow_psc_agent_engine` in `terraform/modules/networking/main.tf` to set `project = local.subnet_project` (firewall follows VPC per research.md R2)
- [X] T016 [US1] Confirm `google_compute_network_attachment.agent_engine` in `terraform/modules/networking/main.tf` KEEPS `project = var.project_id` (no change; add inline comment citing contracts/networking-module.md invariant)
- [X] T017 [P] [US1] Update `google_project_service.dns` and `google_dns_managed_zone.agent_internal` in `terraform/modules/cloud-dns/main.tf` to set `project = local.zone_project` (parallel to T013–T016; different file)
- [X] T018 [P] [US1] Add cross-project IAM resource `google_project_iam_member.vertex_ai_service_agent_network_host` in `terraform/modules/pattern-b-agent-engine/main.tf`: `count = local.is_shared_vpc ? 1 : 0`, `project = var.host_project_id`, `role = "roles/compute.networkUser"`, same member expression as the existing service-project binding (parallel to T013–T017; different file)
- [X] T019 [P] [US1] Add cross-project IAM resource `google_project_iam_member.vertex_ai_service_agent_dns_peer_host` in `terraform/modules/pattern-b-agent-engine/main.tf`: `count = local.is_shared_vpc ? 1 : 0`, `project = var.host_project_id`, `role = "roles/dns.peer"` (parallel to T018; same file but independent resource block — add sequentially if file edit conflicts)
- [X] T020 [US1] Wire `local.effective_host_project_id` into `module.networking`, `module.cloud_dns`, and `module.pattern_b` in `terraform/environments/staging/main.tf` (adds `host_project_id = local.effective_host_project_id` to each module block)
- [X] T021 [US1] Run `pytest tests/integration/test_shared_vpc_placement.py -v` and confirm all seven Phase-2 tests from T010 now PASS — the six Shared-VPC-mode tests flip to green, and `test_service_project_iam_preserved` stays green (proves FR-014 was not regressed). Depends on T013–T020.
- [X] T022 [US1] Run `terraform validate` across all modules and `terraform/environments/staging/` — confirm no validation errors
- [X] T023 [US1] Run `terraform fmt -check -recursive terraform/` — fix any formatting issues
- [ ] T024 [US1] **Real-GCP smoke test (Shared VPC mode)** — apply `terraform/environments/staging/` against a developer-sandbox host+service project pair (IDs from `TF_VAR_*` env vars or uncommitted `terraform.tfvars`; see "Real-GCP Test Target"). Run the exact `gcloud` commands from `quickstart.md §5` and verify each expected field:
  - `gcloud compute networks subnets describe psc-agent-engine-subnet --region=<REGION> --project=<HOST>` → expect `purpose: PRIVATE` and `network: projects/<HOST>/global/networks/<vpc>`
  - `gcloud dns managed-zones describe agent-engine-internal --project=<HOST>` → expect `visibility: private` and `dnsName: agents.internal.`
  - `gcloud compute network-attachments describe agent-engine-network-attachment --region=<REGION> --project=<SERVICE>` → expect `subnetworks[0]` contains `projects/<HOST>/...` (proves the service-project attachment references the host-project subnet)
  - `gcloud projects get-iam-policy <HOST>` filtered to `serviceAccount:service-*@gcp-sa-aiplatform.iam.gserviceaccount.com` → expect `roles/compute.networkUser` AND `roles/dns.peer` both present
  - Attempt the apply once with the applying principal's `serviceusage` permission on `<HOST>` revoked (if feasible in the sandbox) and confirm it fails with a GCP permission error naming `<HOST>` — validates the edge case "Host project has Compute API disabled" (spec.md edge cases; addresses C3).
  Attach redacted output (real IDs replaced with `<HOST>` / `<SERVICE>`) to the PR description.

**Checkpoint**: US1 is complete and independently testable. `terraform apply` with `host_project_id` set produces the target Shared VPC topology.

---

## Phase 4: User Story 2 — Preserve single-project deployments unchanged (Priority: P1)

**Goal**: Existing single-project deployments (`dev` env; staging without `host_project_id`) upgrade to the new module version with zero state churn — no moves, no replaces, no destroys.

**Independent Test**: Run `terraform plan` against `terraform/environments/dev/` after the module refactor and expect `No changes`. In the fixture harness, run `_run_plan(host_project_id="")` and `_run_plan(host_project_id="acme-service")` (equal to project_id) and assert all resources target the service project.

### Implementation for User Story 2

- [X] T025 [P] [US2] Add test `test_single_project_subnet_in_service_project` to `tests/integration/test_shared_vpc_placement.py`: runs plan with `host_project_id=""`, asserts subnet, firewall, DNS zone all target service project
- [X] T026 [P] [US2] Add test `test_single_project_no_cross_project_iam` to `tests/integration/test_shared_vpc_placement.py`: runs plan with `host_project_id=""`, asserts `vertex_ai_service_agent_network_host` and `..._dns_peer_host` do NOT appear in the plan (count resolves to 0)
- [X] T027 [P] [US2] Add test `test_host_equals_service_is_single_project` to `tests/integration/test_shared_vpc_placement.py`: runs plan with `host_project_id == project_id`, same assertions as T025 + T026 (edge case from spec)
- [X] T028 [US2] Run `pytest tests/integration/test_shared_vpc_placement.py -v` — confirm all new tests pass
- [ ] T029 [US2] Run `cd terraform/environments/dev && terraform init -backend=false && terraform validate` plus an offline `terraform plan` against the developer sandbox project (project ID supplied via `TF_VAR_project_id` env var, never hard-coded) — confirm the dev env still validates and plans cleanly with the updated modules
- [ ] T030 [US2] **Upgrade-path real-GCP no-op plan** (authoritative test for FR-016 / SC-002). Procedure:
  1. From `main` in a scratch worktree, `terraform apply` `terraform/environments/staging/` with `host_project_id=""` (single-project mode) against the developer sandbox project — IDs via `TF_VAR_*` env vars or uncommitted `terraform.tfvars`; see "Real-GCP Test Target" above.
  2. Switch that worktree to the `010-shared-vpc-support` branch (module code updates; tfvars unchanged).
  3. Run `terraform init -upgrade && terraform plan` with the same tfvars.
  4. Assert the plan output is literally `No changes. Your infrastructure matches the configuration.` (zero add / change / destroy).
  5. `terraform destroy` to clean up.
  6. Attach the redacted plan output to the PR as evidence for SC-002.

**Checkpoint**: Backwards compatibility is proven. Single-project deployments upgrade cleanly.

---

## Phase 5: User Story 3 — Documentation reflects the implemented pattern (Priority: P2)

**Goal**: The staging README and the 009 networking briefing §2.3 no longer describe Shared VPC support as a known limitation. They describe the implemented pattern.

**Independent Test**: Read `terraform/environments/staging/README.md` — confirm the "Shared VPC Considerations" section lists implementation details (not caveats). Read `specs/009-vertex-ai-networking-briefing/briefing.md` §2.3 — confirm prose matches the diagram and matches real resource placement.

### Implementation for User Story 3

- [X] T031 [P] [US3] Rewrite the "Shared VPC Considerations" section in `terraform/environments/staging/README.md`:
  - Replace the five-item "not yet implemented" list with a short "Implemented pattern" subsection describing what lives in the host project vs. service project
  - Add a "Prerequisites (IAM + APIs on host project)" subsection listing the roles from `quickstart.md §2`
  - Add a "Single-project vs Shared VPC decision" table showing when to set `host_project_id`
  - Remove "Full Shared VPC support is tracked as a follow-up module refactor" — link to PR #28 resolution instead
- [X] T032 [P] [US3] Update `specs/009-vertex-ai-networking-briefing/briefing.md` §2.3:
  - Confirm the Mermaid topology diagram remains accurate (spot-check: PSC Subnet and DNS Zone in HostProject, Network Attachment in ServiceProject — already correct per reference briefing.md:287-313)
  - Update the prose beneath the diagram to state the pattern is now implemented (remove any "currently" or "gap" language that refers to this topology)
  - Cross-reference issue #28 resolution in the change log section
- [X] T033 [P] [US3] Update `terraform/environments/staging/terraform.tfvars.example`:
  - Expand the "Shared VPC" comment to show a complete host-project example (both `host_project_id` and `network_self_link` set)
  - Add a one-line note directing readers to `specs/010-shared-vpc-support/quickstart.md` for the full deployment walkthrough

**Checkpoint**: All docs reflect the implemented pattern; no readers will encounter stale "not supported" caveats.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Final validation across all stories before merge.

- [X] T034 [P] Run the full `ci.yml`-equivalent local suite: `scripts/ci/lint.sh`, `scripts/ci/terraform_validate.sh`, `pytest tests/integration/` — all green
- [X] T035 [P] Run `terraform fmt -check -recursive terraform/` one final time to catch any drift introduced in Phases 3–5
- [ ] T036 **Real-GCP full quickstart walkthrough** — execute every step of `specs/010-shared-vpc-support/quickstart.md` (§§1–7, including teardown) against the developer sandbox org with a throwaway host project + service project. Project and org IDs come from `TF_VAR_*` env vars or an uncommitted `terraform.tfvars`; ensure no IDs leak into commits. Capture redacted command output and attach to the PR as the real-GCP e2e evidence (this is the authoritative test for SC-001).
- [ ] T037 Push the feature branch and confirm the GitHub Actions `ci.yml` workflow passes on the branch (constitution §VII DoD for CI tasks)
- [ ] T038 Open PR titled `feat: full Shared VPC support for AI Platform modules (closes #28)`; body links to `specs/010-shared-vpc-support/spec.md`, the plan, and the quickstart
- [ ] T039 Request review; after merge, update `CLAUDE.md` recent-changes section if not already auto-updated

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — starts immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS US1 and US2 (the placement tests and variable scaffolding are shared prerequisites).
- **US1 (Phase 3)**: Depends on Foundational. Can run in parallel with US3 (docs) if staffed.
- **US2 (Phase 4)**: Depends on Foundational AND US1 (cannot validate backwards compat until US1 resource changes are in place). US2 could technically run in parallel with US1 by writing tests ahead of time, but the tests in T025–T027 will only pass once US1 is applied, so order as written is simpler.
- **US3 (Phase 5)**: Depends on Foundational. Can run in parallel with US1 implementation — docs describe the pattern, which is defined in research.md and contracts regardless of whether implementation is done.
- **Polish (Phase 6)**: Depends on US1, US2, US3.

### User Story Dependencies

- **US1 (P1) 🎯 MVP**: Independent of US2 and US3. Delivers Shared VPC functionality on its own.
- **US2 (P1)**: Logical dependent of US1 (tests US1's backwards-compat property), but implementation-wise can be prepared in parallel.
- **US3 (P2)**: Logically independent — docs describe the design, not implementation progress.

### Within Each User Story

- Tests written and confirmed failing BEFORE implementation (Phase 2 delivers the failing tests for US1).
- Module resource changes before staging wiring.
- Staging wiring before end-to-end validation.
- Implementation before docs finalization (so docs reflect what actually shipped).

### Parallel Opportunities

**Within Phase 1 (Setup)**: T002, T003, T004 are in different files — run in parallel after T001.

**Within Phase 2 (Foundational)**: T007 and T008 touch different modules — run in parallel with T005/T006. T010 and T012 run independently after T005–T009.

**Within Phase 3 (US1)**: T017 (cloud-dns) and T018/T019 (pattern-b-agent-engine) are in different files than T013–T016 (networking) — all three module edits can proceed in parallel. T020 (staging wiring) depends on all three being complete.

**Within Phase 4 (US2)**: T025, T026, T027 are additions to the same test file but independent functions — they CAN be added in parallel if using distinct edit blocks. T029 (dev validation) is independent.

**Within Phase 5 (US3)**: T031, T032, T033 touch three different files — fully parallel.

**Across phases (with team capacity)**: US3 (docs) can run in parallel with US1 implementation once Phase 2 completes.

---

## Parallel Example: Phase 3 User Story 1

```bash
# After Foundational (Phase 2) completes, launch three module edits in parallel:
Task: "Edit terraform/modules/networking/main.tf — T013-T016 (subnet/firewall/API placement)"
Task: "Edit terraform/modules/cloud-dns/main.tf — T017 (zone/API placement)"
Task: "Edit terraform/modules/pattern-b-agent-engine/main.tf — T018-T019 (cross-project IAM)"

# Then serialize:
# T020 (staging wiring) — depends on all three above
# T021 (re-run placement tests — should all pass)
# T022–T024 (validate, fmt, e2e)
```

## Parallel Example: Phase 5 User Story 3

```bash
# Three docs, three files, fully parallel:
Task: "Rewrite Shared VPC section in terraform/environments/staging/README.md (T031)"
Task: "Update briefing.md §2.3 prose (T032)"
Task: "Update terraform.tfvars.example (T033)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (~4 tasks)
2. Complete Phase 2: Foundational — add variables, write failing tests (~8 tasks)
3. Complete Phase 3: User Story 1 — wire Shared VPC behaviour (~12 tasks)
4. **STOP and VALIDATE**: Run Shared VPC placement tests; deploy once in the developer sandbox org per quickstart.md (T024 smoke; T036 full walkthrough)
5. Ship MVP: Shared VPC support works; US2 (backwards-compat validation) and US3 (docs) can follow in the same PR or a follow-up

### Incremental Delivery

1. Setup + Foundational → foundation ready (single PR, lands on branch)
2. Add US1 → validate via placement tests + manual e2e → shipping-ready
3. Add US2 → validates backwards compat → tightens the guarantee
4. Add US3 → docs match code → no more "known limitation"
5. Polish → full CI green → merge

All five increments can land in a single PR (small feature), or split into two PRs if US1 needs urgent delivery ahead of docs.

### Single-Developer Strategy (likely for this feature)

One engineer, one PR:

1. Phase 1 + Phase 2 in one sitting
2. Phase 3 + Phase 4 in the next sitting (tests pass green)
3. Phase 5 + Phase 6 in a polish session before review

---

## Notes

- **[P] means independent**: Different files, no dependencies on incomplete tasks.
- **Each user story is independently testable**: US1 via the harness + placement tests; US2 via no-op plan + dev-env validation; US3 by inspection of docs.
- **Tests before implementation**: Phase 2 T010–T011 write and confirm failing tests before US1 resource edits.
- **Commit boundaries**: Commit after each phase checkpoint at minimum; smaller commits per task are welcome.
- **Avoid**: provider aliases, wrapper modules, cross-project helpers outside the three target modules (see research.md R1).
