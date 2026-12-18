# Remote S3 state backend with S3-native locking (Terraform >= 1.10 use_lockfile = true).
# Initialize per environment using:
#   terraform init -backend-config=environments/dev/backend.hcl
#   terraform init -backend-config=environments/prod/backend.hcl -reconfigure

terraform {
  backend "s3" {
    encrypt      = true
    use_lockfile = true
  }
}
