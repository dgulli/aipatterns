# Quickstart: Deploying into a Shared VPC

**Feature**: 010-shared-vpc-support
**Audience**: Platform engineer deploying the AI Platform staging environment into a two-project Shared VPC setup.
**Prerequisites**: Two GCP projects in the same org (`<host>` and `<service>`), `gcloud` + `terraform >= 1.5` installed, `gcloud auth application-default login` completed with an identity that has permissions on both projects.

## 1. Provision the host project's networking

Outside the AI Platform (platform team's job):

```bash
export HOST_PROJECT=my-shared-vpc-host
export SERVICE_PROJECT=my-agent-platform
export VPC_NAME=shared-main

gcloud config set project "$HOST_PROJECT"

# Enable Compute (the networking module will no-op this if already on).
gcloud services enable compute.googleapis.com

# Create the VPC in the host project.
gcloud compute networks create "$VPC_NAME" --subnet-mode=custom

# (Optional) Attach the service project as a Shared VPC service project.
gcloud compute shared-vpc associated-projects add "$SERVICE_PROJECT" \
  --host-project="$HOST_PROJECT"
```

Capture the network self-link for later:

```bash
export NETWORK_SELF_LINK="projects/$HOST_PROJECT/global/networks/$VPC_NAME"
echo "$NETWORK_SELF_LINK"
```

## 2. Grant the applying identity the permissions it needs

The identity running `terraform apply` needs:

- **Service project**: `roles/editor` (or granular equivalents: Vertex AI Admin, Artifact Registry Admin, IAM Admin).
- **Host project**: `roles/compute.networkAdmin` (for subnet + firewall creation), `roles/dns.admin` (for the managed zone), `roles/resourcemanager.projectIamAdmin` (for cross-project IAM grants), and `roles/serviceusage.serviceUsageAdmin` (to enable Compute and DNS APIs if not already on).

```bash
USER="user:$(gcloud config get-value account)"

for role in \
  roles/compute.networkAdmin \
  roles/dns.admin \
  roles/resourcemanager.projectIamAdmin \
  roles/serviceusage.serviceUsageAdmin
do
  gcloud projects add-iam-policy-binding "$HOST_PROJECT" \
    --member="$USER" --role="$role"
done
```

## 3. Configure staging for Shared VPC

```bash
cd terraform/environments/staging
cp terraform.tfvars.example terraform.tfvars
```

Edit `terraform.tfvars`:

```hcl
project_id        = "my-agent-platform"
host_project_id   = "my-shared-vpc-host"          # triggers Shared VPC mode
network_self_link = "projects/my-shared-vpc-host/global/networks/shared-main"
region            = "australia-southeast1"
psc_subnet_cidr   = "10.0.1.0/28"
```

The `local.effective_host_project_id` in `variables.tf` resolves `host_project_id` and passes it into the `networking`, `cloud_dns`, and `pattern_b` modules.

## 4. Plan and apply

```bash
terraform init
terraform plan -out=tfplan
```

Inspect the plan. You should see:

```text
# module.networking.google_compute_subnetwork.psc_agent_engine will be created
#   project = "my-shared-vpc-host"

# module.networking.google_compute_firewall.allow_psc_agent_engine will be created
#   project = "my-shared-vpc-host"

# module.networking.google_compute_network_attachment.agent_engine will be created
#   project = "my-agent-platform"   # service project, unchanged

# module.cloud_dns.google_dns_managed_zone.agent_internal will be created
#   project = "my-shared-vpc-host"

# module.pattern_b.google_project_iam_member.vertex_ai_service_agent_network_host[0] will be created
#   project = "my-shared-vpc-host"
#   role    = "roles/compute.networkUser"

# module.pattern_b.google_project_iam_member.vertex_ai_service_agent_dns_peer_host[0] will be created
#   project = "my-shared-vpc-host"
#   role    = "roles/dns.peer"
```

Apply:

```bash
terraform apply tfplan
```

## 5. Validate placement

```bash
# PSC subnet is in the host project
gcloud compute networks subnets describe psc-agent-engine-subnet \
  --region="$REGION" --project="$HOST_PROJECT" --format='value(name,network)'

# DNS zone is in the host project
gcloud dns managed-zones describe agent-engine-internal \
  --project="$HOST_PROJECT" --format='value(name,dnsName,visibility)'

# Network attachment is in the service project
gcloud compute network-attachments describe agent-engine-network-attachment \
  --region="$REGION" --project="$SERVICE_PROJECT" --format='value(name,subnetworks)'

# Cross-project IAM bindings exist
gcloud projects get-iam-policy "$HOST_PROJECT" \
  --flatten='bindings[].members' \
  --filter='bindings.members:"serviceAccount:service-*@gcp-sa-aiplatform.iam.gserviceaccount.com"' \
  --format='value(bindings.role)'
# Expect: roles/compute.networkUser, roles/dns.peer
```

## 6. Fall back to single-project mode

To redeploy into a single-project topology from scratch (e.g. for `dev`), simply leave `host_project_id` empty:

```hcl
# dev or simpler staging: single-project mode
project_id        = "my-agent-platform"
network_self_link = "projects/my-agent-platform/global/networks/ai-platform-dev"
# host_project_id is omitted — defaults to "", triggers single-project mode
```

All resources target `project_id`, and no cross-project IAM bindings are created. This is the same behaviour as the pre-refactor modules.

## 7. Tear down

```bash
terraform destroy
```

Destroys all resources in both projects that this run created. The host project's VPC (created in step 1) is NOT managed by this stack and is not destroyed.

---

## Upgrade path (existing single-project deployment)

If you already have a single-project staging deployment using the pre-010 modules:

```bash
cd terraform/environments/staging

# Pull the new module code
git pull origin main

# Leave host_project_id unset — you are staying single-project
terraform plan
# Expected: "No changes. Your infrastructure matches the configuration."
```

If the plan shows changes, check `terraform.tfvars` — `host_project_id` must be empty (or equal to `project_id`) for a no-op upgrade.

## Migrating single-project → Shared VPC

**Not supported in-place.** Changing `host_project_id` on an existing deployment would destroy and recreate the subnet (and delete the in-use network attachment). The two supported paths are:

1. **Clean re-deploy**: `terraform destroy`, then re-apply with `host_project_id` set. Acceptable for staging/non-prod.
2. **Manual state move**: Advanced. Create the subnet + DNS zone in the host project out-of-band, `terraform state rm` the service-project resources, `terraform import` the host-project resources back in. Document the commands per-environment; there is no generic helper.
