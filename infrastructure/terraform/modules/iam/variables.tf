variable "name_prefix" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "account_id" {
  type = string
}

variable "audio_bucket_arn" {
  type = string
}

variable "frontend_bucket_arn" {
  type = string
}

variable "dynamodb_table_arn" {
  type = string
}

variable "sqs_queue_arn" {
  type = string
}

variable "bedrock_invoke_policy_json" {
  type = string
}

variable "github_repository" {
  type = string
}

variable "github_allowed_branches" {
  type = list(string)
}

variable "create_github_oidc_provider" {
  type    = bool
  default = true
}

variable "state_bucket_name" {
  type    = string
  default = ""
}
