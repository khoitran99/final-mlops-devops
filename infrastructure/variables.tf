variable "aws_region" {
  description = "AWS Region to deploy resources"
  type        = string
  default     = "ap-southeast-1"
}

variable "project_name" {
  description = "Project name used for naming resources"
  type        = string
  default     = "aqi-forecasting"
}

variable "environment" {
  description = "Deployment environment (e.g., mvp, dev, prod)"
  type        = string
  default     = "mvp"
}
