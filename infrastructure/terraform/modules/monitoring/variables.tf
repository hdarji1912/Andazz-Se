variable "name_prefix" {
  type = string
}

variable "api_function_name" {
  type = string
}

variable "worker_function_name" {
  type = string
}

variable "sqs_queue_name" {
  type = string
}

variable "sqs_dlq_name" {
  type = string
}

variable "alarm_notification_email" {
  type    = string
  default = ""
}

variable "monthly_budget_usd" {
  type    = number
  default = 20
}
