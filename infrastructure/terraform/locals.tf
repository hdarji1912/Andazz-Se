locals {
  account_id  = data.aws_caller_identity.current.account_id
  name_prefix = "${var.project_name}-${var.environment}"

  audio_bucket_name = (
    var.audio_bucket_name != ""
    ? var.audio_bucket_name
    : "${var.project_name}-audio-${var.environment}-${local.account_id}"
  )

  frontend_bucket_name = (
    var.frontend_bucket_name != ""
    ? var.frontend_bucket_name
    : "${var.project_name}-web-${var.environment}-${local.account_id}"
  )

  dynamodb_table_name = (
    var.dynamodb_table_name != ""
    ? var.dynamodb_table_name
    : "AndaazSeRecipes-${var.environment}"
  )

  common_tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
    Repository  = var.github_repository
  }
}
