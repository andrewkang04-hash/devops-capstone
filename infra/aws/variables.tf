variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "instance_type" {
  description = "EC2 size. m7i-flex.large (2 vCPU, 8 GiB) is Free Tier eligible on accounts opened after 15 July 2025."
  type        = string
  default     = "m7i-flex.large"
}

variable "ssh_public_key_path" {
  description = "Path to the SSH public key you will log in with"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}
