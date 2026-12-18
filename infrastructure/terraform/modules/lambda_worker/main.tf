resource "aws_cloudwatch_log_group" "worker" {
  name              = "/aws/lambda/${var.name_prefix}-worker"
  retention_in_days = var.cloudwatch_retention_days
}

resource "aws_lambda_function" "worker" {
  function_name    = "${var.name_prefix}-worker"
  description      = "Andaaz Se async SQS worker for Amazon Transcribe and Strands Agent + Bedrock"
  role             = var.role_arn
  handler          = "app.worker.lambda_handler"
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  filename         = var.lambda_zip_path
  source_code_hash = filebase64sha256(var.lambda_zip_path)
  memory_size      = var.memory_size
  timeout          = var.timeout

  environment {
    variables = {
      APP_ENV             = var.environment
      LOG_LEVEL           = "INFO"
      S3_BUCKET_NAME      = var.s3_bucket_name
      DYNAMODB_TABLE_NAME = var.dynamodb_table_name
      TRANSCRIBE_REGION   = var.aws_region
      BEDROCK_REGION      = var.bedrock_region
      BEDROCK_MODEL_ID    = var.bedrock_model_id
    }
  }

  depends_on = [aws_cloudwatch_log_group.worker]
}

resource "aws_lambda_event_source_mapping" "sqs_trigger" {
  event_source_arn                   = var.sqs_queue_arn
  function_name                      = aws_lambda_function.worker.arn
  batch_size                         = 1
  maximum_batching_window_in_seconds = 0
  function_response_types            = ["ReportBatchItemFailures"]
}
