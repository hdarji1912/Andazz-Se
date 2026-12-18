#!/usr/bin/env bash
set -euo pipefail

# Build React frontend with Terraform API Gateway endpoint and deploy to S3 + CloudFront
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TF_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${TF_DIR}/../.." && pwd)"
FRONTEND_DIR="${REPO_ROOT}/frontend"

echo "==> Reading Terraform outputs from ${TF_DIR}"
API_ENDPOINT="$(terraform -chdir="${TF_DIR}" output -raw api_endpoint)"
FRONTEND_BUCKET="$(terraform -chdir="${TF_DIR}" output -raw frontend_bucket_name)"
DISTRIBUTION_ID="$(terraform -chdir="${TF_DIR}" output -raw cloudfront_distribution_id)"
FRONTEND_URL="$(terraform -chdir="${TF_DIR}" output -raw frontend_url)"

echo "==> Building frontend with VITE_API_BASE_URL=${API_ENDPOINT}"
cd "${FRONTEND_DIR}"
npm ci
VITE_API_BASE_URL="${API_ENDPOINT}" npm run build

echo "==> Syncing dist/ to s3://${FRONTEND_BUCKET}"
aws s3 sync dist/ "s3://${FRONTEND_BUCKET}" --delete

echo "==> Invalidating CloudFront cache (${DISTRIBUTION_ID})"
aws cloudfront create-invalidation --distribution-id "${DISTRIBUTION_ID}" --paths "/*"

echo "==> Frontend deployed at: ${FRONTEND_URL}"
