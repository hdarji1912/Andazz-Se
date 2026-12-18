# Deployment, Demo & Troubleshooting Guide

## Prerequisites

1. **AWS Account** with IAM permissions to deploy CloudFormation, S3, CloudFront, API Gateway, Lambda, DynamoDB, Transcribe, Bedrock, CloudWatch, and Budgets.
2. **Amazon Bedrock Access**: Enable model access for `anthropic.claude-3-5-sonnet-20241022-v2:0` (and cross-region inference profile `us.anthropic.claude-3-5-sonnet-20241022-v2:0`) in `us-east-1` (or your chosen `BedrockRegion`).
3. **AWS SAM CLI** installed locally for manual deployments (`sam --version`).

---

## Deployment Checklist (AWS SAM)

1. Copy and customize `infrastructure/samconfig.toml.example` -> `infrastructure/samconfig.toml`.
2. Build and deploy the backend + infrastructure stack (only after verifying AWS credentials and approving deployment):
   ```bash
   cd infrastructure
   sam build --template-file template.yaml
   sam deploy --guided
   ```
3. Note the stack outputs: `ApiEndpoint`, `FrontendBucketName`, `FrontendUrl`.
4. Build and upload the React frontend:
   ```bash
   cd ../frontend
   VITE_API_BASE_URL=<ApiEndpoint> npm run build
   aws s3 sync dist/ s3://<FrontendBucketName> --delete
   ```
5. Update `CorsAllowOrigin` parameter on the SAM stack to `<FrontendUrl>` in production so S3 pre-signed uploads and API Gateway restrict CORS to your CloudFront origin.

---

## GitHub Actions CI/CD (OIDC)

`.github/workflows/ci.yml` runs on every push/PR:
- Frontend tests (`vitest`) & production `vite build`.
- Backend lint (`ruff`) & `pytest` suite.
- `cfn-lint` validation on `infrastructure/template.yaml`.
- Optional `deploy-aws-dev` job using GitHub OIDC (`vars.AWS_DEPLOY_ROLE_ARN`)—no static IAM access keys required.

---

## Demo Instructions

1. Start local backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`), or open `<FrontendUrl>`.
2. Click **Start Recording** on the Landing Page (`/create/record`).
3. Select **Gujarati (`gu-IN`)** or **Hindi (`hi-IN`)** and speak a traditional recipe such as:
   > *"Be cup ghau no lot lo, thodu haldar, do mutthi besan ane ek chamchi tel nakhine jab tak achha colour aa jaye tya sudhi seko."*
4. Stop recording, preview playback, and click **Upload & Extract Recipe**.
5. Watch the live Processing Status transitions (`UPLOADED` → `TRANSCRIBING` → `UNDERSTANDING` → `READY`).
6. Inspect the **Andaz Meter** on the Result page, click **Edit & Confirm**, confirm measurements, and save.

---

## Known Limitations & Remaining Manual Steps

- **Local AWS Credentials**: No AWS credentials or Bedrock access are configured in the current local environment; running the full live AWS Transcribe + Bedrock pipeline requires configuring AWS credentials (`aws configure`) and deploying `infrastructure/template.yaml` (or providing `S3_BUCKET_NAME` and `DYNAMODB_TABLE_NAME` in `backend/.env`).
- **AWS SAM CLI**: `sam` CLI is not installed in the local machine PATH yet; install AWS SAM CLI before running `sam build` / `sam deploy` locally.
- **Gujarati & Hindi Dialect Accuracy**: Amazon Transcribe supports `gu-IN` and `hi-IN`, though heavy code-switching within a single sentence may transcribe phonetic approximations—the original transcript is always preserved verbatim and editable.
- **MVP Owner Isolation**: Uses `owner_id` / `X-User-Id` (`family-kitchen` default) ready to be wired to Amazon Cognito JWT `sub` claims for multi-tenant production auth.

---

## Troubleshooting

- **S3 Upload 403 / CORS error**: Ensure `CorsAllowOrigin` in `infrastructure/template.yaml` matches the browser's origin (`http://localhost:5173` locally or CloudFront URL in production) and `Content-Type` header matches the one sent to `POST /upload-url`.
- **Bedrock `AccessDeniedException`**: Confirm model access is enabled in the `BEDROCK_REGION` configured in `.env` / SAM parameters (`us-east-1` default).
- **Transcribe `EMPTY_TRANSCRIPT`**: Ensure microphone permission is granted and spoken audio is audible and longer than 1–2 seconds.
