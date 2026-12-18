resource "aws_cloudwatch_log_group" "api" {
  name              = "/aws/lambda/${var.name_prefix}-api"
  retention_in_days = var.cloudwatch_retention_days
}

resource "aws_lambda_function" "api" {
  function_name    = "${var.name_prefix}-api"
  description      = "Andaaz Se FastAPI + Mangum REST API"
  role             = var.role_arn
  handler          = "app.main.handler"
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)
  memory_size      = var.memory_size
  timeout          = var.timeout

  environment {
    variables = {
      APP_ENV              = var.environment
      LOG_LEVEL            = "INFO"
      S3_BUCKET_NAME       = var.s3_bucket_name
      DYNAMODB_TABLE_NAME  = var.dynamodb_table_name
      SQS_QUEUE_URL        = var.sqs_queue_url
      CORS_ORIGINS         = join(",", var.cors_origins)
      BEDROCK_REGION       = var.bedrock_region
      BEDROCK_MODEL_ID     = var.bedrock_model_id
    }
  }

  depends_on = [aws_cloudwatch_log_group.api]
}
