output "kafka_sink_bucket" {
  value = aws_s3_bucket.kafka_sink.bucket
}

output "kafka_sink_role_arn" {
  value = aws_iam_role.kafka_sink.arn
}
