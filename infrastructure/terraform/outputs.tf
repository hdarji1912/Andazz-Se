output "api_endpoint" {
  description = "Public HTTPS API Gateway endpoint for frontend VITE_API_BASE_URL."
  value       = module.api_gateway.api_endpoint
}

output "frontend_url" {
  description = "Public CloudFront HTTPS URL for Andaaz Se."
  value       = module.cloudfront.frontend_url
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID for cache invalidation."
  value       = module.cloudfront.distribution_id
}

output "frontend_bucket_name" {
  description = "Private S3 bucket hosting frontend production build."
  value       = module.frontend.bucket_name
}

output "audio_bucket_name" {
  description = "Private S3 bucket storing audio recordings and transcripts."
  value       = module.s3.bucket_name
}

output "dynamodb_table_name" {
  description = "DynamoDB table storing recipe records and status."
  value       = module.dynamodb.table_name
}

output "sqs_queue_url" {
  description = "SQS queue URL for asynchronous recipe processing."
  value       = module.sqs.queue_url
}

output "sqs_dlq_arn" {
  description = "SQS Dead Letter Queue ARN for failed recipe jobs."
  value       = module.sqs.dlq_arn
}

output "api_lambda_function_name" {
  description = "FastAPI API Lambda function name."
  value       = module.lambda_api.function_name
}

output "worker_lambda_function_name" {
  description = "Async Worker Lambda function name."
  value       = module.lambda_worker.function_name
}

output "github_deploy_role_arn" {
  description = "IAM Role ARN to set as GitHub variable AWS_DEPLOY_ROLE_ARN for OIDC deployments."
  value       = module.iam.github_deploy_role_arn
}

output "bedrock_model_available" {
  description = "Whether the configured base Bedrock model ID is available in bedrock_region."
  value       = module.bedrock.model_available_in_region
}
