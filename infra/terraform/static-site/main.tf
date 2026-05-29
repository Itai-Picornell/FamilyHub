# Family Hub — static site hosting (S3 + CloudFront + Route 53).
#
# Flow: user → casa.itaipicornell.com (Route53) → CloudFront (HTTPS) → S3 (private).
# The bucket is private; only CloudFront can read it, via Origin Access Control.

# --- S3 bucket (private) -----------------------------------------------------

# S3 bucket names are GLOBALLY unique (across all AWS accounts worldwide).
# If this name is ever taken, append a unique suffix (e.g. the account ID).
resource "aws_s3_bucket" "frontend" {
  bucket = var.bucket_name
}

# Block ALL public access — nobody reaches the bucket directly, only CloudFront.
resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# --- CloudFront access to the bucket -----------------------------------------

# Origin Access Control: the modern way to let CloudFront (and only CloudFront)
# read a private S3 bucket, signing its requests with SigV4.
resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "family-hub-frontend-oac"
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

# --- CloudFront distribution -------------------------------------------------

resource "aws_cloudfront_distribution" "frontend" {
  enabled             = true
  default_root_object = "index.html"
  comment             = "Family Hub PWA"
  aliases             = [var.site_domain]
  price_class         = "PriceClass_100" # cheapest: only EU + North America edges

  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = "s3-frontend"
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }

  default_cache_behavior {
    target_origin_id       = "s3-frontend"
    viewer_protocol_policy = "redirect-to-https" # force HTTPS
    allowed_methods        = ["GET", "HEAD"]
    cached_methods         = ["GET", "HEAD"]
    compress               = true

    # AWS-managed "CachingOptimized" policy (no need to define our own).
    cache_policy_id = "658327ea-f89d-4fab-a63d-7e88639e58f6"
  }

  # Single-Page App routing: Vue Router uses paths like /dashboard that don't
  # exist as files. Serve index.html (200) for 403/404 so the app handles them.
  custom_error_response {
    error_code         = 403
    response_code      = 200
    response_page_path = "/index.html"
  }
  custom_error_response {
    error_code         = 404
    response_code      = 200
    response_page_path = "/index.html"
  }

  viewer_certificate {
    acm_certificate_arn      = data.aws_acm_certificate.wildcard.arn
    ssl_support_method       = "sni-only"
    minimum_protocol_version = "TLSv1.2_2021"
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }
}

# --- Bucket policy: allow CloudFront (via OAC) to read ------------------------

data "aws_iam_policy_document" "frontend" {
  statement {
    sid       = "AllowCloudFrontRead"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.frontend.arn}/*"]

    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }

    # Only THIS CloudFront distribution can read the bucket.
    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.frontend.arn]
    }
  }
}

resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  policy = data.aws_iam_policy_document.frontend.json
}

# --- Route 53: point casa.itaipicornell.com to CloudFront --------------------

resource "aws_route53_record" "frontend" {
  zone_id = data.aws_route53_zone.root.zone_id
  name    = var.site_domain
  type    = "A"

  alias {
    name                   = aws_cloudfront_distribution.frontend.domain_name
    zone_id                = aws_cloudfront_distribution.frontend.hosted_zone_id
    evaluate_target_health = false
  }
}
