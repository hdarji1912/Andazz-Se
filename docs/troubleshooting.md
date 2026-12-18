# Andaaz Se — Troubleshooting Guide

## 1. Terraform Errors

- **`Error: Backend initialization required` or `bucket` missing:** Ensure `infrastructure/terraform/bootstrap` has been applied and `environments/<env>/backend.hcl` specifies the created bucket name.
- **`Error: Invalid value for variable "lambda_zip_path"` / `filebase64sha256` file not found:** Run `./infrastructure/terraform/scripts/package_backend.sh` before `terraform plan` / `terraform apply` so `infrastructure/terraform/dist/andaaz-se-backend.zip` exists.
- **`EntityAlreadyExists` on `aws_iam_openid_connect_provider`:** An OIDC provider for `token.actions.githubusercontent.com` already exists in your AWS account. Set `create_github_oidc_provider = false` in `terraform.tfvars`.

## 2. IAM & OIDC Errors

- **`Not authorized to perform sts:AssumeRoleWithWebIdentity` in GitHub Actions:** Confirm `github_repository` (`hdarji1912/Andazz-Se`) and `github_allowed_branches` in `terraform.tfvars` match the branch triggering the workflow.
- **Worker fails to call Bedrock (`AccessDeniedException`):** Ensure `bedrock_model_id` matches the model/inference-profile enabled in `bedrock_region` and that the IAM policy in `modules/bedrock/main.tf` covers both the `inference-profile/*` and underlying `foundation-model/*` ARN.

## 3. Lambda Packaging Errors

- **`No module named 'pydantic_core._pydantic_core'` inside AWS Lambda:** Dependencies were installed with Windows/macOS wheels instead of Linux `x86_64`. Always build with `package_backend.sh` (`--platform manylinux2014_x86_64 --python-version 3.12`) or inside a `public.ecr.aws/lambda/python:3.12` container.
- **Package exceeds 250 MB uncompressed limit:** Move heavy dependencies or FFmpeg binaries into a Lambda Container Image (ECR) or Lambda Layer.

## 4. Amazon Transcribe & Audio Errors

- **`TRANSCRIBE_BAD_REQUEST`:** Verify browser/file audio is one of `wav`, `mp3`, `mp4`, `m4a`, `flac`, `ogg`, or `amr`. The browser recorder converts microphone streams to 16-bit PCM `.wav` automatically.
- **`EMPTY_TRANSCRIPT`:** Ensure the recording has audible speech longer than 1–2 seconds.

## 5. S3 & API Gateway CORS Errors

- **403 / CORS blocked on S3 pre-signed PUT:** Check that `api_cors_origins` (or CloudFront `frontend_url`) matches the browser origin and the PUT `Content-Type` header exactly matches the `content_type` sent to `POST /upload-url`.
- **API Gateway 500 on Lambda:** Inspect `/aws/lambda/andaaz-se-<env>-api` in CloudWatch Logs; ensure `CORS_ORIGINS`, `S3_BUCKET_NAME`, `DYNAMODB_TABLE_NAME`, and `SQS_QUEUE_URL` environment variables are populated by Terraform.
