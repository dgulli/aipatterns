---
path: terraform/modules/pattern-c-external
purpose: "Pattern C: Cloud Run deployment for external MCP servers (e.g. the SharePoint connector) with internal ingress, IAM-gated invokers, and Cloud Armor rate limiting."
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/pattern-c-external
    example: "module \"pattern_c_sharepoint\" { source = \"../../modules/pattern-c-external\" }"
depends_on:
  - hashicorp/google
  - run.googleapis.com
related:
  - terraform/modules
  - terraform/modules/pattern-b-agent-engine
  - terraform/environments/dev
  - terraform/environments/staging
  - src/connectors/sharepoint
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Pattern C: External MCP on Cloud Run

## Purpose

This Terraform module implements **Pattern C** of the AIPatterns catalog: it deploys an external MCP (Model Context Protocol) server as a Cloud Run service, fronted by IAM-only invocation and a Cloud Armor rate-limit policy. The reference workload is the SharePoint connector under `src/connectors/sharepoint`, but the module is image-agnostic and accepts any container that speaks MCP on port `8080`.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform | Declares the `google` provider, all input variables, the `google_project_service.run` API enablement, the `google_cloud_run_v2_service.mcp_server` service, the `google_cloud_run_v2_service_iam_member.invokers` bindings, the `google_compute_security_policy.mcp_rate_limit` Cloud Armor policy, and the `service_url` / `service_name` outputs. |

## Usage

Reference the module from an environment root (see the commented stanza in `terraform/environments/dev/main.tf`). Provide the project, the prebuilt container image URL, the runtime service account for the MCP server, and the list of caller service accounts that need `roles/run.invoker`.

```hcl
module "pattern_c_sharepoint" {
  source              = "../../modules/pattern-c-external"
  project_id          = var.project_id
  region              = var.region
  service_name        = "mcp-sharepoint"
  image_url           = "us-central1-docker.pkg.dev/${var.project_id}/aipatterns/mcp-sharepoint:latest"
  mcp_server_sa_email = google_service_account.mcp_server.email
  invoker_sa_emails   = [google_service_account.agent_runtime.email]
}
```

After `terraform apply`, consume the outputs:

```hcl
output "mcp_url" {
  value = module.pattern_c_sharepoint.service_url
}
```

## Dependencies & Environment

- **External libraries**: `hashicorp/google` provider, version `~> 7.0` (declared in `required_providers`).
- **GCP APIs / IAM**: `run.googleapis.com` is enabled by the module itself. The caller is responsible for enabling `iam.googleapis.com`, `compute.googleapis.com` (required for `google_compute_security_policy`), and `artifactregistry.googleapis.com` (required to host the `image_url`). The principal running Terraform needs permission to manage Cloud Run v2 services, Cloud Run IAM bindings, and Compute security policies in `var.project_id`.
- **Inputs**: `project_id` (required), `image_url` (required), `mcp_server_sa_email` (required), `region` (default `us-central1`), `service_name` (default `mcp-sharepoint`), `invoker_sa_emails` (default `[]`).
- **Outputs**: `service_url`, `service_name`.

## Related Folders

- Parent: [`terraform/modules`](../) — catalogue of AIPatterns Terraform modules.
- Sibling: [`terraform/modules/pattern-b-agent-engine`](../pattern-b-agent-engine/) — Pattern B (Agent Engine) deployment module.
- Consumers: [`terraform/environments/dev`](../../environments/dev/) and [`terraform/environments/staging`](../../environments/staging/) — environment roots that wire this module to real service accounts and image URLs.
- Workload: [`src/connectors/sharepoint`](../../../src/connectors/sharepoint/) — the SharePoint MCP server whose container image this module deploys by default.

## Conventions & Gotchas

- **Internal ingress only.** The Cloud Run service is created with `ingress = "INGRESS_TRAFFIC_INTERNAL_ONLY"`. Callers must reach it from inside the same VPC / Serverless VPC Access connector; public clients will get a 404 at the load balancer.
- **No `allUsers` invoker.** Invocation is gated entirely through `roles/run.invoker` granted to each entry in `invoker_sa_emails`. An empty list means nothing can call the service.
- **Cloud Armor policy is created but not attached.** `google_compute_security_policy.mcp_rate_limit` defines a 100-req/min/IP throttle, but binding it to a backend service is the caller's responsibility (Cloud Run v2 services need an external HTTPS load balancer in front to enforce Cloud Armor).
- **Image pre-build required.** The module does not build or push the container; `image_url` must already exist in Artifact Registry before `terraform apply`. The dev environment stanza is intentionally commented out for that reason.
