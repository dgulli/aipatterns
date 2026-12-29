# Contract: `terraform/modules/pattern-b-agent-engine`

**Kind**: Terraform module (HCL)
**Feature**: 010-shared-vpc-support

## Inputs

| Name | Type | Default | Required | Description |
|------|------|---------|----------|-------------|
| `project_id` | string | — | yes | Service project where Agent Engine runs. |
| `region` | string | `"australia-southeast1"` | no | Region. |
| `network_attachment_self_link` | string | — | yes | Network attachment for the PSC interface. |
| `dns_domain` | string | `"agents.internal."` | no | Private DNS domain for agent service discovery. |
| `agent_engine_sa_email` | string | — | yes | Service account email for Agent Engine runtime. |
| **`host_project_id`** | **string** | **`""`** | **no** | **NEW. Host project for cross-project Vertex AI SA bindings. Empty = single-project mode.** |

## Outputs

| Name | Type | Description | Changed? |
|------|------|-------------|----------|
| `project_id` | string | Service project for agent deploys. | No |
| `region` | string | Region. | No |
| `network_attachment_self_link` | string | Network attachment self-link. | No |
| `agent_engine_sa_email` | string | Agent Engine SA email. | No |

## IAM Placement Contract

Let `is_shared_vpc = var.host_project_id != "" && var.host_project_id != var.project_id`.

### Existing bindings (all unchanged)

| Resource | `project` | Role | Member | Condition |
|----------|-----------|------|--------|-----------|
| `google_project_iam_member.vertex_ai_service_agent_network` | `var.project_id` | `roles/compute.networkUser` | Vertex AI SA | always |
| `google_project_iam_member.vertex_ai_service_agent_network_attachment` | `var.project_id` | `roles/compute.networkAdmin` | Vertex AI SA | always |
| `google_project_iam_member.vertex_ai_service_agent_dns_peer` | `var.project_id` | `roles/dns.peer` | Vertex AI SA | always |
| `google_project_iam_member.vertex_ai_service_agent_modelarmor` | `var.project_id` | `roles/modelarmor.user` | Vertex AI SA | always |

### NEW cross-project bindings (count-gated)

| Resource | `project` | Role | Member | Condition |
|----------|-----------|------|--------|-----------|
| `google_project_iam_member.vertex_ai_service_agent_network_host` | `var.host_project_id` | `roles/compute.networkUser` | Vertex AI SA (service project's) | `count = is_shared_vpc ? 1 : 0` |
| `google_project_iam_member.vertex_ai_service_agent_dns_peer_host` | `var.host_project_id` | `roles/dns.peer` | Vertex AI SA (service project's) | `count = is_shared_vpc ? 1 : 0` |

## Behavioural Guarantees

1. **Additive semantics**: Cross-project bindings do NOT replace service-project bindings. Both remain, because the Vertex AI SA needs network access on both projects (the network attachment is service-project-side; the subnet is host-project-side).
2. **No-op in single-project mode**: When `host_project_id` is empty or equal to `project_id`, no new bindings are planned or created. Plan output is identical to the pre-refactor version.
3. **Stable addresses**: The existing four IAM resource addresses are unchanged. The two new resources are indexed (`[0]`) when active.

## Member derivation

```hcl
data "google_project" "current" {
  project_id = var.project_id  # service project, not host
}

member = "serviceAccount:service-${data.google_project.current.number}@gcp-sa-aiplatform.iam.gserviceaccount.com"
```

Both the existing and the new cross-project bindings reference the **service project's** Vertex AI SA. Do NOT create a second `data "google_project"` for the host project — the host project's own Vertex AI SA is not what needs these grants.

## Error Contract

| Condition | Expected Failure Mode |
|-----------|----------------------|
| `host_project_id` invalid format | `terraform validate` fails via variable validation. |
| Applying principal lacks `resourcemanager.projects.setIamPolicy` on host project | Cross-project binding apply fails with a GCP 403 naming the host project. |
| Host project does not exist | Apply fails with "project not found" naming `host_project_id`. |

## Non-Contracts

- The module does NOT deploy the agent itself — that is `scripts/deploy_agent.py`. Only infrastructure prerequisites are provisioned here.
- The module does NOT create the host project or manage its existence.
