# Contract: `terraform/modules/cloud-dns`

**Kind**: Terraform module (HCL)
**Feature**: 010-shared-vpc-support

## Inputs

| Name | Type | Default | Required | Description |
|------|------|---------|----------|-------------|
| `project_id` | string | — | yes | Service project. |
| `network_self_link` | string | — | yes | VPC network self-link for DNS visibility (host project's VPC under Shared VPC). |
| `dns_zone_name` | string | `"agent-engine-internal"` | no | Zone resource name. |
| `dns_domain` | string | `"agents.internal."` | no | DNS domain. |
| **`host_project_id`** | **string** | **`""`** | **no** | **NEW. Host project for the DNS zone in Shared VPC. Empty = single-project mode.** |

## Outputs

| Name | Type | Description | Changed? |
|------|------|-------------|----------|
| `dns_zone_name` | string | Resource name of the managed zone. | No |
| `dns_domain` | string | Configured DNS domain. | No |

## Resource Placement Contract

Let `zone_project = local.is_shared_vpc ? var.host_project_id : var.project_id`.

| Resource | `project` | Condition | Notes |
|----------|-----------|-----------|-------|
| `google_project_service.dns` | `zone_project` | always | Enables DNS API where the zone is created. |
| `google_dns_managed_zone.agent_internal` | `zone_project` | always | Private DNS zone. |

The `private_visibility_config.networks.network_url` argument continues to use `var.network_self_link` verbatim. In Shared VPC that self-link already points at the host project's network, so zone + network are co-located after this refactor.

## Behavioural Guarantees

1. **Backwards compatibility**: When `host_project_id` is empty or equal to `project_id`, plan matches the pre-refactor module.
2. **Shared VPC placement**: When `host_project_id` is non-empty and distinct, the API enablement and the DNS zone target the host project. No other resources exist in this module.
3. **Service project peering stays unaffected**: Service-project-side DNS peering zones (not currently in this module — created downstream by the briefing pattern) are not altered.

## Error Contract

| Condition | Expected Failure Mode |
|-----------|----------------------|
| `host_project_id` invalid format | `terraform validate` fails via variable validation block. |
| Host-project DNS API disabled, applying principal lacks `serviceusage.services.enable` | `google_project_service.dns` apply fails with explicit GCP error. |
| Applying principal lacks `roles/dns.admin` on host project | `google_dns_managed_zone.agent_internal` apply fails with explicit GCP error. |

## Non-Contracts

- This module does NOT create a service-project peering zone. That is a downstream concern in the consuming root module if required for multi-service-project fan-in.
- This module does NOT attempt DNS-zone migration across projects.
