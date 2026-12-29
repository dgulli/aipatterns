# Tasks: Vertex AI Networking Gap Implementation

**Input**: Design documents from `/specs/009-vertex-ai-networking-briefing/`
**Prerequisites**: plan.md, spec.md, research.md (R-6 gap analysis), briefing.md (Section 6 gaps)
**Context**: Implement the 9 infrastructure gaps identified in the briefing. Use Secure Web Proxy (SWP) for internet egress (cloud-native, user decision).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to

## User Story Mapping

The 9 gaps from the briefing map to 4 implementation stories:

| Story | Gaps | Focus |
|-------|------|-------|
| US1 | #1, #2, #9 | Model Armor production readiness (outbound path) |
| US2 | #3, #4 | VPC-SC ingress/egress policies (perimeter) |
| US3 | #5, #7, #8 | DNS peering IAM + PSC firewall + deploy script (inbound supporting) |
| US4 | #6 | Internet egress via Secure Web Proxy (new module) |

---

## Phase 1: Setup

**Purpose**: Validate current Terraform state and prepare for changes

- [X] T001 Run `terraform validate` on all modules under `terraform/modules/` to confirm current baseline is clean
- [X] T002 Run `terraform fmt -check -recursive` on `terraform/` to confirm formatting baseline

**Checkpoint**: All existing modules validate and format cleanly before changes begin

---

## Phase 2: Foundational (API Enablement)

**Purpose**: Enable GCP APIs required by new resources — blocks all user stories

- [X] T003 Add `google_project_service` for `networksecurity.googleapis.com` (Secure Web Proxy API) in `terraform/modules/pattern-b-agent-engine/main.tf` with `disable_on_destroy = false`
- [X] T004 Add `google_project_service` for `certificatemanager.googleapis.com` (Certificate Manager API, needed if SWP TLS inspection is used later) in `terraform/modules/pattern-b-agent-engine/main.tf` with `disable_on_destroy = false`

**Checkpoint**: APIs enabled — user story implementation can begin

---

## Phase 3: User Story 1 — Model Armor Production Readiness (Priority: P1)

**Goal**: Enable inline Model Armor screening for all Gemini `generateContent` calls via floor settings, grant required IAM, and enable Cloud Logging for audit.

**Independent Test**: `terraform validate` on `terraform/modules/model-armor/` and `terraform/modules/pattern-b-agent-engine/`; verify `roles/modelarmor.user` appears in plan output.

**Gaps addressed**: #1 (floor settings), #2 (modelarmor.user IAM), #9 (Cloud Logging)

### Implementation

- [X] T005 [P] [US1] Add `scripts/setup-model-armor-floor-settings.sh` — a Bash script (`set -euo pipefail`) that runs `gcloud model-armor floorsettings update --full-uri=projects/${PROJECT_ID}/locations/global/floorSetting --vertex-ai-enforcement-type=INSPECT_AND_BLOCK` and enables Cloud Logging via `curl -X PATCH` to the `modelarmor.googleapis.com` floor settings endpoint. Accept `PROJECT_ID` as the first positional argument. Include a `--dry-run` flag that prints the commands without executing.
- [X] T006 [P] [US1] Add `roles/modelarmor.user` IAM binding for the Vertex AI Service Agent in `terraform/modules/pattern-b-agent-engine/main.tf` — new `google_project_iam_member` resource granting `roles/modelarmor.user` to `serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com`, with `depends_on = [google_project_service.aiplatform]`
- [X] T007 [US1] Run `terraform validate` and `terraform fmt` on `terraform/modules/pattern-b-agent-engine/` to verify T006
- [X] T008 [US1] Run `shellcheck scripts/setup-model-armor-floor-settings.sh` to verify T005

**Checkpoint**: Model Armor floor settings script ready; IAM binding in place. Inline Gemini screening can be enabled per-project.

---

## Phase 4: User Story 2 — VPC-SC Ingress/Egress Policies (Priority: P1)

**Goal**: Add ingress and egress policies to the VPC-SC module so Agent Engine deployment works inside the perimeter and cross-project PSC communication is not blocked.

**Independent Test**: `terraform validate` on `terraform/modules/vpc-sc/`; verify ingress/egress blocks appear in plan output.

**Gaps addressed**: #3 (RE SA ingress), #4 (egress policy)

### Implementation

- [X] T009 [US2] Add new variables to `terraform/modules/vpc-sc/main.tf`: `var.reasoning_engine_sa_email` (string, Reasoning Engine Service Agent email), `var.host_project_number` (string, for egress policy target), `var.access_level_name` (string, Access Context Manager access level for corporate ingress)
- [X] T010 [US2] Add ingress policy block to the `google_access_context_manager_service_perimeter.ai_platform` resource in `terraform/modules/vpc-sc/main.tf` — two ingress policies: (1) FROM `var.access_level_name` TO all projects/all services; (2) FROM `var.reasoning_engine_sa_email` identity TO `storage.googleapis.com` and `artifactregistry.googleapis.com` services
- [X] T011 [US2] Add egress policy block to the same resource in `terraform/modules/vpc-sc/main.tf` — FROM any identity TO `var.host_project_number` project, `compute.googleapis.com` service, all methods
- [X] T012 [US2] Add `compute.googleapis.com` to the default `var.restricted_services` list in `terraform/modules/vpc-sc/main.tf`
- [X] T013 [US2] Run `terraform validate` and `terraform fmt` on `terraform/modules/vpc-sc/`

**Checkpoint**: VPC-SC module has ingress/egress policies. Perimeter can be enabled (still requires org-level Access Context Manager policy — remains commented out in dev).

---

## Phase 5: User Story 3 — DNS Peering IAM + PSC Firewall + Deploy Script (Priority: P1)

**Goal**: Grant `roles/dns.peer` to Vertex AI SA, add PSC firewall rule, and add `dns_peering_configs` support to the deploy script.

**Independent Test**: `terraform validate` on modified modules; `python -c "import ast; ast.parse(open('scripts/deploy_agent.py').read())"` to verify syntax.

**Gaps addressed**: #5 (dns.peer role), #7 (firewall), #8 (deploy script DNS peering)

### Implementation

- [X] T014 [P] [US3] Add `roles/dns.peer` IAM binding for the Vertex AI Service Agent in `terraform/modules/pattern-b-agent-engine/main.tf` — new `google_project_iam_member` resource granting `roles/dns.peer` to `serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com`, with `depends_on = [google_project_service.aiplatform]`
- [X] T015 [P] [US3] Add a firewall rule resource in `terraform/modules/networking/main.tf` — `google_compute_firewall` named `allow-psc-agent-engine` allowing TCP (all ports), UDP (all ports), and ICMP from a new `var.psc_allowed_source_ranges` variable (type `list(string)`, default `["10.0.0.0/8"]`) to the PSC subnet, on `var.network_self_link`
- [X] T016 [P] [US3] Add `--dns-domain`, `--dns-target-project`, and `--dns-target-network` CLI arguments to `scripts/deploy_agent.py`. When all three are provided and `network_attachment` is also set, include `dns_peering_configs` in `psc_interface_config` with those values. Update the `deploy_agent()` function signature to accept `dns_domain`, `dns_target_project`, `dns_target_network` parameters.
- [X] T017 [US3] Run `terraform validate` and `terraform fmt` on `terraform/modules/pattern-b-agent-engine/` and `terraform/modules/networking/`
- [X] T018 [US3] Run `ruff check scripts/deploy_agent.py` and `ruff format --check scripts/deploy_agent.py`

**Checkpoint**: DNS peering IAM in place, PSC firewall rule created, deploy script supports DNS peering config.

---

## Phase 6: User Story 4 — Internet Egress via Secure Web Proxy (Priority: P2)

**Goal**: Create a new Terraform module for Secure Web Proxy (SWP) that provides managed internet egress for PSC-connected Agent Engine workloads. Cloud-native alternative to a self-managed proxy VM.

**Independent Test**: `terraform validate` on `terraform/modules/secure-web-proxy/`; verify all resources appear in plan.

**Gaps addressed**: #6 (internet egress)

### Implementation

- [X] T019 [US4] Create `terraform/modules/secure-web-proxy/main.tf` with the following resources: (1) `google_project_service` for `networksecurity.googleapis.com` with `disable_on_destroy = false`; (2) `google_compute_subnetwork` for the SWP instance (regular subnet, not PSC, in `var.region` on `var.network_self_link`, CIDR from `var.swp_subnet_cidr` defaulting to `10.0.2.0/28`); (3) `google_network_security_gateway_security_policy` named `agent-egress-policy`; (4) `google_network_security_gateway_security_policy_rule` with a default-deny rule (priority 1000, `basicProfile = "DENY"`, `sessionMatcher = "true"`) and an allow rule for approved domains (priority 100, `basicProfile = "ALLOW"`, `sessionMatcher` using `host()` matching against `var.allowed_egress_domains` which defaults to `["graph.microsoft.com", "login.microsoftonline.com"]`); (5) `google_network_security_gateway` (the SWP instance itself) in explicit routing mode, referencing the policy and subnet, with `var.swp_ip_address` (optional, auto-assigned if empty)
- [X] T020 [US4] Add variables to `terraform/modules/secure-web-proxy/main.tf`: `var.project_id` (string), `var.region` (string, default `australia-southeast1`), `var.network_self_link` (string), `var.swp_subnet_cidr` (string, default `10.0.2.0/28`), `var.swp_ip_address` (string, default `""`), `var.allowed_egress_domains` (list of string, default `["graph.microsoft.com", "login.microsoftonline.com"]`)
- [X] T021 [US4] Add outputs to `terraform/modules/secure-web-proxy/main.tf`: `swp_ip_address` (the SWP instance IP — agents set `HTTP_PROXY`/`HTTPS_PROXY` to this), `swp_gateway_name`, `policy_name`
- [X] T022 [US4] Run `terraform validate` and `terraform fmt` on `terraform/modules/secure-web-proxy/`
- [X] T023 [US4] Add commented-out `module "secure_web_proxy"` block to `terraform/environments/dev/main.tf` referencing `../../modules/secure-web-proxy` with `project_id`, `region`, `network_self_link` variables, and a comment explaining it should be uncommented after validating SWP works with Agent Engine PSC interfaces in non-prod

**Checkpoint**: SWP module created and validates. Wired (commented out) in dev environment. Ready for non-prod validation.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Validation, documentation, and formatting across all changes

- [X] T024 [P] Run `terraform validate` on every module under `terraform/modules/` to confirm no regressions
- [X] T025 [P] Run `terraform fmt -recursive` on `terraform/` and verify no formatting changes needed
- [X] T026 [P] Run `shellcheck scripts/setup-model-armor-floor-settings.sh`
- [X] T027 [P] Run `ruff check scripts/deploy_agent.py && ruff format --check scripts/deploy_agent.py`
- [X] T028 Update `specs/009-vertex-ai-networking-briefing/briefing.md` Section 6 gap table — mark gaps #1-#9 as addressed with implementation references
- [X] T029 Run `terraform validate` and `terraform fmt` on `terraform/environments/dev/` to confirm dev wiring is clean

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 — enables APIs needed by US4
- **US1 (Phase 3)**: Depends on Phase 1 only — Model Armor changes are independent
- **US2 (Phase 4)**: Depends on Phase 1 only — VPC-SC module changes are independent
- **US3 (Phase 5)**: Depends on Phase 1 only — DNS/firewall/deploy changes are independent
- **US4 (Phase 6)**: Depends on Phase 2 (API enablement) — new SWP module needs `networksecurity.googleapis.com`
- **Polish (Phase 7)**: Depends on all user stories complete

### User Story Dependencies

- **US1** (Model Armor): Independent — modifies `pattern-b-agent-engine` (IAM only) and adds a new script
- **US2** (VPC-SC): Independent — modifies `vpc-sc` module only
- **US3** (DNS/Firewall/Deploy): Independent — modifies `pattern-b-agent-engine` (IAM), `networking` (firewall), `deploy_agent.py`
- **US4** (SWP): Independent — creates new module `secure-web-proxy`, touches `dev/main.tf`

**Note**: US1 and US3 both add IAM bindings to `pattern-b-agent-engine/main.tf` but to different resources — they can still run in parallel as long as edits don't conflict on the same lines.

### Within Each User Story

- Implementation tasks before validation tasks
- Terraform changes before `terraform validate`/`fmt`
- Script changes before `shellcheck`/`ruff`

### Parallel Opportunities

- US1, US2, US3 can all run in parallel after Phase 1
- Within US3: T014, T015, T016 are all different files — fully parallel
- Within US1: T005 (script) and T006 (Terraform) are different files — fully parallel
- Phase 7 validation tasks (T024-T027) are all different tools — fully parallel

---

## Parallel Example: User Story 3

```bash
# Launch all three implementation tasks together (different files):
Task T014: "Add roles/dns.peer IAM in terraform/modules/pattern-b-agent-engine/main.tf"
Task T015: "Add firewall rule in terraform/modules/networking/main.tf"
Task T016: "Add DNS peering args to scripts/deploy_agent.py"
```

---

## Implementation Strategy

### MVP First (US1 + US3)

1. Complete Phase 1: Setup (validate baseline)
2. Complete US1: Model Armor production readiness (floor settings script + IAM)
3. Complete US3: DNS peering + firewall + deploy script
4. **STOP and VALIDATE**: `terraform validate` all modules, `shellcheck`, `ruff`
5. These are the highest-impact, lowest-risk changes

### Incremental Delivery

1. Setup → US1 + US3 in parallel → Validate (MVP)
2. Add US2 (VPC-SC policies) → Validate (still commented out, but ready)
3. Add US4 (SWP module) → Validate (new module, commented out in dev)
4. Polish → Final validation → Commit

### Key Decision

**Secure Web Proxy over proxy VM** (user decision): SWP is cloud-native, managed, auto-provisions Cloud NAT, and provides built-in URL-based egress policy. The SWP module is created commented out in dev — to be validated against Agent Engine PSC interfaces in non-prod before production use.

---

## Notes

- [P] tasks = different files, no dependencies
- All Terraform changes must pass `terraform validate` and `terraform fmt`
- All Bash scripts must pass `shellcheck`
- All Python changes must pass `ruff check` and `ruff format --check`
- VPC-SC module changes remain tested via `terraform validate` only — the module stays commented out in dev until org-level Access Context Manager policy is available
- SWP module stays commented out in dev until validated with Agent Engine PSC in non-prod
- The Model Armor floor settings script is a `gcloud`/`curl` provisioning script (not Terraform) because the `google_model_armor_floor_setting` Terraform resource may not yet exist in the Google provider
