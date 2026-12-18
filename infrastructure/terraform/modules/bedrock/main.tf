# Query active Bedrock foundation models in the configured Bedrock region
# to surface availability during terraform plan/apply.
data "aws_bedrock_foundation_models" "available" {
  provider = aws.bedrock
}

locals {
  # Strip optional cross-region inference profile prefix (e.g. apac., us., eu.)
  base_model_id = replace(var.bedrock_model_id, "/^(us|eu|apac|global)\\./", "")
  is_inference_profile = can(regex("^(us|eu|apac|global)\\.", var.bedrock_model_id))

  foundation_model_arns = [
    "arn:aws:bedrock:*::foundation-model/${local.base_model_id}"
  ]

  inference_profile_arns = local.is_inference_profile ? [
    "arn:aws:bedrock:${var.bedrock_region}:${var.account_id}:inference-profile/${var.bedrock_model_id}"
  ] : []

  allowed_bedrock_resources = concat(local.foundation_model_arns, local.inference_profile_arns)

  available_model_ids = [
    for m in data.aws_bedrock_foundation_models.available.model_summaries : m.model_id
  ]
}

data "aws_iam_policy_document" "bedrock_invoke" {
  statement {
    sid    = "InvokeConfiguredBedrockModel"
    effect = "Allow"
    actions = [
      "bedrock:InvokeModel",
      "bedrock:InvokeModelWithResponseStream",
    ]
    resources = local.allowed_bedrock_resources
  }
}
