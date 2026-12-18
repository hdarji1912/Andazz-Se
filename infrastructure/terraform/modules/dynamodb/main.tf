resource "aws_dynamodb_table" "recipes" {
  name                        = var.table_name
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "PK"
  range_key                   = "SK"
  deletion_protection_enabled = var.deletion_protection_enabled

  attribute {
    name = "PK"
    type = "S"
  }

  attribute {
    name = "SK"
    type = "S"
  }

  attribute {
    name = "recipe_id"
    type = "S"
  }

  attribute {
    name = "created_at"
    type = "S"
  }

  # GSI1: O(1) Query lookup for GET/PUT/DELETE /recipes/{id} and /recipes/{id}/status
  global_secondary_index {
    name            = "RecipeIdIndex"
    hash_key        = "recipe_id"
    projection_type = "ALL"
  }

  # GSI2: Newest-first recipe listing for an owner without full-table scans
  global_secondary_index {
    name            = "OwnerCreatedAtIndex"
    hash_key        = "PK"
    range_key       = "created_at"
    projection_type = "ALL"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = true
  }
}
