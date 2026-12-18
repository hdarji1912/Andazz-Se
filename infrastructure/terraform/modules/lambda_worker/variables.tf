variable "name_prefix" {
  type = string
}

variable "environment" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "role_arn" {
  type = string
}

variable "lambda_zip_path" {
  type = string
}

variable "memory_size" {
  type    = number
  default = 1024
}

variable "timeout" {
  type    = number
  default = 300
}

variable "cloudwatch_retention_days" {
  type    = number
  default = 14
}

variable "s3_bucket_name" {
  type = string
}

variable "dynamodb_table_name" {
  type = string
}

variable "sqs_queue_arn" {
  type = string
}

variable "bedrock_region" {
  type = string
}

variable "bedrock_model_id" {
  type = string
}
