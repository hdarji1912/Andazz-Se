provider "aws" {
  region = var.aws_region

  default_tags {
    tags = local.common_tags
  }
}

# Secondary provider alias when Bedrock inference runs in a different region (e.g. us-east-1)
provider "aws" {
  alias  = "bedrock"
  region = var.bedrock_region

  default_tags {
    tags = local.common_tags
  }
}
