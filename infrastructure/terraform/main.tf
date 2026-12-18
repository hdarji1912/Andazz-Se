module "frontend" {
  source = "./modules/frontend"

  bucket_name   = local.frontend_bucket_name
  force_destroy = !var.enable_deletion_protection
}

module "cloudfront" {
  source = "./modules/cloudfront"

  name_prefix                          = local.name_prefix
  frontend_bucket_id                   = module.frontend.bucket_id
  frontend_bucket_arn                  = module.frontend.bucket_arn
  frontend_bucket_regional_domain_name = module.frontend.bucket_regional_domain_name
  frontend_domain                      = var.frontend_domain
  acm_certificate_arn                  = var.acm_certificate_arn
}

locals {
  resolved_cors_origins = distinct(concat(var.api_cors_origins, [module.cloudfront.frontend_url]))
}

module "s3" {
  source = "./modules/s3"

  bucket_name                = local.audio_bucket_name
  cors_allowed_origins       = local.resolved_cors_origins
  audio_expiration_days      = var.audio_expiration_days
  transcript_expiration_days = var.transcript_expiration_days
  force_destroy              = !var.enable_deletion_protection
}

module "dynamodb" {
  source = "./modules/dynamodb"

  table_name                  = local.dynamodb_table_name
  deletion_protection_enabled = var.enable_deletion_protection
}

module "sqs" {
  source = "./modules/sqs"

  name_prefix            = local.name_prefix
  worker_timeout_seconds = var.lambda_worker_timeout_seconds
}

module "bedrock" {
  source = "./modules/bedrock"

  providers = {
    aws.bedrock = aws.bedrock
  }

  bedrock_region   = var.bedrock_region
  bedrock_model_id = var.bedrock_model_id
  account_id       = local.account_id
}

module "iam" {
  source = "./modules/iam"

  name_prefix                 = local.name_prefix
  aws_region                  = var.aws_region
  account_id                  = local.account_id
  audio_bucket_arn            = module.s3.bucket_arn
  frontend_bucket_arn         = module.frontend.bucket_arn
  dynamodb_table_arn          = module.dynamodb.table_arn
  sqs_queue_arn               = module.sqs.queue_arn
  bedrock_invoke_policy_json  = module.bedrock.invoke_policy_json
  github_repository           = var.github_repository
  github_allowed_branches     = var.github_allowed_branches
  create_github_oidc_provider = var.create_github_oidc_provider
}

module "lambda_api" {
  source = "./modules/lambda_api"

  name_prefix               = local.name_prefix
  environment               = var.environment
  role_arn                  = module.iam.lambda_api_role_arn
  lambda_zip_path           = var.lambda_zip_path
  memory_size               = var.lambda_api_memory_mb
  timeout                   = var.lambda_api_timeout_seconds
  cloudwatch_retention_days = var.cloudwatch_retention_days
  s3_bucket_name            = module.s3.bucket_name
  dynamodb_table_name       = module.dynamodb.table_name
  sqs_queue_url             = module.sqs.queue_url
  cors_origins              = local.resolved_cors_origins
  bedrock_region            = var.bedrock_region
  bedrock_model_id          = var.bedrock_model_id
}

module "lambda_worker" {
  source = "./modules/lambda_worker"

  name_prefix               = local.name_prefix
  environment               = var.environment
  aws_region                = var.aws_region
  role_arn                  = module.iam.lambda_worker_role_arn
  lambda_zip_path           = var.lambda_zip_path
  memory_size               = var.lambda_worker_memory_mb
  timeout                   = var.lambda_worker_timeout_seconds
  cloudwatch_retention_days = var.cloudwatch_retention_days
  s3_bucket_name            = module.s3.bucket_name
  dynamodb_table_name       = module.dynamodb.table_name
  sqs_queue_arn             = module.sqs.queue_arn
  bedrock_region            = var.bedrock_region
  bedrock_model_id          = var.bedrock_model_id
}

module "api_gateway" {
  source = "./modules/api_gateway"

  name_prefix               = local.name_prefix
  lambda_function_name      = module.lambda_api.function_name
  lambda_invoke_arn         = module.lambda_api.invoke_arn
  cors_allowed_origins      = local.resolved_cors_origins
  cloudwatch_retention_days = var.cloudwatch_retention_days
}

module "monitoring" {
  source = "./modules/monitoring"

  name_prefix              = local.name_prefix
  api_function_name        = module.lambda_api.function_name
  worker_function_name     = module.lambda_worker.function_name
  sqs_queue_name           = module.sqs.queue_name
  sqs_dlq_name             = module.sqs.dlq_name
  alarm_notification_email = var.alarm_notification_email
  monthly_budget_usd       = var.monthly_budget_usd
}
