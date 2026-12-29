# Research: Agent Gateway (019)

## Key Decisions

### Decision 1: gcloud alpha/beta + YAML (no Terraform resource)

**Decision**: Use `gcloud alpha network-services agent-gateways import` and `gcloud beta service-extensions authz-extensions import` + `gcloud beta network-security authz-policies import` for all gateway resources.

**Rationale**: `google_network_services_agent_gateway` does not exist in `hashicorp/google ~> 6.0` (Private Preview). The YAML import approach is the Google-documented path for this preview feature.

**Alternatives considered**: Terraform `null_resource` with local-exec — rejected because it would entangle Terraform state with gcloud outputs, making the gateway hard to manage independently.

---

### Decision 2: Terraform manages prerequisite infrastructure only

**Decision**: Terraform handles API enablement, IAM grants, and logging sinks. The deploy script handles YAML import.

**Rationale**: Separates stable infra (APIs, IAM) from preview-specific YAML — allows terraform validate to pass in CI regardless of Private Preview access.

---

### Decision 3: IAP in DRY_RUN mode initially

**Decision**: `iap-request-authz-extension.yaml` sets `iamEnforcementMode: DRY_RUN`.

**Rationale**: Allows SPIFFE identity logs to be reviewed before enforcement blocks legitimate traffic. Matches the issue's recommended upgrade path.

---

### Decision 4: deploy.sh is idempotent via gcloud import

**Decision**: `gcloud ... import` commands are declarative — re-running with the same YAML updates in place (no error if resource exists).

**Rationale**: Idempotency is required for CI; gateway deploy runs after every agent deploy.

---

### Decision 5: CI job gated on `vars.SANDBOX_PROJECT_ID`

**Decision**: `if: vars.SANDBOX_PROJECT_ID != ''` gates the deploy-gateway job.

**Rationale**: Only sandbox has no VPC-SC and can use Agent Gateway. Non-sandbox environments must be unaffected.

---

### Decision 6: Fine-grained deployer IAM permissions via custom role

**Decision**: Rather than granting `roles/owner` or a broad role, grant the specific permissions listed in the issue as a set of individual IAM bindings on the sandbox project.

**Rationale**: Least-privilege per constitution §VIII. The specific permission set from the issue is well-documented.

**Permissions needed for CI deployer SA**:
```
networkservices.agentGateways.create
networkservices.agentGateways.delete
networkservices.agentGateways.get
networkservices.agentGateways.list
networkservices.agentGateways.update
networkservices.agentGateways.use
networksecurity.authzPolicies.create
networksecurity.authzPolicies.delete
networksecurity.authzPolicies.get
networksecurity.authzPolicies.list
networksecurity.authzPolicies.update
networkservices.authzExtensions.create
networkservices.authzExtensions.delete
networkservices.authzExtensions.get
networkservices.authzExtensions.list
networkservices.authzExtensions.update
networkservices.authzExtensions.use
networksecurity.operations.get
networkservices.operations.get
compute.networkAttachments.list
compute.regions.list
modelarmor.templates.list
```

Using `google_project_iam_custom_role` + binding to consolidate into one custom role named `roles/agentGatewayDeployer`.

---

### Decision 7: Gateway service SA for Model Armor

**Decision**: Grant `service-PROJECT_NUMBER@gcp-sa-dep.iam.gserviceaccount.com` three roles via Terraform (same `data "google_project"` pattern as IAM module already uses for Agent Identity SA).

---

### Decision 8: Logging sink uses `_Default` bucket

**Decision**: Logging sink writes to the project's `_Default` log bucket (already exists). No new log bucket needed.

**Rationale**: Avoids creating a new log storage resource for a Private Preview feature. YAGNI per constitution §III.

---

### Decision 9: Integration tests validate YAML schema (no live gateway needed)

**Decision**: `tests/integration/test_sandbox_gateway.py` validates YAML files are syntactically valid and contain required fields, and validates the deploy.sh passes shellcheck.

**Rationale**: Live gateway validation requires Private Preview access. Structural tests provide meaningful coverage without credentials.

---

### Decision 10: Agent Registry resource reference in egress gateway YAML

**Decision**: Egress gateway YAML includes the Agent Registry location reference as a placeholder (`PROJECT_ID` substituted by deploy.sh at runtime via `envsubst`).

**Rationale**: Agent Registry was fully implemented in #49 (issue 020). The gateway must reference it to enforce resource registration for egress traffic.
