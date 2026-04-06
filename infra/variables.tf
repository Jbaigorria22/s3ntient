# ============================================================
# S3ntient — variables.tf
# Variables globales del proyecto
# ============================================================

variable "aws_region" {
  description = "Región AWS donde se despliega S3ntient"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Nombre base para todos los recursos"
  type        = string
  default     = "s3ntient"
}

variable "environment" {
  description = "Entorno del proyecto"
  type        = string
  default     = "dev"
}