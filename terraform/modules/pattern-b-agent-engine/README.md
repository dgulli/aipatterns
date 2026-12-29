---
path: terraform/modules/pattern-b-agent-engine
purpose: "Pattern B: provisions Vertex AI Agent Engine surrounding infrastructure (APIs, PSC network access, service-agent IAM)."
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/pattern-b-agent-engine
    example: "module \"pattern_b\" { source = \"../../modules/pattern-b-agent-engine\" }"
depends_on:
  - hashicorp/google
  - hashicorp/google-beta
  - aiplatform.googleapis.com
  - discoveryengine.googleapis.com
  - storage.googleapis.com
related:
  - terraform/modules
  - terraform/modules/pattern-c-external
  - terraform/environments/dev
  - terraform/environments/staging
  - src/archetypes
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Pattern B: Agent Engine Module

## Purpose

This module provisions the GCP infrastructure that surrounds a Vertex AI Agent Engine deployment ("Pattern B" in this repo: agents that run on the managed Agent Engine runtime, in contrast to `pattern-c-external` which fronts external MCP servers). It enables the required Google APIs, grants the Vertex AI service agent the network permissions needed to attach to a PSC network attachment, and exposes the project, region, network attachment, and runtime service account as outputs that downstream code (notably the Python deployment script) consumes. The agent code itself is deployed separately via the Python SDK; this module owns only the Terraform-managed infrastructure.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform module | Single-file module: declares `required_providers`, the five input variables, the API enablement and IAM resources, and the four outputs. |
| `.terraform.lock.hcl` | provider lockfile | Pins `hashicorp/google` and `hashicorp/google-beta` to `~> 7.0` (currently 6.50.0). |

## Usage

Call the module from an environment root (see `terraform/environments/dev/main.tf` and `terraform/environments/staging/main.tf` for live consumers). The network attachment self-link comes from the `networking` module and the runtime service account email from the `iam` module.

```hcl
module "pattern_b" {
  source                       = "../../modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
  agent_engine_sa_email        = module.iam.agent_engine_sa_email
}
```

The module exposes `project_id`, `region`, `network_attachment_self_link`, and `agent_engine_sa_email` as outputs so that the Python deployment script (`scripts/deploy_agent.py`) and any downstream Terraform can pick up the same values used to provision the surrounding infrastructure. The `dns_domain` variable defaults to `agents.internal.` and `region` defaults to `us-central1`.

## Dependencies & Environment

- **External libraries**: Terraform providers `hashicorp/google ~> 7.0` and `hashicorp/google-beta ~> 7.0`.
- **Tools**: `terraform` (init/plan/apply from an environment root that calls this module).
- **GCP APIs / IAM**: enables `aiplatform.googleapis.com`, `discoveryengine.googleapis.com`, and `storage.googleapis.com`. Grants the Vertex AI service agent (`service-<project_number>@gcp-sa-aiplatform.iam.gserviceaccount.com`) `roles/compute.networkUser` and `roles/compute.networkAdmin` on the project so that Agent Engine can use the supplied PSC network attachment.

## Related Folders

- Parent: [`terraform/modules`](../README.md) - catalogue of reusable Terraform modules.
- Sibling: [`terraform/modules/pattern-c-external`](../pattern-c-external/) - Pattern C, the external MCP-server variant that this pattern is contrasted with.
- Consumers: [`terraform/environments/dev`](../../environments/dev/README.md) and [`terraform/environments/staging`](../../environments/staging/README.md) - both instantiate this module as `module "pattern_b"`.
- Hosted agents: [`src/archetypes`](../../../src/archetypes/README.md) - the ADK agent archetypes that get deployed onto the Agent Engine runtime this module prepares.

## Conventions & Gotchas

- The module does not deploy the agent itself. Agent deployment is performed out-of-band by `scripts/deploy_agent.py` using the Python SDK; this module only provisions the APIs, IAM, and outputs that script depends on.
- `disable_on_destroy = false` is set on every `google_project_service` so that destroying the module does not turn off APIs that other workloads in the project may still rely on.
