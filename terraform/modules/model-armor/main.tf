/**
 * Model Armor module: Prompt/response sanitization templates and floor settings
 *
 * Provisions:
 * 1. A regional Model Armor template with RAI, prompt-injection/jailbreak,
 *    malicious URI, and basic Sensitive Data Protection (SDP) filters.
 * 2. Declarative project-level Model Armor floor settings covering both
 *    AI_PLATFORM (Vertex AI / Agent Runtime) and GOOGLE_MCP_SERVER with
 *    INSPECT_AND_BLOCK enforcement and Cloud Logging enabled.
 */

terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
  }
}

variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for Model Armor template (defaults to us-central1 for full filter parity including Malicious URI)"
  type        = string
  default     = "us-central1"
}

variable "template_id" {
  description = "Model Armor template ID"
  type        = string
  default     = "agent-guardrails"
}

variable "enable_malicious_uri_filter" {
  description = "Enable malicious URI filtering (supported in us-central1; set to false in regions that do not support it such as australia-southeast2)"
  type        = bool
  default     = true
}

variable "enable_floor_setting" {
  description = "Enable project-level Model Armor floor settings for inline Vertex AI and MCP Server sanitization (opt-in; requires roles/modelarmor.floorSettingsAdmin on the deploying principal)"
  type        = bool
  default     = false
}

resource "google_project_service" "modelarmor" {
  project = var.project_id
  service = "modelarmor.googleapis.com"

  disable_on_destroy = false
}

resource "google_model_armor_template" "guardrails" {
  template_id = var.template_id
  location    = var.region
  project     = var.project_id

  filter_config {
    rai_settings {
      rai_filters {
        filter_type      = "HATE_SPEECH"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "HARASSMENT"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "DANGEROUS"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "SEXUALLY_EXPLICIT"
        confidence_level = "HIGH"
      }
    }

    pi_and_jailbreak_filter_settings {
      filter_enforcement = "ENABLED"
      confidence_level   = "LOW_AND_ABOVE"
    }

    dynamic "malicious_uri_filter_settings" {
      for_each = var.enable_malicious_uri_filter ? [1] : []
      content {
        filter_enforcement = "ENABLED"
      }
    }

    sdp_settings {
      basic_config {
        filter_enforcement = "ENABLED"
      }
    }
  }

  depends_on = [google_project_service.modelarmor]
}

resource "google_model_armor_floorsetting" "project" {
  count                            = var.enable_floor_setting ? 1 : 0
  parent                           = "projects/${var.project_id}"
  location                         = "global"
  enable_floor_setting_enforcement = true

  filter_config {
    rai_settings {
      rai_filters {
        filter_type      = "HATE_SPEECH"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "HARASSMENT"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "DANGEROUS"
        confidence_level = "MEDIUM_AND_ABOVE"
      }
      rai_filters {
        filter_type      = "SEXUALLY_EXPLICIT"
        confidence_level = "HIGH"
      }
    }

    pi_and_jailbreak_filter_settings {
      filter_enforcement = "ENABLED"
      confidence_level   = "LOW_AND_ABOVE"
    }

    dynamic "malicious_uri_filter_settings" {
      for_each = var.enable_malicious_uri_filter ? [1] : []
      content {
        filter_enforcement = "ENABLED"
      }
    }

    sdp_settings {
      basic_config {
        filter_enforcement = "ENABLED"
      }
    }
  }

  integrated_services = [
    "AI_PLATFORM",
    "GOOGLE_MCP_SERVER",
  ]

  ai_platform_floor_setting {
    inspect_and_block    = true
    enable_cloud_logging = true
  }

  google_mcp_server_floor_setting {
    inspect_and_block    = true
    enable_cloud_logging = true
  }

  floor_setting_metadata {
    multi_language_detection {
      enable_multi_language_detection = true
    }
  }

  depends_on = [google_project_service.modelarmor]
}

output "template_id" {
  value = google_model_armor_template.guardrails.template_id
}

output "template_name" {
  value = google_model_armor_template.guardrails.name
}

output "floor_setting_name" {
  description = "Full resource name of the project-level Model Armor floor setting (empty when disabled)"
  value       = var.enable_floor_setting ? google_model_armor_floorsetting.project[0].name : ""
}
