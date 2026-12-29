---
path: terraform/modules/observability
purpose: Terraform module that provisions Cloud Logging sinks and a retention bucket for ADK agent and security-audit logs.
languages: [terraform]
entry_points:
  - kind: terraform_module
    name: terraform/modules/observability
    example: "module \"observability\" { source = \"../../modules/observability\" }"
depends_on:
  - hashicorp/google
related:
  - terraform/modules
  - terraform/environments/dev
  - terraform/environments/staging
generated_by: technical-writer:technical-writer
generated_at: 2026-04-15
---

# Observability Module

## Purpose

This Terraform module configures Cloud Logging for Agent Engine workloads. It creates a regional log bucket with a 30-day retention policy and two project-level log sinks: one that captures runtime logs from `aiplatform.googleapis.com/ReasoningEngine` and `cloud_run_revision` resources, and one that captures security-relevant audit events (Reasoning Engine lifecycle, IAM policy changes, service-account creation). Both sinks route into the same regional bucket so agent operators have a single place to inspect runtime and audit telemetry.

## Contents

| File / Subfolder | Kind | Description |
|------------------|------|-------------|
| `main.tf` | terraform config | Declares variables, the `google_logging_project_bucket_config` retention bucket, the `agent_logs` and `security_audit_logs` sinks, and the module outputs. |

## Usage

Consume the module from a Terraform environment by pointing `source` at this folder and passing a project ID. The `region` variable defaults to `us-central1`.

```hcl
module "observability" {
  source     = "../../modules/observability"
  project_id = var.project_id
  region     = var.region
}
```

The module exposes three outputs:

- `log_sink_name` — name of the agent runtime log sink (`agent-engine-logs`).
- `security_audit_log_sink_name` — name of the audit log sink (`security-audit-logs`).
- `log_bucket_id` — bucket ID of the regional retention bucket (`agent-logs`).

Both sinks are created with `unique_writer_identity = true`; grant the resulting writer identities `roles/logging.bucketWriter` on the destination bucket if cross-project routing is later introduced.

## Dependencies & Environment

- **Tools**: `terraform`
- **GCP APIs / IAM**: Cloud Logging API (`logging.googleapis.com`); the executing principal needs permission to create log sinks and bucket configs (for example `roles/logging.configWriter`). The runtime sink filters on `aiplatform.googleapis.com/ReasoningEngine` resources, so the Vertex AI / Agent Engine API must be enabled in the target project for the filter to match real log entries.

## Related Folders

- Parent: [`terraform/modules`](../README.md) — catalogue of reusable Terraform modules.
- Consumers:
  - [`terraform/environments/dev`](../../environments/dev/) — instantiates `module "observability"` against the dev project.
  - [`terraform/environments/staging`](../../environments/staging/README.md) — instantiates `module "observability"` against the staging project.
