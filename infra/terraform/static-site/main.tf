# Family Hub — static site (S3 + CloudFront + Route 53)
#
# Recursos a definir aquí (Fase 4):
# - aws_s3_bucket.frontend                  (privado, OAC)
# - aws_s3_bucket_policy.frontend           (acceso solo desde CloudFront)
# - aws_cloudfront_origin_access_control.this
# - aws_cloudfront_distribution.this        (usa var.acm_certificate_arn existente)
# - aws_route53_record.this                 (A alias → CloudFront)
#
# Certificado ACM: NO se crea. Reusamos el wildcard *.itaipicornell.com que
# ya existe en us-east-1. Su ARN se pasa por var.acm_certificate_arn.
#
# El resto de infra (DynamoDB, Lambda, API Gateway, Cognito) NO va aquí — se
# crea manualmente en consola y se documenta en docs/infrastructure-setup.md.
