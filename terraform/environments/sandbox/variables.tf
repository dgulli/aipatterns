variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "Primary GCP region for Agent Runtime and networking"
  type        = string
  default     = "us-central1"
}

variable "model_armor_region" {
  description = "GCP region for Model Armor and Agent Gateway (must match Agent Runtime region; defaults to us-central1)"
  type        = string
  default     = "us-central1"
}

variable "network_name" {
  description = "Name for the sandbox VPC network"
  type        = string
  default     = "sandbox-vpc"
}

variable "enable_agent_gateway" {
  description = "Enable Agent Gateway (GA) via terraform/modules/agent-gateway. Mutually exclusive with scripts/agent-gateway/deploy.sh."
  type        = bool
  default     = false
}

variable "agent_gateway_registries" {
  description = "Optional list of Agent Registry resource names attached to the gateway (defaults to the project's regional registry in var.model_armor_region when empty)"
  type        = list(string)
  default     = []
}

variable "agent_gateway_network_attachment_self_link" {
  description = "Optional PSC network attachment self-link with ACCEPT_AUTOMATIC preference for Agent Gateway private VPC egress"
  type        = string
  default     = ""
}
