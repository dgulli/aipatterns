output "standard_labels" {
  description = "Merged label map including managed-by=terraform constant, for use in other modules."
  value       = local.standard_labels
}
