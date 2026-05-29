# Data sources: read existing AWS resources (we don't create these).

# Your existing Route 53 hosted zone for itaipicornell.com.
data "aws_route53_zone" "root" {
  name = var.root_domain
}

# Your existing ACM certificate (us-east-1, required for CloudFront).
# Its PRIMARY domain is the apex (itaipicornell.com); it also covers
# *.itaipicornell.com as a SAN, so it's valid for casa.itaipicornell.com.
# We look it up by the primary domain instead of pasting the ARN by hand.
data "aws_acm_certificate" "wildcard" {
  provider    = aws.us_east_1
  domain      = var.root_domain
  statuses    = ["ISSUED"]
  most_recent = true
}
