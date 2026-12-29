# The execution service owns its state; no other service receives table access.
resource "aws_dynamodb_table" "phase4_execution" {
  for_each = toset(["develop", "homol", "prod"])

  name                        = "fiap-${each.key}-ms-execution"
  billing_mode                = "PAY_PER_REQUEST"
  hash_key                    = "os_id"
  deletion_protection_enabled = each.key == "prod"

  attribute {
    name = "os_id"
    type = "S"
  }

  point_in_time_recovery {
    enabled = true
  }

  server_side_encryption {
    enabled = true
  }

  tags = {
    Name        = "fiap-${each.key}-ms-execution"
    Environment = each.key
    Service     = "ms-execution"
  }
}
