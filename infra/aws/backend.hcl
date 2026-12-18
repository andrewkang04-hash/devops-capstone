bucket       = "tfstate-576946302463-capstone"
key          = "capstone/terraform.tfstate"
region       = "us-east-1"
encrypt      = true
use_lockfile = true # S3-native state locking; no DynamoDB table needed
