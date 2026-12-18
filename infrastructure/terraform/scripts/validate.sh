#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TF_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${TF_DIR}/../.." && pwd)"

echo "==> 1. Checking Terraform formatting"
terraform -chdir="${TF_DIR}" fmt -check -recursive

echo "==> 2. Validating Terraform configuration (without remote backend)"
terraform -chdir="${TF_DIR}" init -backend=false
terraform -chdir="${TF_DIR}" validate

echo "==> 3. Running backend tests & linter"
(cd "${REPO_ROOT}/backend" && ruff check app tests && pytest -v)

echo "==> 4. Running root multimodal agents tests"
(cd "${REPO_ROOT}" && pytest agents/tests -v)

echo "==> 5. Running frontend tests & production build"
(cd "${REPO_ROOT}/frontend" && npm test && npm run build)

echo "==> All validations passed!"
