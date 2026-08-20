output "raw_bucket_name" {
  value = aws_s3_bucket.raw.bucket
}

output "processed_bucket_name" {
  value = aws_s3_bucket.processed.bucket
}

output "curated_bucket_name" {
  value = aws_s3_bucket.curated.bucket
}

output "athena_workgroup" {
  value = aws_athena_workgroup.healthcare.name
}

output "glue_database" {
  value = aws_glue_catalog_database.healthcare.name
}

output "glue_crawler" {
  value = aws_glue_crawler.raw.name
}
