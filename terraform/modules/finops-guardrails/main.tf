terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 7.0"
    }
  }
}

locals {
  standard_labels = merge(var.labels, { managed-by = "terraform" })
}

# --- API Enablement ---

resource "google_project_service" "cloudquotas" {
  project                    = var.project_id
  service                    = "cloudquotas.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

resource "google_project_service" "billing" {
  project                    = var.project_id
  service                    = "billing.googleapis.com"
  disable_on_destroy         = false
  disable_dependent_services = false
}

# --- Billing Budget ---

resource "google_billing_budget" "environment" {
  count           = var.billing_account_id != "" ? 1 : 0
  billing_account = var.billing_account_id
  display_name    = "AI Platform ${var.labels["environment"]} budget"

  budget_filter {
    projects = ["projects/${var.project_id}"]
    labels = {
      environment = var.labels["environment"]
    }
  }

  amount {
    specified_amount {
      currency_code = "USD"
      units         = tostring(var.monthly_budget_amount)
    }
  }

  dynamic "threshold_rules" {
    for_each = var.budget_alert_thresholds
    content {
      threshold_percent = threshold_rules.value
    }
  }

  depends_on = [google_project_service.billing]
}

# --- Quota Preferences ---

resource "google_cloud_quotas_quota_preference" "aiplatform" {
  for_each = var.quota_preferences

  parent        = "projects/${var.project_id}"
  quota_id      = each.key
  service       = "aiplatform.googleapis.com"
  contact_email = var.quota_notification_email
  justification = "AI Platform production workload requires higher quota for Reasoning Engine operations."

  dimensions = {
    region = var.region
  }

  quota_config {
    preferred_value = each.value
  }

  depends_on = [google_project_service.cloudquotas]
}

resource "google_cloud_quotas_quota_adjuster_settings" "project" {
  provider   = google-beta
  parent     = "projects/${var.project_id}"
  enablement = "ENABLED"

  depends_on = [google_project_service.cloudquotas]
}

# --- Cloud Monitoring Quota Alerts ---

resource "google_monitoring_alert_policy" "quota_utilization" {
  for_each     = var.quota_preferences
  project      = var.project_id
  display_name = "Quota utilization >80%: ${each.key}"
  combiner     = "OR"

  conditions {
    display_name = "${each.key} utilization"
    condition_threshold {
      filter = join(" AND ", [
        "resource.type = \"consumer_quota\"",
        "metric.type = \"serviceruntime.googleapis.com/quota/rate/net_usage\"",
        "metric.labels.quota_metric = \"aiplatform.googleapis.com/${each.key}\"",
      ])
      duration        = "60s"
      comparison      = "COMPARISON_GT"
      threshold_value = each.value * 0.8

      aggregations {
        alignment_period   = "60s"
        per_series_aligner = "ALIGN_DELTA"
      }
    }
  }

  alert_strategy {
    auto_close = "604800s"
  }
}
