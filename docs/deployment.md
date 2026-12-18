# Andaaz Se — Full AWS Deployment Guide

## 1. Enable Amazon Bedrock Model Access

Before applying Terraform or running inference:
1. Open **AWS Console → Amazon Bedrock → Model access** in your target `bedrock_region` (default `us-east-2`, Ohio).
2. Request/verify access for the model configured in `bedrock_model_id` (default `us.anthropic.claude-3-5-sonnet-20241022-v2:0`).

---

## 2. Bootstrap Remote State & Deploy Infrastructure

```bash
# Step 1: Bootstrap Terraform state S3 bucket (one-time)
cd infrastructure/terraform/bootstrap
terraform init
terraform apply -var="state_bucket_name=andaaz-se-tfstate-<account-id>"

# Step 2: Update environments/dev/backend.hcl with that bucket name, then package backend + agents
cd ../../..
./infrastructure/terraform/scripts/package_backend.sh

# Step 3: Deploy dev stack
cd infrastructure/terraform
terraform init -backend-config=environments/dev/backend.hcl
terraform plan -var-file=environments/dev/terraform.tfvars -out=dev.tfplan
terraform apply dev.tfplan
```

---

## 3. Deploy React Frontend

```bash
./infrastructure/terraform/scripts/deploy_frontend.sh
```

This script reads `api_endpoint`, `frontend_bucket_name`, and `cloudfront_distribution_id` from Terraform outputs, builds `frontend/dist` with `VITE_API_BASE_URL` pointing to API Gateway, syncs assets to the private S3 bucket, and invalidates CloudFront (`/*`).

---

## 4. Configure GitHub Actions OIDC CI/CD

After your initial `terraform apply`:
1. Copy `terraform output -raw github_deploy_role_arn`.
2. In GitHub Repository **Settings → Secrets and variables → Actions → Variables**, add:
   - `AWS_DEPLOY_ROLE_ARN` = `<github_deploy_role_arn>`
   - `TF_STATE_BUCKET` = `<your-bootstrap-state-bucket>`
   - `AWS_REGION` = `us-east-2`
3. `.github/workflows/ci.yml` validates code and Terraform on PRs/pushes; `.github/workflows/terraform-deploy.yml` deploys infrastructure, backend Lambda ZIP, and frontend S3/CloudFront automatically using temporary OIDC tokens (never long-lived IAM keys).
