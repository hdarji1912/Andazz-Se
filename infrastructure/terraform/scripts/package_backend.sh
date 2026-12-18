#!/usr/bin/env bash
set -euo pipefail

# Build Linux x86_64 Lambda deployment package combining backend/app and root agents/
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TF_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${TF_DIR}/../.." && pwd)"

BUILD_DIR="${TF_DIR}/dist/build"
OUTPUT_ZIP="${TF_DIR}/dist/andaaz-se-backend.zip"

echo "==> Cleaning previous build artifacts"
rm -rf "${BUILD_DIR}" "${OUTPUT_ZIP}"
mkdir -p "${BUILD_DIR}"

echo "==> Installing Linux x86_64 (Python 3.12) runtime dependencies"
python3 -m pip install \
  --platform manylinux2014_x86_64 \
  --implementation cp \
  --python-version 3.12 \
  --only-binary=:all: \
  --upgrade \
  --target "${BUILD_DIR}" \
  -r "${REPO_ROOT}/backend/requirements.txt" \
  -r "${REPO_ROOT}/agents/requirements.txt"

echo "==> Copying backend application and root multimodal agents"
cp -R "${REPO_ROOT}/backend/app" "${BUILD_DIR}/app"
cp -R "${REPO_ROOT}/agents" "${BUILD_DIR}/agents"

# Strip tests, caches, and local env files from the Lambda package
find "${BUILD_DIR}" -type d \( -name "__pycache__" -o -name "tests" -o -name ".pytest_cache" \) -prune -exec rm -rf {} +
find "${BUILD_DIR}" -type f \( -name "*.pyc" -o -name ".env" \) -delete

UNZIPPED_MB=$(du -sm "${BUILD_DIR}" | awk '{print $1}')
echo "==> Uncompressed package size: ${UNZIPPED_MB} MB (AWS Lambda limit: 250 MB)"
if [ "${UNZIPPED_MB}" -ge 245 ]; then
  echo "ERROR: Package approaches Lambda 250 MB uncompressed limit. Switch to ECR container image."
  exit 1
fi

echo "==> Creating deployment ZIP at ${OUTPUT_ZIP}"
(cd "${BUILD_DIR}" && zip -qr "${OUTPUT_ZIP}" .)
ZIP_MB=$(du -sm "${OUTPUT_ZIP}" | awk '{print $1}')
echo "==> Done: ${OUTPUT_ZIP} (${ZIP_MB} MB)"
