output "sns_topic_arn" {
  value = length(aws_sns_topic.alerts) > 0 ? aws_sns_topic.alerts[0].arn : null
}

output "alarm_names" {
  value = [
    aws_cloudwatch_metric_alarm.api_lambda_errors.alarm_name,
    aws_cloudwatch_metric_alarm.worker_lambda_errors.alarm_name,
    aws_cloudwatch_metric_alarm.dlq_messages_visible.alarm_name,
    aws_cloudwatch_metric_alarm.queue_age.alarm_name,
  ]
}
