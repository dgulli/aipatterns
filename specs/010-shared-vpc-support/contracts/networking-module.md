# Contract: `terraform/modules/networking`

**Kind**: Terraform module (HCL)
**Feature**: 010-shared-vpc-support

## Inputs

| Name | Type | Default | Required | Description |
|------|------|---------|----------|-------------|
| `project_id` | string | — | yes | Service project where Agent Engine runs. Owns the network attachment. |
| `region` | string | `"australia-southeast1"` | no | GCP region for PSC subnet and network attachment. |
| `network_self_link` | string | — | yes | Self-link of the VPC. In Shared VPC this is the host project's network. |
| `subnet_ip_cidr_range` | string | `"10.0.1.0/28"` | no | CIDR for the PSC subnet. |
| `psc_allowed_source_ranges` | list(string) | `["10.0.0.0/8"]` | no | Firewall source ranges. |
| **`host_project_id`** | **string** | **`""`** | **no** | **NEW. VPC host project for Shared VPC. Empty = single-project mode.** |

## Outputs

| Name | Type | Description | Changed? |
|------|------|-------------|----------|
| `network_attachment_id` | string | ID of the service-project network attachment. | No |
| `network_attachment_self_link` | string | Self-link of the network attachment. | No |
| `psc_subnet_self_link` | string | Self-link of the PSC subnet. Resolves to `projects/<subnet_project>/...`. | Resolves to host-project path in Shared VPC mode |

## Resource Placement Contract

Let `subnet_project = local.is_shared_vpc ? var.host_project_id : var.project_id`.

| Resource | `project` | Condition | Notes |
|----------|-----------|-----------|-------|
| `google_project_service.compute` | `subnet_project` | always | Enables Compute API where the subnet is created. |
| `google_compute_subnetwork.psc_agent_engine` | `subnet_project` | always | PSC subnet. |
| `google_compute_firewall.allow_psc_agent_engine` | `subnet_project` | always | Firewall must live with the VPC. |
| `google_compute_network_attachment.agent_engine` | `var.project_id` | always | Network attachment stays in service project. |

## Behavioural Guarantees

1. **Backwards compatibility**: When `host_project_id` is empty or equal to `project_id`, the module produces an identical plan to its pre-refactor version — no state churn, no resource replacement, no `project` attribute changes.
2. **Shared VPC placement**: When `host_project_id` is non-empty and distinct from `project_id`, exactly three resources (`google_project_service.compute`, `google_compute_subnetwork.psc_agent_engine`, `google_compute_firewall.allow_psc_agent_engine`) target the host project. All others target the service project.
3. **Network attachment invariant**: The `google_compute_network_attachment.agent_engine.project` attribute is `var.project_id` under all input combinations.

## Error Contract

| Condition | Expected Failure Mode |
|-----------|----------------------|
| `host_project_id` is non-empty, invalid format | Terraform `validate` fails at planning with the regex-based error message. |
| Host project's Compute API disabled and applying principal lacks `serviceusage.services.enable` on host project | `google_project_service.compute` apply fails with a GCP permission error naming the host project. |
| Applying principal lacks `roles/compute.networkAdmin` on host project | `google_compute_subnetwork.psc_agent_engine` apply fails with a GCP permission error. |

## Non-Contracts (explicit non-guarantees)

- The module does NOT attempt to flip resource placement after initial apply. Changing `host_project_id` on an already-applied deployment is not a supported in-place transition.
- The module does NOT grant the applying principal any host-project IAM. That is a prerequisite step.
