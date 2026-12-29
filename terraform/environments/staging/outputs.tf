output "mcp_server_sa_email" {
  value = module.iam.mcp_server_sa_email
}

output "ci_pipeline_sa_email" {
  value = module.iam.ci_pipeline_sa_email
}

output "artifact_registry_url" {
  value = module.artifact_registry.repository_url
}

output "network_attachment_id" {
  value = module.networking.network_attachment_id
}

output "dns_zone_name" {
  value = module.cloud_dns.dns_zone_name
}
