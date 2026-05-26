terraform {
  required_version = ">= 1.12.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.46"
    }
  }

  # backend "s3" {
  #   bucket = "family-hub-terraform-state"
  #   key    = "static-site/terraform.tfstate"
  #   region = "eu-south-2"
  # }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project = "family-hub"
    }
  }
}

# CloudFront + ACM certs must live in us-east-1
provider "aws" {
  alias  = "us_east_1"
  region = "us-east-1"

  default_tags {
    tags = {
      Project = "family-hub"
    }
  }
}
