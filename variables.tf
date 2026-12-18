variable "aws_region" {
  description = "AWS region (ap-south-1 = Mumbai)"
  type        = string
  default     = "ap-south-1"
}

variable "instance_type" {
  description = "EC2 size. t3.small is enough for a demo."
  type        = string
  default     = "t3.small"
}

variable "key_name" {
  description = "Name of an existing EC2 key pair (create one in the AWS console first)"
  type        = string
}

variable "ssh_allowed_cidr" {
  description = "IP range allowed to SSH, e.g. 203.0.113.10/32 (your own IP)"
  type        = string
}

variable "repo_url" {
  description = "Public Git URL of this project, cloned onto the server"
  type        = string
}

variable "db_password" {
  description = "Password for the PostgreSQL database"
  type        = string
  sensitive   = true
}
