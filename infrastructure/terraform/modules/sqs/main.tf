resource "aws_sqs_queue" "recipe_dlq" {
  name                      = "${var.name_prefix}-recipe-dlq"
  message_retention_seconds = 1209600 # 14 days
  sqs_managed_sse_enabled   = true
}

resource "aws_sqs_queue" "recipe_processing" {
  name                       = "${var.name_prefix}-recipe-queue"
  visibility_timeout_seconds = var.worker_timeout_seconds + 60
  message_retention_seconds  = 345600 # 4 days
  receive_wait_time_seconds  = 10
  sqs_managed_sse_enabled    = true

  redrive_policy = jsonencode({
    deadLetterTargetArn = aws_sqs_queue.recipe_dlq.arn
    maxReceiveCount     = 3
  })
}
