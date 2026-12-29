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
  description = "GCP region for Model Armor (defaults to us-central1 to match Agent Runtime and support full filters)"
  type        = string
  default     = "us-central1"
}

variable "network_self_link" {
  description = "Self link of the Shared VPC network (unused in dev — dev creates its own VPC)"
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
