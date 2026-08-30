terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

locals {
  prefix = "${var.project_name}-${var.environment}"
  tags = {
    Project     = var.project_name
    Environment = var.environment
    ManagedBy   = "terraform"
  }
}

# ── S3 BUCKET FOR KAFKA SINK ──────────────────────────────
resource "aws_s3_bucket" "kafka_sink" {
  bucket        = "${local.prefix}-kafka-sink-${var.account_id}"
  force_destroy = true
  tags          = merge(local.tags, { Purpose = "kafka-sink" })
}

resource "aws_s3_bucket_versioning" "kafka_sink" {
  bucket = aws_s3_bucket.kafka_sink.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "kafka_sink" {
  bucket = aws_s3_bucket.kafka_sink.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# ── IAM ROLE FOR KAFKA S3 SINK ────────────────────────────
resource "aws_iam_role" "kafka_sink" {
  name = "${local.prefix}-kafka-sink-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "ec2.amazonaws.com" }
    }]
  })
  tags = local.tags
}

resource "aws_iam_role_policy" "kafka_sink_s3" {
  name = "${local.prefix}-kafka-sink-s3-policy"
  role = aws_iam_role.kafka_sink.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3:PutObject",
        "s3:GetObject",
        "s3:ListBucket"
      ]
      Resource = [
        aws_s3_bucket.kafka_sink.arn,
        "${aws_s3_bucket.kafka_sink.arn}/*"
      ]
    }]
  })
}

# ── CLOUDWATCH ALARM FOR KAFKA SINK ──────────────────────
resource "aws_cloudwatch_metric_alarm" "kafka_sink_size" {
  alarm_name          = "${local.prefix}-kafka-sink-size"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "BucketSizeBytes"
  namespace           = "AWS/S3"
  period              = "86400"
  statistic           = "Average"
  threshold           = "1073741824"  # 1GB
  alarm_description   = "Kafka sink bucket exceeds 1GB"
  dimensions = {
    BucketName  = aws_s3_bucket.kafka_sink.bucket
    StorageType = "StandardStorage"
  }
  tags = local.tags
}
