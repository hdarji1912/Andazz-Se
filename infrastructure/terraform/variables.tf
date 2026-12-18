variable "project_name" {
  type        = string
  description = "Project slug used for naming and tagging AWS resources."
  default     = "andaaz-se"
}

variable "environment" {
  type        = string
  description = "Deployment environment (dev, staging, prod)."
  default     = "dev"

  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "environment must be one of: dev, staging, prod."
  }
}

variable "aws_region" {
  type        = string
  description = "Primary AWS region for S3, DynamoDB, API Gateway, SQS, Lambda, and Transcribe."
  default     = "ap-south-1"
}

variable "bedrock_region" {
  type        = string
  description = "AWS region hosting Amazon Bedrock model inference."
  default     = "ap-south-1"
}

variable "bedrock_model_id" {
  type        = string
  description = "Amazon Bedrock foundation model ID or cross-region inference profile ID."
  default     = "apac.anthropic.claude-3-5-sonnet-20241022-v2:0"
}

variable "audio_bucket_name" {
  type        = string
  description = "Optional custom S3 bucket name for private audio uploads; defaults to <project>-audio-<env>-<account_id>."
  default     = ""
}

variable "frontend_bucket_name" {
  type        = string
  description = "Optional custom S3 bucket name for frontend static hosting; defaults to <project>-web-<env>-<account_id>."
  default     = ""
}

variable "dynamodb_table_name" {
  type        = string
  description = "Optional custom DynamoDB table name; defaults to AndaazSeRecipes-<env>."
  default     = ""
}

variable "lambda_api_memory_mb" {
  type        = number
  description = "Memory size (MB) for the FastAPI API Lambda function."
  default     = 512
}

variable "lambda_api_timeout_seconds" {
  type        = number
  description = "Timeout (seconds) for the FastAPI API Lambda function."
  default     = 30
}

variable "lambda_worker_memory_mb" {
  type        = number
  description = "Memory size (MB) for the async SQS Worker Lambda function."
  default     = 1024
}

variable "lambda_worker_timeout_seconds" {
  type        = number
  description = "Timeout (seconds) for the async SQS Worker Lambda function."
  default     = 300
}

variable "lambda_zip_path" {
  type        = string
  description = "Path to the pre-built backend Lambda deployment ZIP relative to infrastructure/terraform/."
  default     = "dist/andaaz-se-backend.zip"
}

variable "api_cors_origins" {
  type        = list(string)
  description = "Additional CORS origins allowed by API Gateway and S3 presigned uploads (CloudFront URL is automatically included)."
  default     = ["http://localhost:5173", "http://127.0.0.1:5173"]
}

variable "frontend_domain" {
  type        = string
  description = "Optional custom domain name for CloudFront (leave empty to use default CloudFront domain)."
  default     = ""
}

variable "acm_certificate_arn" {
  type        = string
  description = "Optional ACM certificate ARN in us-east-1 when frontend_domain is set."
  default     = ""
}

variable "cloudwatch_retention_days" {
  type        = number
  description = "CloudWatch log retention in days."
  default     = 14
}

variable "audio_expiration_days" {
  type        = number
  description = "Days before raw uploaded audio files expire in S3."
  default     = 7
}

variable "transcript_expiration_days" {
  type        = number
  description = "Days before Transcribe output JSON files expire in S3."
  default     = 30
}

variable "alarm_notification_email" {
  type        = string
  description = "Optional email address for CloudWatch / DLQ / Budget alarm notifications."
  default     = ""
}

variable "monthly_budget_usd" {
  type        = number
  description = "Monthly AWS cost budget alert threshold in USD."
  default     = 20
}

variable "github_repository" {
  type        = string
  description = "GitHub repository in <owner>/<repo> format allowed to assume the OIDC deploy role."
  default     = "hdarji1912/Andazz-Se"
}

variable "github_allowed_branches" {
  type        = list(string)
  description = "Git branches permitted to assume the GitHub Actions OIDC deploy role."
  default     = ["main"]
}

variable "create_github_oidc_provider" {
  type        = bool
  description = "Set true to create the GitHub OIDC provider in IAM; false if one already exists in the AWS account."
  default     = true
}

variable "enable_deletion_protection" {
  type        = bool
  description = "Enable DynamoDB deletion protection and S3 prevent_destroy safeguards (recommended true for prod)."
  default     = false
}
