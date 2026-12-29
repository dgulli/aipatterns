/**
 * KMS module for customer-managed encryption keys (CMEK)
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
  description = "GCP region for the keyring"
  type        = string
  default     = "us-central1"
}

variable "keyring_name" {
  description = "KMS keyring name"
  type        = string
  default     = "ai-platform-keyring"
}

variable "key_name" {
  description = "Crypto key name"
  type        = string
  default     = "agent-data-key"
}

resource "google_kms_key_ring" "ai_platform" {
  name     = var.keyring_name
  project  = var.project_id
  location = var.region
}

resource "google_kms_crypto_key" "agent_data" {
  name     = var.key_name
  key_ring = google_kms_key_ring.ai_platform.id

  rotation_period = "7776000s" # 90 days

  lifecycle {
    prevent_destroy = true
  }
}

output "keyring_id" {
  value = google_kms_key_ring.ai_platform.id
}

output "key_id" {
  value = google_kms_crypto_key.agent_data.id
}

output "key_name" {
  value = google_kms_crypto_key.agent_data.name
}
