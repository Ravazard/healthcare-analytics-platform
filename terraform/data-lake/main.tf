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

# ── S3 BUCKETS ────────────────────────────────────────────

resource "aws_s3_bucket" "raw" {
  bucket        = "${local.prefix}-raw-${var.account_id}"
  force_destroy = true
  tags          = merge(local.tags, { Zone = "raw" })
}

resource "aws_s3_bucket_versioning" "raw" {
  bucket = aws_s3_bucket.raw.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "raw" {
  bucket = aws_s3_bucket.raw.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket" "processed" {
  bucket        = "${local.prefix}-processed-${var.account_id}"
  force_destroy = true
  tags          = merge(local.tags, { Zone = "processed" })
}

resource "aws_s3_bucket_versioning" "processed" {
  bucket = aws_s3_bucket.processed.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "processed" {
  bucket = aws_s3_bucket.processed.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket" "curated" {
  bucket        = "${local.prefix}-curated-${var.account_id}"
  force_destroy = true
  tags          = merge(local.tags, { Zone = "curated" })
}

resource "aws_s3_bucket_versioning" "curated" {
  bucket = aws_s3_bucket.curated.id
  versioning_configuration { status = "Enabled" }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "curated" {
  bucket = aws_s3_bucket.curated.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket" "athena_results" {
  bucket        = "${local.prefix}-athena-results-${var.account_id}"
  force_destroy = true
  tags          = merge(local.tags, { Zone = "athena" })
}

# ── IAM ROLE FOR GLUE ─────────────────────────────────────

resource "aws_iam_role" "glue" {
  name = "${local.prefix}-glue-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "glue.amazonaws.com" }
    }]
  })
  tags = local.tags
}

resource "aws_iam_role_policy_attachment" "glue_service" {
  role       = aws_iam_role.glue.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSGlueServiceRole"
}

resource "aws_iam_role_policy" "glue_s3" {
  name = "${local.prefix}-glue-s3-policy"
  role = aws_iam_role.glue.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "s3:GetObject", "s3:PutObject",
        "s3:DeleteObject", "s3:ListBucket"
      ]
      Resource = [
        aws_s3_bucket.raw.arn,
        "${aws_s3_bucket.raw.arn}/*",
        aws_s3_bucket.processed.arn,
        "${aws_s3_bucket.processed.arn}/*",
        aws_s3_bucket.curated.arn,
        "${aws_s3_bucket.curated.arn}/*"
      ]
    }]
  })
}

# ── GLUE DATA CATALOG ─────────────────────────────────────

resource "aws_glue_catalog_database" "healthcare" {
  name        = "${local.prefix}_catalog"
  description = "Healthcare analytics data catalog"
}

# No schedule -- run manually to avoid daily costs
resource "aws_glue_crawler" "raw" {
  name          = "${local.prefix}-raw-crawler"
  role          = aws_iam_role.glue.arn
  database_name = aws_glue_catalog_database.healthcare.name
  description   = "Crawls raw healthcare data in S3"

  s3_target {
    path = "s3://${aws_s3_bucket.raw.bucket}/patients/"
  }

  s3_target {
    path = "s3://${aws_s3_bucket.raw.bucket}/visits/"
  }

  tags = local.tags
}

# ── ATHENA WORKGROUP ──────────────────────────────────────

resource "aws_athena_workgroup" "healthcare" {
  name        = "${local.prefix}-workgroup"
  description = "Healthcare analytics Athena workgroup"

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${aws_s3_bucket.athena_results.bucket}/results/"
      encryption_configuration {
        encryption_option = "SSE_S3"
      }
    }
  }

  tags = local.tags
}
