# Disposable Terraform root module used by
# `tests/integration/test_shared_vpc_placement.py`.
#
# Consumes the three modules under test with synthetic inputs and
# surfaces `host_project_id` as a variable so tests can flip between
# single-project and Shared VPC modes by re-running `terraform plan`.
#
# NOTE: `module.pattern_b` uses `data.google_project.current` which
# makes an API call during plan. Tests that invoke this harness must
# either provide real ADC + a readable `project_id`, or skip.

module "networking" {
  source            = "../../../../terraform/modules/networking"
  project_id        = var.project_id
  host_project_id   = var.host_project_id
  region            = var.region
  network_self_link = local.network_self_link
}

module "cloud_dns" {
  source            = "../../../../terraform/modules/cloud-dns"
  project_id        = var.project_id
  host_project_id   = var.host_project_id
  network_self_link = local.network_self_link
}

module "pattern_b" {
  source                       = "../../../../terraform/modules/pattern-b-agent-engine"
  project_id                   = var.project_id
  host_project_id              = var.host_project_id
  region                       = var.region
  network_attachment_self_link = module.networking.network_attachment_self_link
}
