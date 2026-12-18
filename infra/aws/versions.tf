terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    http = {
      source  = "hashicorp/http"
      version = "~> 3.4"
    }
  }

  # Partial configuration: the bucket name lives in backend.hcl.
  # Run: terraform init -backend-config=backend.hcl
  backend "s3" {}
}
