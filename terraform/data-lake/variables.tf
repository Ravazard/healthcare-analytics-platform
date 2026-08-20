variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "ap-south-1"
}

variable "project_name" {
  description = "Project name used for resource naming"
  type        = string
  default     = "healthcare"
}

variable "environment" {
  description = "Environment"
  type        = string
  default     = "dev"
}

variable "account_id" {
  description = "AWS account ID for unique bucket naming"
  type        = string
}
