variable "project_id" {
  description = "GCP project ID (the service project where Agent Engine runs)"
  type        = string
}

variable "region" {
  description = "Primary GCP region for Agent Runtime and networking"
  type        = string
  default     = "us-central1"
}

variable "model_armor_region" {
  description = "GCP region for Model Armor (defaults to us-central1 to match Agent Runtime and support full filters)"
  type        = string
  default     = "us-central1"
}

variable "network_self_link" {
  description = "Self link of the EXISTING VPC network (from this project or a Shared VPC host project)"
  type        = string
}

variable "host_project_id" {
  description = "VPC host project ID. For single-project setups set to the same value as project_id. For Shared VPC, set to the host project ID."
  type        = string
  default     = ""
}

variable "psc_subnet_cidr" {
  description = "CIDR range for the PSC subnet (minimum /28)"
  type        = string
  default     = "10.0.1.0/28"
}

variable "gemini_app_id" {
  description = "Gemini Enterprise application ID for agent registration"
  type        = string
  default     = ""
}

# --- VPC Service Controls (optional) ---

variable "project_number" {
  description = "GCP project number (required only if enabling VPC-SC)"
  type        = string
  default     = ""
}

variable "access_policy_id" {
  description = "Access Context Manager policy ID (required only if enabling VPC-SC)"
  type        = string
  default     = ""
}

variable "access_level_name" {
  description = "Access Context Manager access level resource name (required only if enabling VPC-SC)"
  type        = string
  default     = ""
}

variable "reasoning_engine_sa_email" {
  description = "Reasoning Engine Service Agent email (required only if enabling VPC-SC). Format: service-PROJECT_NUMBER@gcp-sa-aiplatform-re.iam.gserviceaccount.com"
  type        = string
  default     = ""
}

variable "agent_identity_principals" {
  description = "Agent Identity SPIFFE principals for VPC-SC ingress allowlisting. Populate after agent deploy. See docs/017-vpc-sc-spiffe-principal.md."
  type        = list(string)
  default     = []
}

variable "billing_account_id" {
  description = "Billing account ID for budget alerts. Leave empty to skip budget creation."
  type        = string
  default     = ""
}

variable "quota_notification_email" {
  description = "Email for quota preference justification contact."
  type        = string
  default     = ""
}

locals {
  effective_host_project_id = var.host_project_id != "" ? var.host_project_id : var.project_id
}
