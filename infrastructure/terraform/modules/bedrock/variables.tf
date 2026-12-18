terraform {
  required_providers {
    aws = {
      source                = "hashicorp/aws"
      version               = "~> 5.80"
      configuration_aliases = [aws.bedrock]
    }
  }
}

variable "bedrock_region" {
  type = string
}

variable "bedrock_model_id" {
  type = string
}

variable "account_id" {
  type = string
}
