# Quickstart: AI Platform & Catalog

## Prerequisites

- GCP project with Shared VPC, KMS, Secret Manager, WIF configured
- Agent Engine allow-listed in `australia-southeast1`
- Terraform >= 1.5 installed
- Python >= 3.11 with `uv` (mandatory package manager)
- Docker installed
- GitLab access with CI/CD runners
- `gcloud` CLI authenticated

## 1. Clone and setup

```bash
git clone <repo-url>
cd AIPatterns
uv sync
```

## 2. Configure environment

```bash
export PROJECT_ID="your-project-id"
export REGION="australia-southeast1"
export GEMINI_APP_ID="your-gemini-enterprise-app-id"

# Copy and fill in terraform vars
cp terraform/environments/dev/terraform.tfvars.example \
   terraform/environments/dev/terraform.tfvars
```

## 3. Deploy infrastructure (Pattern B)

```bash
cd terraform/environments/dev
terraform init
terraform plan
terraform apply
```

This creates: VPC subnet for PSC, network attachment, Cloud DNS zone,
IAM bindings, Artifact Registry, Cloud Run services.

## 4. Deploy a sample agent

```bash
cd ../../..
python scripts/deploy_agent.py \
  --agent-dir src/archetypes/foundational \
  --project-id $PROJECT_ID \
  --region $REGION
```

## 5. Register with Gemini Enterprise

```bash
python scripts/register_agent.py \
  --project-id $PROJECT_ID \
  --app-id $GEMINI_APP_ID \
  --agent-name "Foundational Agent" \
  --reasoning-engine-id <output-from-step-4>
```

## 6. Run evaluation tests

```bash
pytest tests/evaluation/ -v --agent-id <agent-id>
```

## 7. Run full CI pipeline locally

```bash
# Lint
uv run ruff check src/ && shellcheck scripts/*.sh
terraform -chdir=terraform/modules validate

# Test
uv run pytest tests/ -v

# Deploy + register (handled by GitLab CI in production)
```

## Verify

- Agent appears in Gemini Enterprise UI
- `terraform plan` shows no drift
- Evaluation tests pass
- Model Armor sanitization returns expected filter results
