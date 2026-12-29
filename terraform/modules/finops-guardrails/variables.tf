variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "us-central1"
}

variable "labels" {
  description = "Standard FinOps labels applied to all resources"
  type        = map(string)
  validation {
    condition = (
      contains(keys(var.labels), "team") &&
      contains(keys(var.labels), "environment") &&
      contains(keys(var.labels), "cost-center") &&
      contains(keys(var.labels), "business-unit")
    )
    error_message = "labels must include: team, environment, cost-center, business-unit"
  }
}

variable "billing_account_id" {
  description = "Billing account ID for budget alerts. Leave empty to skip budget creation."
  type        = string
  default     = ""
}

variable "monthly_budget_amount" {
  description = "Monthly budget in USD. Used only when billing_account_id is set."
  type        = number
  default     = 500
}

variable "budget_alert_thresholds" {
  description = "Spend thresholds (as fractions 0-1) at which alerts fire."
  type        = list(number)
  default     = [0.5, 0.8, 1.0]
}

variable "quota_notification_email" {
  description = "Email for quota preference justification contact."
  type        = string
}

variable "quota_preferences" {
  description = "Map of quota ID to preferred value for aiplatform.googleapis.com."
  type        = map(number)
  default = {
    reasoning_engine_service_write_requests = 50
    reasoning_engine_query_requests         = 300
    reasoning_engine_session_write_requests = 300
  }
}
