output "queue_id" {
  value = aws_sqs_queue.recipe_processing.id
}

output "queue_url" {
  value = aws_sqs_queue.recipe_processing.url
}

output "queue_arn" {
  value = aws_sqs_queue.recipe_processing.arn
}

output "queue_name" {
  value = aws_sqs_queue.recipe_processing.name
}

output "dlq_arn" {
  value = aws_sqs_queue.recipe_dlq.arn
}

output "dlq_name" {
  value = aws_sqs_queue.recipe_dlq.name
}
