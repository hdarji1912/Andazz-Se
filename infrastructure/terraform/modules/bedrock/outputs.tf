output "bedrock_region" {
  value = var.bedrock_region
}

output "bedrock_model_id" {
  value = var.bedrock_model_id
}

output "invoke_policy_json" {
  description = "Least-privilege IAM policy document scoped to the configured Bedrock model."
  value       = data.aws_iam_policy_document.bedrock_invoke.json
}

output "model_available_in_region" {
  description = "Whether the base foundation model ID is listed in the selected Bedrock region."
  value       = contains(local.available_model_ids, local.base_model_id)
}
