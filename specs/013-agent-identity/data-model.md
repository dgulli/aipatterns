# Data Model: Agent Identity Adoption

**Feature**: `013-agent-identity` | **Date**: 2026-04-24

This feature has no new persistent data model. The change is to the **deploy config
dict** (transient, passed to the SDK at deploy time) and to Terraform resource
declarations (infrastructure state, not application data).

---

## Entity: Deploy Config (before → after)

The deploy config dict is the payload passed to `client.agent_engines.create(config=config)`.

### Before (agent-engine-sa)

```python
config = {
    "display_name": str,
    "description": str,
    "source_packages": list[str],
    "entrypoint_module": str,
    "entrypoint_object": str,
    "requirements_file": str,
    "agent_framework": "google-adk",
    "min_instances": int,
    "max_instances": int,
    # Optional — present when --service-account is passed:
    "service_account": str,            # ← REMOVED
    # Optional — present when --network-attachment is passed:
    "psc_interface_config": {...},
}
```

### After (Agent Identity)

```python
config = {
    "display_name": str,
    "description": str,
    "source_packages": list[str],
    "entrypoint_module": str,
    "entrypoint_object": str,
    "requirements_file": str,
    "agent_framework": "google-adk",
    "min_instances": int,
    "max_instances": int,
    "identity_type": types.IdentityType.AGENT_IDENTITY,   # ← ADDED (always)
    # Optional — present when --network-attachment is passed:
    "psc_interface_config": {...},
}
```

**Invariants**:
- `identity_type` is always present; it is not conditional on any flag.
- `service_account` is never present.

---

## Entity: IAM Module Resources (before → after)

### Removed from `terraform/modules/iam/main.tf`

| Resource | Type | Reason |
|----------|------|--------|
| `google_service_account.agent_engine` | `google_service_account` | Replaced by Agent Identity |
| `google_project_iam_member.agent_engine_ai_user` | `google_project_iam_member` | Binding for removed SA |
| `google_project_iam_member.agent_engine_storage` | `google_project_iam_member` | Binding for removed SA |
| `output "agent_engine_sa_email"` | output | No longer produced |

### Remaining in `terraform/modules/iam/main.tf`

| Resource | Type | Stays because |
|----------|------|---------------|
| `google_service_account.mcp_server` | `google_service_account` | Cloud Run Pattern C |
| `google_service_account.ci_pipeline` | `google_service_account` | CI/CD |
| Three `ci_pipeline` bindings | `google_project_iam_member` | CI/CD |
| One `mcp_server` binding | `google_project_iam_member` | Cloud Run |

---

## Entity: Pattern-B Module Interface (before → after)

### Removed from `terraform/modules/pattern-b-agent-engine/main.tf`

| Element | Reason |
|---------|--------|
| `variable "agent_engine_sa_email"` | SA no longer passed in |
| `output "agent_engine_sa_email"` | SA no longer available |

### Preserved in `terraform/modules/pattern-b-agent-engine/main.tf`

| Element | Reason |
|---------|--------|
| `google_project_service_identity.aiplatform` | Vertex AI Service Agent for PSC networking |
| Four `vertex_ai_service_agent_*` IAM bindings | PSC networking grants — unrelated to Agent Identity |
| Two `vertex_ai_service_agent_*_host` count-gated bindings | Shared VPC mode grants |

---

## Cascade: agent_engine_sa_email removal

```
terraform/modules/iam/main.tf
  └─ output "agent_engine_sa_email"  ← REMOVED
       ├─ terraform/environments/dev/main.tf:146             ← remove argument
       ├─ terraform/environments/dev/outputs.tf:1-3          ← remove output block
       ├─ terraform/environments/staging/main.tf:138         ← remove argument
       ├─ terraform/environments/staging/outputs.tf:1-3      ← remove output block
       ├─ terraform/environments/sandbox/main.tf:93-96       ← remove argument + update comment
       └─ tests/integration/fixtures/shared_vpc_harness/main.tf:33  ← remove argument

terraform/modules/pattern-b-agent-engine/main.tf
  └─ variable "agent_engine_sa_email"  ← REMOVED
       └─ output "agent_engine_sa_email"  ← REMOVED
```
