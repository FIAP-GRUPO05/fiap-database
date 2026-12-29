output "db_address" {
  value = aws_db_instance.postgres.address
}

output "db_port" {
  value = aws_db_instance.postgres.port
}

output "db_name" {
  value = aws_db_instance.postgres.db_name
}

output "db_username" {
  value = aws_db_instance.postgres.username
}

output "master_secret_arn" {
  value = aws_db_instance.postgres.master_user_secret[0].secret_arn
}

output "db_security_group_id" {
  value = aws_security_group.postgres.id
}

output "phase4_execution_table_names" {
  value = { for environment, table in aws_dynamodb_table.phase4_execution : environment => table.name }
}
