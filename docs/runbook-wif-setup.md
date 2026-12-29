# Runbook: WIF setup and quickstart validation

Covers GitHub issues #2 and #3. Run these commands in order.

## Prerequisites

- `gcloud` CLI installed and authenticated
- Access to `my-gcp-project` project in `<YOUR_GCP_ORG>` org
- Owner or Editor role on the project
- GitHub repo admin access (for secrets)

## Step 1: Authenticate

```bash
gcloud auth login
gcloud config set project my-gcp-project
gcloud auth application-default login
```

## Step 2: Enable required APIs

```bash
gcloud services enable \
  iam.googleapis.com \
  iamcredentials.googleapis.com \
  cloudresourcemanager.googleapis.com \
  sts.googleapis.com
```

## Step 3: Create Workload Identity Federation pool and provider

```bash
# Create the WIF pool
gcloud iam workload-identity-pools create "github-actions" \
  --project="my-gcp-project" \
  --location="global" \
  --display-name="GitHub Actions"

# Create the OIDC provider for GitHub
gcloud iam workload-identity-pools providers create-oidc "github" \
  --project="my-gcp-project" \
  --location="global" \
  --workload-identity-pool="github-actions" \
  --display-name="GitHub" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
  --attribute-condition="assertion.repository=='<ORG>/<REPO>'" \
  --issuer-uri="https://token.actions.githubusercontent.com"
```

## Step 4: Create CI service account (if not exists)

```bash
# Check if it already exists
gcloud iam service-accounts describe \
  ci-pipeline-sa@my-gcp-project.iam.gserviceaccount.com 2>/dev/null \
  && echo "Already exists" \
  || gcloud iam service-accounts create ci-pipeline-sa \
    --display-name="CI Pipeline Service Account"

# Grant roles (idempotent)
for role in \
  roles/aiplatform.user \
  roles/discoveryengine.admin \
  roles/modelarmor.user \
  roles/run.admin \
  roles/storage.admin; do
  gcloud projects add-iam-policy-binding my-gcp-project \
    --member="serviceAccount:ci-pipeline-sa@my-gcp-project.iam.gserviceaccount.com" \
    --role="$role" \
    --quiet
done
```

## Step 5: Allow GitHub Actions to impersonate the SA

```bash
# Get the project number
PROJECT_NUMBER=$(gcloud projects describe my-gcp-project \
  --format="value(projectNumber)")

# Allow the WIF pool to impersonate the service account
gcloud iam service-accounts add-iam-policy-binding \
  ci-pipeline-sa@my-gcp-project.iam.gserviceaccount.com \
  --project="my-gcp-project" \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github-actions/attribute.repository/<ORG>/<REPO>"
```

## Step 6: Get the WIF provider resource name

```bash
# This is what goes into GitHub secrets
echo "WIF_PROVIDER value:"
echo "projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github-actions/providers/github"
```

## Step 7: Add GitHub repository secrets

Go to https://github.com/<ORG>/<REPO>/settings/secrets/actions
and add:

| Secret | Value |
|--------|-------|
| `WIF_PROVIDER` | `projects/{PROJECT_NUMBER}/locations/global/workloadIdentityPools/github-actions/providers/github` |
| `CI_SERVICE_ACCOUNT` | `ci-pipeline-sa@my-gcp-project.iam.gserviceaccount.com` |

Add repository variable:

| Variable | Value |
|----------|-------|
| `GEMINI_APP_ID` | Your Gemini Enterprise app ID (if you have one) |

## Step 8: Verify CI terraform plan works

Push a dummy commit or re-run the CI workflow. The `Terraform Plan`
job should now authenticate and run `terraform plan` instead of
skipping.

## Step 9: Run the quickstart validation (#2)

```bash
cd /path/to/AIPatterns

# Copy tfvars
cp terraform/environments/dev/terraform.tfvars.example \
   terraform/environments/dev/terraform.tfvars

# Edit with your actual values
# vim terraform/environments/dev/terraform.tfvars

# Deploy infrastructure
cd terraform/environments/dev
terraform init
terraform plan
terraform apply
cd ../../..

# Deploy the Foundational archetype
uv run python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id my-gcp-project \
  --region us-central1 \
  --display-name "Foundational Agent"

# Note the RESOURCE_NAME from the output, then register:
# uv run python scripts/register_agent.py \
#   --project-id my-gcp-project \
#   --app-id YOUR_GEMINI_APP_ID \
#   --agent-name "Foundational Agent" \
#   --reasoning-engine-id RESOURCE_ID_FROM_ABOVE

# Run evaluation
# uv run python scripts/run_evaluation.py \
#   --test-cases src/evaluation/test_cases/foundational.yaml \
#   --agent-engine-id RESOURCE_ID \
#   --project-id my-gcp-project
```

## Step 10: Verify

- [ ] `terraform plan` CI job runs (not skipped)
- [ ] `terraform apply` succeeds locally
- [ ] Agent deploys to Agent Engine
- [ ] Agent registered in Gemini Enterprise (if app ID available)
- [ ] Evaluation tests pass against deployed agent
- [ ] Agent appears in Gemini Enterprise UI
