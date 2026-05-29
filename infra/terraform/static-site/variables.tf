variable "region" {
  type        = string
  description = "AWS region for the S3 bucket. CloudFront/ACM are global / us-east-1."
  default     = "eu-south-2"
}

variable "root_domain" {
  type        = string
  description = "Apex domain whose Route 53 hosted zone and wildcard cert we reuse."
  default     = "itaipicornell.com"
}

variable "site_domain" {
  type        = string
  description = "Public domain that will serve the PWA."
  default     = "casa.itaipicornell.com"
}

variable "bucket_name" {
  type        = string
  description = "S3 bucket name for the PWA assets (globally unique)."
  default     = "family-hub-bucket-frontend"
}
