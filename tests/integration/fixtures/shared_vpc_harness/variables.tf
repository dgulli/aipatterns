# Harness variables for Shared VPC placement tests.
#
# Values come from pytest via `-var=...` CLI flags.
# The harness is NOT intended to be applied against real GCP — only
# to produce a `terraform plan` that the tests parse as JSON.

variable "project_id" {
  description = "Synthetic service project ID for plan-time testing."
  type        = string
}

variable "host_project_id" {
  description = "Host project ID (empty for single-project mode)."
  type        = string
  default     = ""
}

variable "region" {
  description = "Region (synthetic)."
  type        = string
  default     = "us-central1"
}

variable "network_name" {
  description = "Synthetic VPC name used to build the network self link."
  type        = string
  default     = "harness-vpc"
}

locals {
  # In Shared VPC mode, the network self link points at the host project.
  # In single-project mode, it points at the service project.
  network_project_for_link = var.host_project_id != "" && var.host_project_id != var.project_id ? var.host_project_id : var.project_id
  network_self_link        = "projects/${local.network_project_for_link}/global/networks/${var.network_name}"
}
