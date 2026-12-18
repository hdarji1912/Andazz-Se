data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

# 1. API Lambda Role (FastAPI + Mangum): S3 presign/cleanup, DynamoDB CRUD, SQS SendMessage.
# NOTE: Deliberately has NO Bedrock or Transcribe permissions.
resource "aws_iam_role" "lambda_api" {
  name               = "${var.name_prefix}-api-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy_attachment" "lambda_api_logs" {
  role       = aws_iam_role.lambda_api.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_api_least_privilege" {
  name = "${var.name_prefix}-api-least-privilege"
  role = aws_iam_role.lambda_api.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AudioBucketPresignVerifyCleanup"
        Effect = "Allow"
        Action = [
          "s3:PutObject",
          "s3:GetObject",
          "s3:DeleteObject",
        ]
        Resource = "${var.audio_bucket_arn}/*"
      },
      {
        Sid      = "AudioBucketList"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = var.audio_bucket_arn
      },
      {
        Sid    = "DynamoDBRecipeCRUD"
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:DeleteItem",
          "dynamodb:Query",
        ]
        Resource = [
          var.dynamodb_table_arn,
          "${var.dynamodb_table_arn}/index/*",
        ]
      },
      {
        Sid      = "EnqueueAsyncProcessing"
        Effect   = "Allow"
        Action   = ["sqs:SendMessage"]
        Resource = var.sqs_queue_arn
      }
    ]
  })
}

# 2. Worker Lambda Role: SQS consume, S3 audio/transcript read/write, Transcribe, Bedrock, DynamoDB status/save.
resource "aws_iam_role" "lambda_worker" {
  name               = "${var.name_prefix}-worker-lambda-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
}

resource "aws_iam_role_policy_attachment" "lambda_worker_logs" {
  role       = aws_iam_role.lambda_worker.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy" "lambda_worker_least_privilege" {
  name = "${var.name_prefix}-worker-least-privilege"
  role = aws_iam_role.lambda_worker.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "AudioAndTranscriptS3Access"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
        ]
        Resource = "${var.audio_bucket_arn}/*"
      },
      {
        Sid      = "AudioBucketHeadList"
        Effect   = "Allow"
        Action   = ["s3:ListBucket"]
        Resource = var.audio_bucket_arn
      },
      {
        Sid    = "DynamoDBPipelineUpdates"
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:UpdateItem",
          "dynamodb:Query",
        ]
        Resource = [
          var.dynamodb_table_arn,
          "${var.dynamodb_table_arn}/index/*",
        ]
      },
      {
        Sid    = "SQSConsumeMessages"
        Effect = "Allow"
        Action = [
          "sqs:ReceiveMessage",
          "sqs:DeleteMessage",
          "sqs:GetQueueAttributes",
        ]
        Resource = var.sqs_queue_arn
      },
      {
        Sid    = "AmazonTranscribeBatchJobs"
        Effect = "Allow"
        Action = [
          "transcribe:StartTranscriptionJob",
          "transcribe:GetTranscriptionJob",
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role_policy" "lambda_worker_bedrock" {
  name   = "${var.name_prefix}-worker-bedrock"
  role   = aws_iam_role.lambda_worker.id
  policy = var.bedrock_invoke_policy_json
}

# 3. GitHub Actions OIDC Federation Role (no long-lived AWS keys)
resource "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 1 : 0

  url             = "https://token.actions.githubusercontent.com"
  client_id_list  = ["sts.amazonaws.com"]
  thumbprint_list = ["6938fd4d98bab03faadb97b34396831e3780aea1", "1c58a3a8518e8759bf075b76b750d4f2df264fcd"]
}

locals {
  oidc_provider_arn = (
    var.create_github_oidc_provider
    ? aws_iam_openid_connect_provider.github[0].arn
    : "arn:aws:iam::${var.account_id}:oidc-provider/token.actions.githubusercontent.com"
  )
  github_subjects = [
    for branch in var.github_allowed_branches : "repo:${var.github_repository}:ref:refs/heads/${branch}"
  ]
}

resource "aws_iam_role" "github_actions_deploy" {
  name = "${var.name_prefix}-github-deploy-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Federated = local.oidc_provider_arn
        }
        Action = "sts:AssumeRoleWithWebIdentity"
        Condition = {
          StringEquals = {
            "token.actions.githubusercontent.com:aud" = "sts.amazonaws.com"
          }
          StringLike = {
            "token.actions.githubusercontent.com:sub" = local.github_subjects
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy" "github_actions_deploy" {
  name = "${var.name_prefix}-github-deploy-policy"
  role = aws_iam_role.github_actions_deploy.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "TerraformManageAppInfrastructure"
        Effect = "Allow"
        Action = [
          "s3:*",
          "cloudfront:*",
          "apigateway:*",
          "lambda:*",
          "dynamodb:*",
          "sqs:*",
          "logs:*",
          "cloudwatch:*",
          "sns:*",
          "budgets:*",
          "bedrock:ListFoundationModels",
          "bedrock:GetFoundationModel",
          "iam:GetRole",
          "iam:GetRolePolicy",
          "iam:GetOpenIDConnectProvider",
          "iam:CreateRole",
          "iam:DeleteRole",
          "iam:PutRolePolicy",
          "iam:DeleteRolePolicy",
          "iam:AttachRolePolicy",
          "iam:DetachRolePolicy",
          "iam:ListRolePolicies",
          "iam:ListAttachedRolePolicies",
          "iam:ListInstanceProfilesForRole",
          "iam:TagRole",
          "iam:PassRole",
        ]
        Resource = "*"
      },
      {
        Sid      = "FrontendSyncToHostingBucket"
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:DeleteObject", "s3:ListBucket"]
        Resource = [var.frontend_bucket_arn, "${var.frontend_bucket_arn}/*"]
      }
    ]
  })
}
