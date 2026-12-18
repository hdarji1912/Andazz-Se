variable "name_prefix" {
  type = string
}

variable "lambda_function_name" {
  type = string
}

variable "lambda_invoke_arn" {
  type = string
}

variable "cors_allowed_origins" {
  type = list(string)
}

variable "cloudwatch_retention_days" {
  type    = number
  default = 14
}
