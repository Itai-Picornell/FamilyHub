variable "region" {
  type        = string
  description = "AWS region for the S3 bucket. CloudFront/ACM forced to us-east-1."
  default     = "eu-south-2"
}

variable "domain_name" {
  type        = string
  description = "Public domain serving the PWA."
  default     = "casa.itaipicornell.com"
}

variable "hosted_zone_id" {
  type        = string
  description = "Route 53 hosted zone ID for itaipicornell.com."
}

variable "bucket_name" {
  type        = string
  description = "S3 bucket name for the PWA assets."
  default     = "family-hub-frontend"
}

variable "acm_certificate_arn" {
  type        = string
  description = <<-EOT
    ARN of the existing ACM certificate covering *.itaipicornell.com.
    MUST be in us-east-1 (CloudFront restriction). No certificate is created
    by this module — we reuse the wildcard cert that already exists.
  EOT
}
