---
path: terraform/modules/secure-web-proxy
purpose: Terraform module provisioning a managed Cloud Secure Web Proxy with default-deny URL filtering for outbound internet egress from PSC-attached agents.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/secure-web-proxy
    example: 'module "secure_web_proxy" { source = "../../modules/secure-web-proxy" }'
depends_on:
  - hashicorp/google
  - networksecurity.googleapis.com
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-12-27
---

# Secure Web Proxy Module

## Purpose

Provisions a managed Google Cloud Secure Web Proxy (SWP) in explicit routing mode with a default-deny URL policy (`DENY` priority 1000) and an explicit domain allowlist (`ALLOW` priority 100). Enables controlled outbound internet egress (e.g., to `graph.microsoft.com` and `login.microsoftonline.com`) for PSC-attached Agent Runtime workloads.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Enables `networksecurity.googleapis.com`; provisions the SWP subnet, `google_network_security_gateway_security_policy`, allow/deny `google_network_security_gateway_security_policy_rule` resources, and `google_network_services_gateway`. |

## Usage

```hcl
module "secure_web_proxy" {
  source            = "../../modules/secure-web-proxy"
  project_id        = var.project_id
  region            = var.region
  network_self_link = google_compute_network.main.self_link
}
```

## Dependencies & Environment

- **External libraries**: `hashicorp/google` (`~> 7.0`).
- **Tools**: `terraform` (`>= 1.5`).
- **GCP APIs / IAM**: `networksecurity.googleapis.com`, `networkservices.googleapis.com`, `compute.googleapis.com`.

## Related Folders

- Parent: [`terraform/modules`](../) — reusable Terraform module library.
- Consumers: [`terraform/environments/dev`](../../environments/dev/), [`terraform/environments/staging`](../../environments/staging/).
