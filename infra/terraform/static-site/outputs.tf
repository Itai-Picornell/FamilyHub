output "bucket_name" {
  description = "S3 bucket where the PWA build is uploaded."
  value       = aws_s3_bucket.frontend.id
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID (needed for cache invalidations on deploy)."
  value       = aws_cloudfront_distribution.frontend.id
}

output "cloudfront_domain_name" {
  description = "CloudFront domain (the *.cloudfront.net behind the custom domain)."
  value       = aws_cloudfront_distribution.frontend.domain_name
}

output "site_url" {
  description = "Public URL of the PWA."
  value       = "https://${var.site_domain}"
}
