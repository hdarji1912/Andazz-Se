# Andaaz Se — Terraform CLI Operations & State Guide

**Terraform (`infrastructure/terraform/`) is the single source of truth for Andaaz Se AWS infrastructure.**
`infrastructure/template.yaml` (SAM) is preserved strictly for local reference and must not be deployed alongside Terraform to avoid duplicate resources.

---

## 1. Prerequisites

- **AWS CLI v2** (`aws --version`)
- **Terraform >= 1.10.0** (`terraform version`) — required for S3-native state locking (`use_lockfile = true`)
- **Python 3.12+** & `pip`
- **Node.js 20+** & `npm`
- **Git** & bash/zip tools (Git Bash or WSL on Windows for `.sh` packaging scripts)

Verify tools and AWS identity:

```bash
aws configure
aws sts get-caller-identity
terraform version
```

---

## 2. Remote State Bootstrap (One-Time Setup)

Terraform remote state uses a dedicated encrypted, versioned S3 bucket with **S3-native state locking (`use_lockfile = true`)**—no DynamoDB lock table is needed.

1. Choose a globally unique S3 bucket name (for example, `andaaz-se-tfstate-<your-account-id>`).
2. Bootstrap the state bucket:

```bash
cd infrastructure/terraform/bootstrap
terraform init
terraform apply -var="state_bucket_name=andaaz-se-tfstate-<your-account-id>" -var="aws_region=ap-south-1"
```

3. Update `infrastructure/terraform/environments/dev/backend.hcl` and `environments/prod/backend.hcl` with your created `bucket` name.

### State Migration & Recovery
- **Migrate an existing local state to S3:**
  ```bash
  terraform init -backend-config=environments/dev/backend.hcl -migrate-state
  ```
- **Switch between `dev` and `prod` state keys:**
  ```bash
  terraform init -backend-config=environments/prod/backend.hcl -reconfigure
  ```
- **Recover a corrupted or overwritten state:** Because S3 versioning is enabled on the state bucket, list versions via `aws s3api list-object-versions --bucket <state-bucket> --prefix andaaz-se/dev/terraform.tfstate` and restore the desired `VersionId`.

---

## 3. Packaging the Backend Lambda Bundle

Before running `terraform plan` or `terraform apply`, build the Linux `x86_64` deployment ZIP (`backend/app/` + root `agents/`):

```bash
chmod +x infrastructure/terraform/scripts/package_backend.sh
./infrastructure/terraform/scripts/package_backend.sh
```

This outputs `infrastructure/terraform/dist/andaaz-se-backend.zip` (checked against Lambda's 250 MB unzipped limit).

---

## 4. Terraform Workflow (Dev & Prod)

### Initialize & Validate
```bash
cd infrastructure/terraform
terraform init -backend-config=environments/dev/backend.hcl
terraform fmt -recursive
terraform validate
```

### Deploy `dev`
```bash
terraform plan -var-file=environments/dev/terraform.tfvars -out=dev.tfplan
terraform apply dev.tfplan
terraform output
```

### Deploy `prod`
```bash
terraform init -backend-config=environments/prod/backend.hcl -reconfigure
terraform plan -var-file=environments/prod/terraform.tfvars -out=prod.tfplan
terraform apply prod.tfplan
terraform output
```

---

## 5. Updating Infrastructure Safely

1. Edit variables in `environments/<env>/terraform.tfvars` (e.g., `bedrock_model_id`, `lambda_worker_memory_mb`, `alarm_notification_email`).
2. Run `terraform plan -var-file=environments/<env>/terraform.tfvars` and inspect every `+`, `~`, and `-` change.
3. Apply only after reviewing the plan.

---

## 6. Deploying Frontend & Backend Code

- **Frontend:**
  ```bash
  ./infrastructure/terraform/scripts/deploy_frontend.sh
  ```
- **Backend code change:**
  ```bash
  ./infrastructure/terraform/scripts/package_backend.sh
  cd infrastructure/terraform
  terraform apply -var-file=environments/dev/terraform.tfvars
  ```

---

## 7. Cleanup (Destroying Resources Safely)

- **Dev teardown:**
  ```bash
  cd infrastructure/terraform
  terraform init -backend-config=environments/dev/backend.hcl -reconfigure
  terraform destroy -var-file=environments/dev/terraform.tfvars
  ```
- **Production safeguard:** `environments/prod/terraform.tfvars` sets `enable_deletion_protection = true` on DynamoDB and `prevent_destroy` on the bootstrap state bucket so production recipes and Terraform state are never wiped accidentally.

---

## 8. Cost Assumptions (Student Hackathon Budget)

All core resources run pay-per-use serverless:
- **Zero-idle-cost services:** API Gateway HTTP API, AWS Lambda, DynamoDB On-Demand, SQS, CloudFront data transfer, Amazon Transcribe, Amazon Bedrock (billed strictly per request / audio minute / token).
- **Small idle storage costs (even with zero traffic):**
  - S3 storage for frontend assets + Terraform state versions (~pennies/month, mitigated by 7-day `uploads/` and 30-day `transcripts/` lifecycle expiration).
  - CloudWatch Logs retention (capped at 14 days in `dev`, 30 days in `prod`).
  - Estimated monthly cost for light hackathon demos (< 100 voice notes/month): typically **\$1–\$8 USD/month** depending on Bedrock token volume and Transcribe minutes (configured with an AWS Budgets alert threshold in `monthly_budget_usd`).
